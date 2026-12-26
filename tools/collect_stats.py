# Records daily repository stats on the `stats` branch: public GitHub counts, GitHub traffic,
# release downloads, and the Agensi and skills.sh counts.
# Run by .github/workflows/stats.yml. Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
# Usage: python3 tools/collect_stats.py OWNER/REPO path/to/stats.csv
#
# Writes stats.csv, traffic.csv, referrers.csv and releases.csv in the same folder.
# Only aggregate counts are published (the stats branch is public): daily totals, referring sites
# reduced to plain domain names, and downloads per release. GitHub's list of most viewed pages is
# not collected, because it includes owner-only pages that would reveal the owner's own activity.
# Environment: GITHUB_TOKEN (public endpoints), STATS_TOKEN (fine-grained token with
# Administration: Read-only, sent only to the four traffic endpoints).
#
# Safety rules:
# - Every file is keyed (by date, or date plus name) and merged, so rerunning on the same day
#   gives the same files instead of duplicate rows.
# - A source that fails never blanks a value already recorded; the old value stays.
# - Before writing, each file is checked: if any earlier row or recorded value would be lost,
#   nothing is written and the script exits with code 2.
# - Blank means no data. The stats.csv `status` column says why for each source:
#   ok, no_token, rate_limited, forbidden, http_<code>, network, not_found (page read, count absent).
#   In traffic.csv a 0 is a real zero: note `api` (GitHub listed the day) or `zero` (a complete day
#   inside GitHub's 14-day window that a successful call did not list).
import csv, datetime, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

API = 'https://api.github.com'
AGENSI = 'https://www.agensi.io/skills/humanize-claude-ai-text-humanizer-from-wikipedia-s-ai-signs'
SKILLS_SH = 'https://skills.sh/{repo}/humanize'
MAX_WAIT = 60  # longest rate-limit wait in seconds before giving up on a source
SOURCES = ['repo', 'releases', 'views', 'clones', 'referrers', 'agensi', 'skills_sh']

STATS_FIELDS = ['date', 'stars', 'forks', 'watchers', 'open_issues', 'zip_downloads', 'views_14d',
                'clones_14d', 'agensi_uses', 'skills_sh_installs', 'status']
TRAFFIC_FIELDS = ['date', 'views', 'unique_visitors', 'clones', 'unique_cloners', 'views_note', 'clones_note']
REFERRER_FIELDS = ['date', 'referrer', 'count_14d', 'uniques_14d']
RELEASE_FIELDS = ['date', 'tag', 'asset', 'downloads']
COUNTS = {'views', 'unique_visitors', 'clones', 'unique_cloners'}


class SourceError(Exception):
    def __init__(self, status):
        super().__init__(status)
        self.status = status


class Http:
    """GET with bounded retries. Waits out short rate limits; gives up on long ones."""

    def __init__(self, opener=urllib.request.urlopen, sleep=time.sleep, now=time.time, tries=3):
        self.opener, self.sleep, self.now, self.tries = opener, sleep, now, tries

    def get(self, url, headers):
        if not url.startswith('https://'):
            raise ValueError('https only: ' + url)
        for attempt in range(self.tries):
            last = attempt == self.tries - 1
            try:
                with self.opener(urllib.request.Request(url, headers=headers), timeout=30) as r:
                    return r.read().decode('utf-8', 'replace'), r.headers.get('Link', '') or ''
            except urllib.error.HTTPError as e:
                h = e.headers if e.headers is not None else {}
                if e.code in (403, 429):
                    if h.get('x-ratelimit-remaining') == '0':
                        wait = max(0, int(h.get('x-ratelimit-reset') or 0) - int(self.now())) + 1
                    elif h.get('retry-after'):
                        wait = int(h.get('retry-after'))
                    elif e.code == 403:
                        raise SourceError('forbidden')
                    else:
                        wait = 2 ** (attempt + 1)
                    if wait > MAX_WAIT or last:
                        raise SourceError('rate_limited')
                elif e.code >= 500 and not last:
                    wait = 2 ** (attempt + 1)
                else:
                    raise SourceError(f'http_{e.code}')
            except (urllib.error.URLError, TimeoutError, OSError):
                if last:
                    raise SourceError('network')
                wait = 2 ** (attempt + 1)
            self.sleep(wait)


def gh_headers(token):
    h = {'Accept': 'application/vnd.github+json', 'User-Agent': 'humanize-stats',
         'X-GitHub-Api-Version': '2022-11-28'}
    if token:
        h['Authorization'] = 'Bearer ' + token
    return h


def gh_json(http, url, token):
    text, _ = http.get(url, gh_headers(token))
    try:
        return json.loads(text)
    except ValueError:
        raise SourceError('parse')


def gh_all(http, url, token):
    items = []
    while url:
        text, link = http.get(url, gh_headers(token))
        try:
            items += json.loads(text)
        except ValueError:
            raise SourceError('parse')
        m = re.search(r'<(https://api\.github\.com/[^>]+)>;\s*rel="next"', link)
        url = m.group(1) if m else None
    return items


# Referring sites are published by name only if they are well-known public platforms, or sent at least
# MIN_UNIQUES different visitors in GitHub's 14-day window. Everything else is grouped as 'other', so a
# small personal site that sent one or two visitors is never named.
MIN_UNIQUES = 3
PUBLIC_REFERRERS = {
    'github.com', 'nudarofficial.github.io', 'google', 'bing', 'duckduckgo', 'yahoo', 'baidu', 'yandex', 'ecosia',
    'google.com', 'bing.com', 'duckduckgo.com', 'search.yahoo.com', 'baidu.com', 'yandex.ru', 'ecosia.org',
    'news.ycombinator.com', 'reddit.com', 'x.com', 't.co', 'twitter.com', 'linkedin.com', 'facebook.com',
    'youtube.com', 'agensi.io', 'skills.sh', 'skillsmp.com', 'chatgpt.com', 'claude.ai', 'perplexity.ai',
    'gemini.google.com', 'copilot.microsoft.com',
}
_LABEL = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?')


def referrer_domain(value):
    """Reduces a referrer to a lowercase host name (github.com) or a site label (google).

    Scheme, credentials, port, path, query string and fragment are removed, and a leading 'www.' is
    dropped. Other subdomains are kept, so unrelated sites on one platform (a.github.io, b.github.io)
    are never merged. IP addresses, localhost and anything that is not a valid public host name
    become 'other'."""
    v = str(value).strip().lower()
    if re.fullmatch(r'[a-z][a-z0-9-]{0,39}', v) and v != 'localhost':
        return v  # a site label as GitHub reports it, such as Google
    if re.match(r'[a-z][a-z0-9+.-]*:(?!//|\d)', v):
        return 'other'  # mailto:, tel:, data: and other non-web references
    if '://' in v and not v.startswith(('http://', 'https://')):
        return 'other'
    if '://' not in v:
        v = '//' + v
    try:
        host = urllib.parse.urlsplit(v).hostname or ''
    except ValueError:
        return 'other'
    host = host.rstrip('.')
    if host.startswith('www.'):
        host = host[4:]
    labels = host.split('.')
    if (len(host) > 253 or len(labels) < 2 or not all(_LABEL.fullmatch(x) for x in labels)
            or not re.fullmatch(r'[a-z]{2,63}|xn--[a-z0-9-]{1,59}', labels[-1])):
        return 'other'  # also catches IPv4 (numeric last label) and IPv6 (no dots)
    return host


def scrape(http, url, pattern):
    text, _ = http.get(url, {'User-Agent': 'Mozilla/5.0 (humanize-stats)'})
    m = re.search(pattern, text)
    if not m:
        raise SourceError('not_found')
    return m.group(1).replace(',', '')


def collect(repo, today, http, gh_token=None, stats_token=None):
    """Returns the rows this run observed, and a status for every source."""
    status = {}
    stats = {'date': today.isoformat()}
    traffic, referrers, releases = {}, [], []

    def run(name, fn):
        try:
            fn()
            status[name] = 'ok'
        except SourceError as e:
            status[name] = e.status
        except (KeyError, TypeError, AttributeError, ValueError):  # unexpected response shape
            status[name] = 'parse'

    def repo_info():
        info = gh_json(http, f'{API}/repos/{repo}', gh_token)
        stats.update(stars=info['stargazers_count'], forks=info['forks_count'],
                     watchers=info['subscribers_count'], open_issues=info['open_issues_count'])

    def release_info():
        rel = gh_all(http, f'{API}/repos/{repo}/releases?per_page=100', gh_token)
        rows = [{'date': stats['date'], 'tag': r.get('tag_name', ''), 'asset': a.get('name', ''),
                 'downloads': a.get('download_count', 0)} for r in rel for a in r.get('assets', [])]
        stats['zip_downloads'] = sum(r['downloads'] for r in rows)
        releases.extend(rows)  # only after the whole response was read

    # A day that a successful call does not list had no traffic, but only if it lies between the
    # oldest and newest day GitHub returned: GitHub can lag by a day (shortly after midnight UTC
    # the window may still end two days ago), so a day past its newest listed day stays missing
    # instead of becoming a false zero. Only complete days (before today) are ever filled.
    window = [(today - datetime.timedelta(days=d)).isoformat() for d in range(1, 14)]

    def daily(kind, count_field, unique_field):
        def fn():
            data = gh_json(http, f'{API}/repos/{repo}/traffic/{kind}', stats_token)
            days = {d['timestamp'][:10]: {count_field: d.get('count', 0), unique_field: d.get('uniques', 0),
                                          f'{kind}_note': 'api'} for d in data.get(kind, [])}
            if days:
                lo, hi = min(days), max(days)
                for day in window:
                    if lo <= day <= hi:
                        days.setdefault(day, {count_field: 0, unique_field: 0, f'{kind}_note': 'zero'})
            total = data.get('count', '')
            for day, values in days.items():  # only after the whole response was read
                traffic.setdefault(day, {'date': day}).update(values)
            stats[f'{kind}_14d'] = total
        return fn

    def popular_referrers():
        named = {}
        for d in gh_json(http, f'{API}/repos/{repo}/traffic/popular/referrers', stats_token):
            name = referrer_domain(d.get('referrer', ''))
            c, u = named.get(name, (0, 0))
            named[name] = (c + int(d.get('count', 0)), u + int(d.get('uniques', 0)))
        totals = {}
        for name, (c, u) in named.items():
            if name != 'other' and name not in PUBLIC_REFERRERS and u < MIN_UNIQUES:
                name = 'other'
            oc, ou = totals.get(name, (0, 0))
            totals[name] = (oc + c, ou + u)
        referrers.extend({'date': stats['date'], 'referrer': k, 'count_14d': c, 'uniques_14d': u}
                         for k, (c, u) in totals.items())  # only after the whole response was read

    run('repo', repo_info)
    run('releases', release_info)
    if stats_token:
        run('views', daily('views', 'views', 'unique_visitors'))
        run('clones', daily('clones', 'clones', 'unique_cloners'))
        run('referrers', popular_referrers)
    else:
        for name in ('views', 'clones', 'referrers'):
            status[name] = 'no_token'

    def agensi():
        stats['agensi_uses'] = scrape(http, AGENSI, r'>(\d[\d,]*) uses</p>')

    def skills_sh():
        stats['skills_sh_installs'] = scrape(
            http, SKILLS_SH.format(repo=repo),
            r'schema\.org/InstallAction"\s*,\s*"userInteractionCount"\s*:\s*(\d+)')

    run('agensi', agensi)
    run('skills_sh', skills_sh)
    stats['status'] = ' '.join(f'{k}={status[k]}' for k in SOURCES)
    return {'stats': [stats], 'traffic': list(traffic.values()), 'referrers': referrers,
            'releases': releases, 'status': status}


# ---------- merging and safe writing ----------

def parse_status(s):
    return dict(p.split('=', 1) for p in (s or '').split() if '=' in p)


def combine(field, old, new):
    """Value to keep when a key already has a row. Never replaces a value with a blank."""
    old, new = old or '', '' if new is None else str(new)
    if new == '':
        return old
    if old == '':
        return new
    if field in COUNTS:  # daily counts for a past day never go down; keep the larger
        return str(max(int(old), int(new)))
    if field.endswith('_note'):
        return 'api' if 'api' in (old, new) else new
    if field == 'status':  # a source that failed now but worked earlier today still has its value
        o, n = parse_status(old), parse_status(new)
        merged = {k: ('ok' if o.get(k) == 'ok' and n.get(k) != 'ok' else n.get(k, o.get(k)))
                  for k in list(dict.fromkeys(list(o) + list(n)))}
        return ' '.join(f'{k}={v}' for k, v in merged.items())
    return new


def merge(old_rows, new_rows, keys):
    table = {tuple(r.get(k, '') for k in keys): dict(r) for r in old_rows}
    for r in new_rows:
        k = tuple(str(r.get(f, '')) for f in keys)
        if k in table:
            cur = table[k]
            for f in set(cur) | set(r):
                cur[f] = combine(f, cur.get(f), r.get(f))
        else:
            table[k] = {f: ('' if v is None else str(v)) for f, v in r.items()}
    return [table[k] for k in sorted(table)]


class DataLossError(Exception):
    pass


def check_no_loss(old_rows, new_rows, keys, name):
    new = {tuple(r.get(k, '') for k in keys): r for r in new_rows}
    for r in old_rows:
        k = tuple(r.get(f, '') for f in keys)
        if k not in new:
            raise DataLossError(f'{name}: row {k} would be lost')
        for f, v in r.items():
            if f and v not in ('', None) and new[k].get(f, '') == '':
                raise DataLossError(f'{name}: {f} for {k} would be blanked')


def read_rows(path):
    if not path.exists():
        return [], []
    with path.open(newline='') as f:
        reader = csv.DictReader(f)
        return list(reader), list(reader.fieldnames or [])


def plan_file(path, new_rows, keys, fields):
    """Merges and checks one file. Returns (path, header, rows) to write, or None if unchanged."""
    old_rows, old_fields = read_rows(path)
    if not new_rows and not old_rows:
        return None
    rows = merge(old_rows, new_rows, keys)
    check_no_loss(old_rows, rows, keys, path.name)
    header = fields + [f for f in old_fields if f not in fields]  # never drop an unknown column
    return path, header, rows


def write_file(path, header, rows):
    tmp = path.with_suffix(path.suffix + '.tmp')
    with tmp.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=header, restval='')  # csv's default \r\n, as the existing file uses
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def save(folder, result):
    specs = [('stats.csv', 'stats', ['date'], STATS_FIELDS),
             ('traffic.csv', 'traffic', ['date'], TRAFFIC_FIELDS),
             ('referrers.csv', 'referrers', ['date', 'referrer'], REFERRER_FIELDS),
             ('releases.csv', 'releases', ['date', 'tag', 'asset'], RELEASE_FIELDS)]
    # Plan every file first, so a data-loss problem in any one of them writes nothing at all.
    plans = [plan_file(Path(folder) / name, result[part], keys, fields) for name, part, keys, fields in specs]
    for p in plans:
        if p:
            write_file(*p)


def main(argv=None, env=None, http=None, today=None):
    argv = sys.argv[1:] if argv is None else argv
    env = os.environ if env is None else env
    if len(argv) != 2:
        print('usage: collect_stats.py OWNER/REPO path/to/stats.csv', file=sys.stderr)
        return 1
    repo, stats_path = argv[0], Path(argv[1])
    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    result = collect(repo, today, http or Http(), env.get('GITHUB_TOKEN') or None, env.get('STATS_TOKEN') or None)
    try:
        save(stats_path.parent, result)
    except DataLossError as e:
        print(f'::error::Refusing to write stats: {e}', file=sys.stderr)
        return 2
    for name, s in result['status'].items():
        if s != 'ok':
            print(f'::warning::{name}: {s}')
    print(json.dumps(result['stats'][0]))
    return 0


if __name__ == '__main__':
    sys.exit(main())

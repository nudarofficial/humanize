# Offline tests for tools/collect_stats.py: idempotent reruns, no data loss on API failures,
# missing vs failed vs zero, 14-day backfill, and rate-limit handling. No network is used.
# Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
import contextlib, csv, datetime, email.message, importlib.util, io, json, tempfile, unittest, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('collect_stats', ROOT / 'tools' / 'collect_stats.py')
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)

REPO = 'nudarofficial/humanize'
TODAY = datetime.date(2026, 12, 19)
API = 'https://api.github.com/repos/' + REPO
OLD_HEADER = 'date,stars,forks,watchers,open_issues,zip_downloads,views_14d,clones_14d,agensi_uses'


def days(end, n):
    return [(end - datetime.timedelta(days=i)).isoformat() for i in range(n, 0, -1)]


def traffic_body(kind, end=TODAY, skip=(), base=3):
    items = [{'timestamp': d + 'T00:00:00Z', 'count': base + i, 'uniques': 1 + i % 3}
             for i, d in enumerate(days(end, 14)) if d not in skip]
    return {'count': sum(i['count'] for i in items), 'uniques': 9, kind: items}


def responses(end=TODAY, skip=(), base=3, stars=2):
    return {
        API: {'stargazers_count': stars, 'forks_count': 2, 'subscribers_count': 1, 'open_issues_count': 3},
        API + '/releases?per_page=100': [[
            {'tag_name': 'v1.6.1', 'assets': [{'name': 'humanize.zip', 'download_count': 5}]},
            {'tag_name': 'v1.6.0', 'assets': [{'name': 'humanize.zip', 'download_count': 7}]}]],
        API + '/traffic/views': traffic_body('views', end, skip, base),
        API + '/traffic/clones': traffic_body('clones', end, skip, base * 10),
        API + '/traffic/popular/referrers': [[{'referrer': 'github.com', 'count': 24, 'uniques': 6}]],
        API + '/traffic/popular/paths': [[{'path': '/nudarofficial/humanize/settings', 'title': 'Settings',
                                          'count': 5, 'uniques': 1}]],  # must never be requested
        cs.AGENSI: '<p class="x">1,021 uses</p>',
        cs.SKILLS_SH.format(repo=REPO): '{"interactionType":"https://schema.org/InstallAction","userInteractionCount":3}',
    }


def headers(**kw):
    m = email.message.Message()
    for k, v in kw.items():
        m[k.replace('_', '-')] = str(v)
    return m


class FakeResponse(io.BytesIO):
    def __init__(self, body, link=''):
        super().__init__(body.encode())
        self.headers = headers(Link=link) if link else headers()


class FakeOpener:
    """Serves canned bodies. An entry may be an Exception (raised), a (body, Link header) tuple, or a
    list of such items served one per call (the last repeats). A JSON array body is wrapped: [[...]]."""

    def __init__(self, table):
        self.table, self.calls = dict(table), []

    def __call__(self, req, timeout=None):
        url = req.full_url
        self.calls.append((url, dict(req.header_items())))
        if url not in self.table:
            raise urllib.error.HTTPError(url, 404, 'Not Found', headers(), None)
        item = self.table[url]
        if isinstance(item, list):
            item = item.pop(0) if len(item) > 1 else item[0]
        if isinstance(item, Exception):
            raise item
        if isinstance(item, tuple):
            body, link = item
            return FakeResponse(body if isinstance(body, str) else json.dumps(body), link)
        return FakeResponse(item if isinstance(item, str) else json.dumps(item))


def http_error(code, **kw):
    return urllib.error.HTTPError('u', code, 'x', headers(**kw), None)


class Run:
    def __init__(self, folder, table, env=None, today=TODAY, now=1_000_000):
        self.sleeps = []
        self.opener = FakeOpener(table)
        http = cs.Http(opener=self.opener, sleep=self.sleeps.append, now=lambda: now)
        env = {'GITHUB_TOKEN': 'gh-public', 'STATS_TOKEN': 'stats-secret'} if env is None else env
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.code = cs.main([REPO, str(Path(folder) / 'stats.csv')], env=env, http=http, today=today)


def rows(folder, name):
    p = Path(folder) / name
    if not p.exists():
        return []
    with p.open(newline='') as f:
        return list(csv.DictReader(f))


def snapshot(folder):
    return {p.name: p.read_bytes() for p in sorted(Path(folder).glob('*.csv'))}


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_first_run_backfills_14_days(self):
        r = Run(self.dir, responses())
        self.assertEqual(r.code, 0)
        t = rows(self.dir, 'traffic.csv')
        self.assertEqual([x['date'] for x in t], days(TODAY, 14))
        self.assertTrue(all(x['views_note'] == 'api' and x['clones_note'] == 'api' for x in t))
        s = rows(self.dir, 'stats.csv')[-1]
        self.assertEqual((s['stars'], s['zip_downloads'], s['agensi_uses'], s['skills_sh_installs']), ('2', '12', '1021', '3'))
        self.assertEqual(s['status'], ' '.join(f'{k}=ok' for k in cs.SOURCES))
        self.assertEqual(len(rows(self.dir, 'releases.csv')), 2)
        self.assertFalse((Path(self.dir) / 'paths.csv').exists())
        self.assertEqual(sorted(p.name for p in Path(self.dir).glob('*.csv')),
                         ['referrers.csv', 'releases.csv', 'stats.csv', 'traffic.csv'])

    def test_rerun_same_day_is_byte_identical(self):
        Run(self.dir, responses())
        first = snapshot(self.dir)
        Run(self.dir, responses())
        self.assertEqual(snapshot(self.dir), first)

    def test_failures_on_rerun_keep_recorded_values(self):
        Run(self.dir, responses())
        first = snapshot(self.dir)
        broken = {k: http_error(500) for k in responses()}
        r = Run(self.dir, broken)
        self.assertEqual(r.code, 0)
        self.assertEqual(snapshot(self.dir), first)  # values and the ok statuses both kept

    def test_failure_first_then_success_records_status_then_values(self):
        table = responses()
        table[API + '/traffic/views'] = http_error(404)
        table[cs.AGENSI] = '<p>no count here</p>'
        Run(self.dir, table)
        s = rows(self.dir, 'stats.csv')[-1]
        st = cs.parse_status(s['status'])
        self.assertEqual((st['views'], st['agensi'], st['clones']), ('http_404', 'not_found', 'ok'))
        self.assertEqual((s['views_14d'], s['agensi_uses']), ('', ''))
        Run(self.dir, responses())
        s = rows(self.dir, 'stats.csv')[-1]
        self.assertEqual(cs.parse_status(s['status'])['views'], 'ok')
        self.assertNotEqual(s['views_14d'], '')

    def test_without_stats_token_traffic_is_marked_not_zero(self):
        r = Run(self.dir, responses(), env={'GITHUB_TOKEN': 'gh-public'})
        self.assertEqual(r.code, 0)
        s = rows(self.dir, 'stats.csv')[-1]
        st = cs.parse_status(s['status'])
        self.assertEqual({st[k] for k in ('views', 'clones', 'referrers')}, {'no_token'})
        self.assertEqual((s['views_14d'], s['clones_14d']), ('', ''))
        self.assertFalse((Path(self.dir) / 'traffic.csv').exists())
        self.assertFalse(any('/traffic/' in url for url, _ in r.opener.calls))

    def test_tokens_only_go_where_they_belong(self):
        r = Run(self.dir, responses())
        for url, h in r.opener.calls:
            auth = h.get('Authorization', '')
            if '/traffic/' in url:
                self.assertEqual(auth, 'Bearer stats-secret', url)
            elif url.startswith('https://api.github.com/'):
                self.assertEqual(auth, 'Bearer gh-public', url)
            else:
                self.assertEqual(auth, '', url)
        self.assertNotIn('stats-secret', ''.join(p.read_text() for p in Path(self.dir).glob('*.csv')))

    def test_most_viewed_pages_are_never_requested_or_published(self):
        r = Run(self.dir, responses())
        self.assertFalse(any('/popular/paths' in url for url, _ in r.opener.calls))
        published = ''.join(p.read_text() for p in Path(self.dir).glob('*.csv'))
        self.assertNotIn('/settings', published)
        self.assertNotIn('paths=', rows(self.dir, 'stats.csv')[-1]['status'])

    def test_referrers_lose_paths_queries_fragments_and_credentials(self):
        cases = {
            'github.com': 'github.com', 'Google': 'google', 'GitHub.com': 'github.com',
            'https://GitHub.com/user/repo?tab=1#readme': 'github.com',
            'HTTPS://user:pw@Blog.Example.com:8443/p?q=1#f': 'blog.example.com',
            'ex.com?token=abc': 'ex.com', 'ex.com/#/secret': 'ex.com', 'Example.COM.': 'example.com',
            'www.reddit.com': 'reddit.com', 'https://www.reddit.com/r/x': 'reddit.com',
        }
        for given, expected in cases.items():
            self.assertEqual(cs.referrer_domain(given), expected, given)

    def test_referrer_subdomains_are_kept_apart(self):
        names = {cs.referrer_domain(v) for v in ('a.github.io', 'b.github.io', 'nudarofficial.github.io',
                                                  'blog.example.com', 'example.com')}
        self.assertEqual(len(names), 5)

    def test_referrers_that_could_identify_someone_become_other(self):
        for v in ('192.168.1.5', 'http://10.0.0.1/admin', '[::1]', 'http://[2001:db8::1]/', 'localhost',
                  'http://localhost:3000', 'john smith', 'mailto:me@x.com', 'tel:+97150', 'ftp://files.example.com/x',
                  'android-app://com.google.android.gm', '', '../etc', 'example.c0m', '-bad-.com', 'a..b.com'):
            self.assertEqual(cs.referrer_domain(v), 'other', v)

    def test_small_unknown_referrers_are_never_named(self):
        table = responses()
        table[API + '/traffic/popular/referrers'] = [[
            {'referrer': 'https://example.org/a', 'count': 2, 'uniques': 1},   # same site as the next row
            {'referrer': 'example.org', 'count': 3, 'uniques': 2},             # 3 visitors together: named
            {'referrer': 'jane-doe.blog', 'count': 4, 'uniques': 2},           # 2 visitors: grouped
            {'referrer': '192.168.1.5', 'count': 1, 'uniques': 1},             # address: grouped
            {'referrer': 'Google', 'count': 1, 'uniques': 1}]]                 # public platform: named
        Run(self.dir, table)
        got = {r['referrer']: (r['count_14d'], r['uniques_14d']) for r in rows(self.dir, 'referrers.csv')}
        self.assertEqual(got, {'example.org': ('5', '3'), 'other': ('5', '3'), 'google': ('1', '1')})
        self.assertNotIn('jane-doe', (Path(self.dir) / 'referrers.csv').read_text())

    def test_unlisted_window_days_are_real_zeros(self):
        quiet = days(TODAY, 14)[5]
        Run(self.dir, responses(skip=(quiet,)))
        t = {x['date']: x for x in rows(self.dir, 'traffic.csv')}
        self.assertEqual((t[quiet]['views'], t[quiet]['views_note']), ('0', 'zero'))
        self.assertNotIn(TODAY.isoformat(), t)  # today is incomplete, never filled
        self.assertNotIn((TODAY - datetime.timedelta(days=15)).isoformat(), t)  # outside the window

    def test_lagging_github_window_never_creates_a_false_zero(self):
        # Shortly after midnight UTC GitHub may still report a window ending two days ago.
        lagging = TODAY - datetime.timedelta(days=1)
        Run(self.dir, responses(end=lagging))
        t = {x['date']: x for x in rows(self.dir, 'traffic.csv')}
        yesterday = (TODAY - datetime.timedelta(days=1)).isoformat()
        self.assertNotIn(yesterday, t)  # missing, not zero
        self.assertTrue(all(x['views_note'] == 'api' for x in t.values()))

    def test_empty_traffic_response_infers_nothing(self):
        table = responses()
        table[API + '/traffic/views'] = {'count': 0, 'uniques': 0, 'views': []}
        Run(self.dir, table)
        self.assertTrue(all(x['views'] == '' for x in rows(self.dir, 'traffic.csv')))

    def test_next_day_extends_history_and_never_lowers_counts(self):
        Run(self.dir, responses())
        before = {x['date']: x for x in rows(self.dir, 'traffic.csv')}
        tomorrow = TODAY + datetime.timedelta(days=1)
        Run(self.dir, responses(end=tomorrow, base=1), today=tomorrow)  # lower numbers this time
        after = {x['date']: x for x in rows(self.dir, 'traffic.csv')}
        self.assertEqual(len(after), 15)
        for d, x in before.items():
            self.assertGreaterEqual(int(after[d]['views']), int(x['views']), d)
        self.assertEqual(len(rows(self.dir, 'stats.csv')), 2)

    def test_upgrade_keeps_old_stats_rows_and_column_order(self):
        old = f'{OLD_HEADER}\n2026-12-17,2,2,1,3,53,,,18\n2026-12-18,2,2,1,3,53,,,21\n'
        (Path(self.dir) / 'stats.csv').write_text(old)
        Run(self.dir, responses())
        text = (Path(self.dir) / 'stats.csv').read_text().splitlines()
        self.assertTrue(text[0].startswith(OLD_HEADER + ','))
        self.assertEqual(text[1:3], ['2026-12-17,2,2,1,3,53,,,18,,', '2026-12-18,2,2,1,3,53,,,21,,'])
        self.assertEqual(len(text), 4)

    def test_refuses_to_write_anything_if_data_would_be_lost(self):
        Run(self.dir, responses())
        before = snapshot(self.dir)
        old = [{'date': '2026-12-01', 'v': '5'}]
        with self.assertRaises(cs.DataLossError):
            cs.check_no_loss(old, [{'date': '2026-12-01', 'v': ''}], ['date'], 'x')
        with self.assertRaises(cs.DataLossError):
            cs.check_no_loss(old, [], ['date'], 'x')
        # A merge that would drop a row is refused before any file is written.
        orig = cs.merge
        cs.merge = lambda o, n, k: []
        try:
            r = Run(self.dir, responses())
        finally:
            cs.merge = orig
        self.assertEqual(r.code, 2)
        self.assertEqual(snapshot(self.dir), before)

    def test_malformed_response_is_a_failure_not_a_crash(self):
        table = responses()
        table[API] = '{"unexpected": true}'
        r = Run(self.dir, table)
        self.assertEqual(r.code, 0)
        s = rows(self.dir, 'stats.csv')[-1]
        self.assertEqual((cs.parse_status(s['status'])['repo'], s['stars']), ('parse', ''))

    def test_half_read_response_records_nothing_from_that_source(self):
        table = responses()
        bad = traffic_body('views')
        bad['views'][7] = {'count': 5}  # no timestamp: the response breaks halfway through
        table[API + '/traffic/views'] = bad
        table[API + '/releases?per_page=100'] = [[{'tag_name': 'v1', 'assets': [{'name': 'a.zip', 'download_count': 1}]}, 'junk']]
        Run(self.dir, table)
        s = rows(self.dir, 'stats.csv')[-1]
        st = cs.parse_status(s['status'])
        self.assertEqual((st['views'], st['releases'], st['clones']), ('parse', 'parse', 'ok'))
        self.assertEqual((s['views_14d'], s['zip_downloads']), ('', ''))
        self.assertTrue(all(x['views'] == '' and x['views_note'] == '' for x in rows(self.dir, 'traffic.csv')))
        self.assertEqual(rows(self.dir, 'releases.csv'), [])

    def test_releases_follow_pagination(self):
        table = responses()
        nxt = API + '/releases?per_page=100&page=2'
        table[API + '/releases?per_page=100'] = ([{'tag_name': 'v2', 'assets': [{'name': 'a.zip', 'download_count': 1}]}],
                                                 f'<{nxt}>; rel="next"')
        table[nxt] = [[{'tag_name': 'v1', 'assets': [{'name': 'a.zip', 'download_count': 2}]}]]
        Run(self.dir, table)
        self.assertEqual(rows(self.dir, 'stats.csv')[-1]['zip_downloads'], '3')


class RateLimitTests(unittest.TestCase):
    URL = 'https://api.github.com/x'

    def http(self, items, now=1_000_000):
        self.sleeps = []
        self.opener = FakeOpener({self.URL: items + ['{}']})
        return cs.Http(opener=self.opener, sleep=self.sleeps.append, now=lambda: now)

    def test_short_primary_limit_waits_then_succeeds(self):
        h = self.http([http_error(403, x_ratelimit_remaining=0, x_ratelimit_reset=1_000_010)])
        self.assertEqual(h.get(self.URL, {})[0], '{}')
        self.assertEqual(self.sleeps, [11])

    def test_long_primary_limit_gives_up_without_waiting(self):
        h = self.http([http_error(403, x_ratelimit_remaining=0, x_ratelimit_reset=1_003_600)])
        with self.assertRaises(cs.SourceError) as e:
            h.get(self.URL, {})
        self.assertEqual((e.exception.status, self.sleeps), ('rate_limited', []))

    def test_secondary_limit_honours_retry_after(self):
        h = self.http([http_error(429, retry_after=7)])
        h.get(self.URL, {})
        self.assertEqual(self.sleeps, [7])

    def test_server_errors_retry_with_backoff(self):
        h = self.http([http_error(502), http_error(503)])
        h.get(self.URL, {})
        self.assertEqual(self.sleeps, [2, 4])

    def test_persistent_server_error_is_reported(self):
        h = self.http([http_error(500)] * 4)
        with self.assertRaises(cs.SourceError) as e:
            h.get(self.URL, {})
        self.assertEqual(e.exception.status, 'http_500')

    def test_plain_403_and_404_fail_fast(self):
        for err, status in ((http_error(403), 'forbidden'), (http_error(404), 'http_404')):
            h = self.http([err] * 4)
            with self.assertRaises(cs.SourceError) as e:
                h.get(self.URL, {})
            self.assertEqual((e.exception.status, self.sleeps), (status, []))

    def test_network_errors_retry_then_report(self):
        h = self.http([urllib.error.URLError('down')] * 4)
        with self.assertRaises(cs.SourceError) as e:
            h.get(self.URL, {})
        self.assertEqual((e.exception.status, self.sleeps), ('network', [2, 4]))

    def test_rejects_non_https(self):
        with self.assertRaises(ValueError):
            cs.Http().get('http://example.com', {})


if __name__ == '__main__':
    unittest.main()

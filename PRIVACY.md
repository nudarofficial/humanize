# Privacy

## The Humanize skill

Humanize collects no data. It's a set of instructions and reference files that your AI agent reads on your own device or account. It has no server, no account, no analytics and no network calls, and the optional checker script runs locally without network access.

Whatever you paste for rewriting is handled by the AI product you use it with (for example Claude), under that product's privacy policy.

## The project website

The website at https://nudarofficial.github.io/humanize/ counts page views and clicks on its links and copy buttons with [GoatCounter](https://www.goatcounter.com/), a hosted analytics service. This applies only to the website, never to the skill.

- Counting uses no cookies and stores nothing in your browser.
- Nothing is loaded or counted if your browser sends Global Privacy Control or Do Not Track. To stop counting in one browser without either setting, open the site with `#toggle-goatcounter` at the end of the address. That stores one setting in your browser; open the address the same way again to undo it.
- The counts are used to see which pages, links and commands are useful. This project does not sell any data.

### What your browser sends

Checked by testing this site. For each page view, link click or copy-button click, your browser sends GoatCounter the page address and title (or the link's or button's name and the page language), the referring page, the screen size, the full query string of the page address (everything after the `?`) and whether the browser looks automated.

As with any web request, GoatCounter also receives your IP address and browser identification (User-Agent).

### Settings on this site

Checked in the site's GoatCounter dashboard on 28 December 2026.

- Data retention is set to 0, so counts are not deleted automatically.
- On: referrer and campaign values, browser and operating system, screen size, country, region (for the United States, Russia and China only) and sessions, which count a repeat visit once.
- Off: keeping a record of each individual page view, and browser languages.
- The dashboard is visible only to signed-in users.

### What GoatCounter's source code shows

Read in [GoatCounter's public source code](https://github.com/arp242/goatcounter) on 28 December 2026. The hosted service may run different code.

- The query string is not saved as a whole. On page views, the value of `utm_source`, `ref`, `src` or `source` can be kept as the referrer, and the value of `utm_campaign` or `campaign` as the campaign name, as written in the address. These values are not taken from click events.
- Ordinary counts have no field for your IP address or full User-Agent. Country and region are worked out from the IP address, and browser and operating system from the User-Agent.
- To count a repeat visit once, the server keeps your IP address and User-Agent together in a session, until about eight hours after your last visit. It holds them in memory, but writes them to its database when it shuts down and removes them when it starts again.
- A request flagged as automated is recorded separately, with its full User-Agent and page path, and deleted after 30 days.
- If processing a request fails, its details can be written to an error log.

### What has not been verified

- Whether the hosted service runs the code described above.
- What the hosted service's server and error logs record, and for how long. The query string is part of the address your browser requests, so it could appear in them.
- What its backups contain.

GoatCounter's own [privacy policy](https://www.goatcounter.com/help/privacy) and [notes on sessions](https://www.goatcounter.com/help/sessions) say that it does not store IP addresses or the full User-Agent, and that the session link is kept in memory only. The source code shows the exceptions listed above. The privacy policy also says that backups may keep data for up to 30 days.

## The GitHub repository

GitHub records views and clones of the repository and shows the totals to the repository owner. A daily job copies these totals to the repository's public `stats` branch: views, unique visitors, clones and unique cloners per day, the top referring sites, and downloads per release. Referring sites are reduced to a host name (such as github.com), without addresses, paths or query strings. A site is named only if it is a well-known public platform or sent at least three different visitors in GitHub's 14-day window; all others, and any IP address, are grouped as "other". GitHub's list of most viewed pages is not copied. The project's growth page shows some of these totals. These are counts only. GitHub gives the project no information about individual visitors, and none is published.

## Who handles the data

- GitHub hosts the website (GitHub Pages) and the repository, and receives your request whenever you open either one, under [GitHub's privacy statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).
- GoatCounter, operated by Martin Tournoij in Ireland, receives the website counts and stores them on Hetzner servers in Finland and Germany ([GoatCounter's privacy policy](https://www.goatcounter.com/help/privacy)).
- GoatCounter's counting script is delivered by the Bunny.net content delivery network, which receives the same request details as for any file your browser loads, such as your IP address and browser identification. It is contacted only when counting is on.
- Totals may be published, as the repository totals are above. Information about individual visits is never published.
- Links on the website lead to other sites (such as GitHub, Agensi and Wikipedia), which have their own privacy policies.

Questions: open an issue at https://github.com/nudarofficial/humanize/issues

Copyright © 2026 nudarofficial.

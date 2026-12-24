# Atlas

Atlas builds a local daily news briefing from public RSS feeds and Google News searches.
It groups related headlines, discounts likely wire copies, and links to the original reports.

## Quick start

On Windows, install PowerShell 7 and make sure curl.exe is available.
Double-click Refresh.cmd for a fresh 24-hour edition. This uses PowerShell 7
(pwsh.exe) and curl.exe. If Windows blocks a downloaded script, inspect the files
and follow your local security policy. No account or subscription is needed.
Enable daily refresh.cmd optionally registers the 7 AM local task after confirmation.
Keep this folder in place. The task runs when signed in. Reload open tabs after a run.
Delete Atlas Daily Brief in Windows Task Scheduler to stop or before moving.

## How to read it
The ten leading groups are selected by headline similarity and ranking rules.
The publisher filter keeps related coverage in the briefing for comparison.
All reports shows individual results. Source counts are report counts, not independent
confirmations. Check Sources and selection for timestamps, source counts and optional
service status. If every source fails the previous file stays in place.

The feed list includes direct publisher feeds, UN News and Google News discovery
for AP, Reuters, AFP and NHK. These searches can be incomplete or delayed. Google
results are headline links only. Language is preserved. Grouping mainly works in
English and can overlook translations and uncredited syndication. Near-identical
headlines and matching wire credits are discounted within the same group.
RSS article text, where present, is shortened to an excerpt. Curated snapshots are separate from the rolling feed.

## Optional services
Configure environment variables outside the folder. Never paste keys in feeds.txt
or the HTML files. Check your permissions and service costs before enabling.
CURRENTS_API_KEY enables one Currents request per refresh for English headline
discovery. Currents content is excluded from AI requests.
ATLAS_AI=1 plus OPENAI_API_KEY enables a paid OpenAI request using gpt-4.1-mini.
It sends the publisher names, titles and excerpts of up to three RSS reports
per shortlisted event. AI drafts may contain errors. Unavailable services fall
back to local coverage. No keys are written into the HTML.
For publishers that permit automated reading, article-domains.txt accepts one
exact HTTPS host per line. The default list is empty. For the first two direct
RSS reports per leading event the app can read structured articleBody text
and display a short excerpt. Redirects, missing fields or errors retain RSS.
Page extracts are excluded from AI. No subscription or access controls are bypassed.

## Development

| Location | Contents |
| --- | --- |
| [src](src/) | Windows collector, ranking logic and HTML template |
| [apps-script](apps-script/) | Google Apps Script collection and email job |
| [analysis](analysis/README.md) | Event grouping, verification, scoring and Python tests |
| [notebooks](notebooks/) | Synthetic model check and portable benchmark replay |
| [datasets](datasets/README.md) | Feed lists and instructions for private data |
| [benchmarks](benchmarks/README.md) | Malaysia coverage and Pahang experiments |
| [reports](reports/README.md) | Results, source links and review outcomes |
| [tests](tests/) | Windows smoke test and Apps Script grouping test |
| [tools](tools/) | Malaysia coverage test and private archive builder |

The root update.ps1 forwards existing scheduled tasks to the collector in src.
Refresh.cmd, Test-Currents.cmd and the two local configuration files still
work from the repository root. The Python research pipeline runs separately
from the daily email job.

Run the offline smoke test from the repository root with PowerShell 7.

~~~powershell
pwsh -NoProfile -File ./tests/smoke.ps1
node tests/cloud.cjs
python -B -m unittest discover -s analysis
pwsh -NoProfile -File ./Test-Currents.ps1 -SelfTest
pwsh -NoProfile -File ./tools/Test-Malaysia.ps1 -TestOnly
~~~

Use Node.js and Python 3.10+ for the JavaScript and Python tests. These
checks work in a fresh clone without article data, model downloads or keys.

Run a live refresh without opening the browser.

~~~powershell
pwsh -NoProfile -File ./update.ps1 -Quiet
~~~

The collector in src/update.ps1 calls src/events.ps1 to group and rank reports.
The renderer embeds the results in src/layout.txt to produce Daily Brief.html.
Generated editions stay local. Keep credentials out of the tracked feed list.

## Google Apps Script

[Run the cloud collection preview](apps-script/README.md) separately from the Windows app.

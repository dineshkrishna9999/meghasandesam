# Meghasandesam

**A free, open-source daily newspaper for developers and IT teams.**
See what shipped, which packages need attention and how other teams build their systems.
Reports about the same event share one headline, with links to the original sources.

**[Read today's paper](https://dineshkrishna9999.github.io/meghasandesam/)** ·
[Live](https://dineshkrishna9999.github.io/meghasandesam/live/) ·
[Archive](https://dineshkrishna9999.github.io/meghasandesam/archive/) ·
[Sources](https://dineshkrishna9999.github.io/meghasandesam/about/#sources) ·
[Follow via RSS](https://dineshkrishna9999.github.io/meghasandesam/rss.xml)

<a href="https://dineshkrishna9999.github.io/meghasandesam/">
  <!-- "scheme:dark" has no space here on purpose. With a space, GitHub's theme script drops the width rule and shows the phone picture on desktop. -->
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme:dark)" srcset="docs/mobile-dark.png">
    <source media="(max-width: 600px)" srcset="docs/mobile-light.png">
    <source media="(prefers-color-scheme: dark)" srcset="docs/briefing-dark.png">
    <img src="docs/briefing.png" width="100%" alt="Morning briefing with My Stack showing an alert for node-forge and stories about Ansible and Kubernetes">
  </picture>
</a>

The morning edition covers the 24 hours before **6 AM India time**. Live follows the rest
of the day. No account, AI ranking or reader analytics.

## Inside the paper

| Compare sources | Learn a concept | Check a package |
|:---|:---|:---|
| [![Four newsrooms, the official Google post and a Hacker News discussion grouped under one headline](docs/phone.png)](docs/phone.png) | [![Tech Curiosity explaining DNS with a troubleshooting example](docs/learn.png)](docs/learn.png) | [![Fix now showing affected packages, risk labels and fixed versions](docs/alerts.png)](docs/alerts.png) |
| [Open the story](https://dineshkrishna9999.github.io/meghasandesam/2026-12-30/google-confirms-hackers-stole-gemini-4-ai-model-61e898a4bad8/) | [Explore Architecture](https://dineshkrishna9999.github.io/meghasandesam/?topic=Architecture) | [See current alerts](https://dineshkrishna9999.github.io/meghasandesam/?topic=Fix+now) |

*Screenshots from the [30 December 2026 edition](https://dineshkrishna9999.github.io/meghasandesam/2026-12-30/). Select an image to enlarge it. Check the linked advisory for current guidance.*

**Follow your stack.** Choose technologies or enter package names such as `Ansible, node-forge`.
My Stack finds mentions, not installed dependencies. On quiet days it shows up to five dated
stories from the past week, never old package alerts.

**Read at your own pace.** Open **Covered by** to compare reports. Expand a **What is…?**
note for an example and a reference from the [Tech Curiosity glossary](web/src/curiosity.ts).
Bookmark stories for later. Your choices, bookmarks and last 20 opened articles stay in your browser.

**Share a story.** The share icon beside a bookmark links to the dated story and its sources.
On Live it shares the publisher's article. To share a whole section, select a topic and use
**Share** at the top of the page.

Browse [Releases](https://dineshkrishna9999.github.io/meghasandesam/?topic=Releases),
[AI tools and models](https://dineshkrishna9999.github.io/meghasandesam/?topic=AI) or
[Trending GitHub projects](https://dineshkrishna9999.github.io/meghasandesam/?topic=Trending).

*Meghasandesam* (మేఘసందేశం) is Telugu for "the message of the cloud". Say it
*may-gha-sun-day-shum*.

Funding, share prices, court cases and gadgets are left out. Every headline is the publisher's own
and opens a reading page with a link to the original article.

## Run locally

To preview the checked-in editions, use [Node.js](https://nodejs.org/) 22.23 or later:

```sh
git clone https://github.com/dineshkrishna9999/meghasandesam.git
cd meghasandesam/web
npm ci
npm run dev
```

Open [the local paper](http://localhost:4321/meghasandesam/). To populate Live or print a new
edition, run this from the repository root with [uv](https://docs.astral.sh/uv/):

```sh
uv run pressroom
```

This updates `live.json` and writes `editions/YYYY-MM-DD.json` if today's paper is missing.
Set `GITHUB_TOKEN` if GitHub limits your requests.

## How an item earns its place

**Stories.** The program collects the 24 hours before 6:00 in India. Later articles go to the Live
page. Engineering posts can be up to a week old, but each one is printed once. The program drops
headlines that do not help developers, and joins articles about the same event by comparing their
words. More independent newsrooms, more Hacker News points, an official source and fresh news move a
story up. When all four topics have enough stories, the first ten include at most three per topic.
If there are gaps, the next ranked stories fill them.
The paper also separates consecutive stories from one publisher when another publisher covers
the same topic.

**Fix now.** Problems come from the [GitHub Advisory Database](https://github.com/advisories). A
package needs 1 million downloads a week on npm or PyPI. Other ecosystems have no simple count, so
only critical problems are normally shown. Problems that
[CISA](https://www.cisa.gov/known-exploited-vulnerabilities-catalog) sees in real attacks come
first regardless of downloads. Within a risk level, the list rotates between ecosystems so a
popular registry cannot crowd out the rest. This is a short list and not a full security check.

**Trending.** New GitHub repositories and Hugging Face models from the last 7 days with the most
stars or likes. Each one is printed once. Popular does not mean safe.

## Help improve the paper

- [Suggest a term](https://github.com/dineshkrishna9999/meghasandesam/issues/new?title=Tech%20Curiosity%3A%20)
  for **Tech Curiosity** with a headline where it appeared and a link to the
  project's documentation.
- [Suggest a source](https://github.com/dineshkrishna9999/meghasandesam/issues/new?title=Suggest%20a%20source%3A%20).
  Include its RSS or Atom URL and an example of a post that helped you at work.
- [Report a mistake](https://github.com/dineshkrishna9999/meghasandesam/issues/new).
  Include the edition date and links to the stories that were missed, misclassified or grouped incorrectly.
- To contribute a feed, check the [source directory](https://dineshkrishna9999.github.io/meghasandesam/about/#sources)
  first. Add a `[[sources]]` entry in `paper.toml` and run `uv run pressroom` to check that it returns entries.

## Make your own paper

1. Fork this repo.
2. Edit [`paper.toml`](paper.toml). It holds the name, web address, press hour,
   keywords and sources. Set `url` to your Pages address, including the repository path,
   and `repository` to your fork's GitHub URL.
3. Replace `share.png` and `favicon.svg` in `web/public`.
4. In the repo settings, open **Pages** and set the source to **GitHub Actions**.
5. Open the **Actions** tab, turn on workflows, and run **Publish**.

Live refreshes are scheduled at minute 37 UTC each hour (minute 07 in India). The first run after the press
hour prints the new edition. An extra run at 06:19 India time gives the morning paper a second
chance if GitHub skips the 06:07 run. The workflow checks the front page, dated edition, RSS
and Live before saving the paper. If the timer is late, run **Actions → Publish → Run workflow**.

The 04:07 and 05:07 IST runs prepare an early copy from Live if stories are available.
At 06:00, the browser switches to the dated page and shows the collection time.
The next successful run replaces it with the full paper, including late stories and projects.
Only final editions enter RSS and the archive. The switch needs JavaScript, a correct device
clock and a successful early deployment. It is a display rule, not a private embargo.

## GitHub-only backup

This paper does not require a computer to stay online. **Press watch** runs a batch of
24 checks on GitHub. Each check waits on the `press-clock` environment for 59 minutes
before getting a runner. It requests **Publish** only if there is no active run, no
successful run started in the last 55 minutes and no recent failed attempt (15 minutes).
Checks ignore runs started before 06:00 India time when a new edition is due.

Pushes to `main`, a six-hour schedule and manual starts queue batches. Only one runs
at a time. GitHub may replace an older pending batch. This is not an exact delivery
guarantee: if no new batch starts, use **Actions → Press watch → Run workflow**.
For an immediate refresh, use **Publish** instead. To turn the backup off, disable
**Press watch** and cancel its active and pending runs. Leave **Publish** enabled.

The backup targets this repository only. Its `press-clock` wait timer is configured
in **Settings → Environments**, not in the checkout. It uses GitHub's built-in token
with Actions write permission and does not check out code or need a personal token.

## Optional controls and reading briefs

On a Mac with Homebrew Python and GitHub CLI in `/opt/homebrew/bin`, sign in with `gh auth login`.
Run `python3 src/pressroom/publish_backup.py install` to create **Desktop/Meghasandesam**.
The controls target `dineshkrishna9999/meghasandesam` on `main`. Installing does not start a timer.

- **Publish Now** requests a GitHub build, even on battery. It refreshes Live and only prints
  the morning edition if missing. It does not push local changes.
- **Status** shows the local timer, recent checks and latest GitHub run.
- **Start Hourly** replaces the local timer. Pick charger only or include battery. It checks
  at minute 10 of each local hour, skipping active jobs and recent successes.
- **Stop Mac Timer** removes the local schedule. GitHub's own schedule continues.

Only the optional Mac controls require a logged-in, online Mac. Sleeping can delay a local check.
No persistent worker or dummy commits are required.

For optional briefs, set `GEMINI_API_KEY` in **Settings → Secrets and variables → Actions**
on GitHub. Use a free-tier project without billing if you want to avoid charges. Do not put a
key in a file or the website. With a key in the local environment, run
`uv run python -m pressroom.briefs` after `uv run pressroom`, then rebuild the website.
The generator submits public headline URLs to [Gemini URL Context](https://ai.google.dev/gemini-api/docs/url-context),
not reader preferences or browsing history. Free-tier data may be used by Google to improve products.
Only responses citing the requested URL are shown. A citation does not guarantee accuracy.
The build tries up to 12 uncached articles per run and reuses `.briefs/` via GitHub Actions cache.
Without a key, quota or readable source, the reader still shows available sources and learning notes.

## Development

```sh
uv run pytest
uv run ruff check .
uv run mypy
cd web && npm run check
```

## Licence

The code is [MIT](LICENSE). Headlines, articles and pictures belong to their publishers.
Pictures are not copied. They load from the publisher's server, with credit and a link.

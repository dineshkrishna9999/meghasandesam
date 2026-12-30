# Meghasandesam

**An open-source daily newspaper for people who build and run software.**
Read the morning edition in a few minutes, then check Live for what changed since press time.
No accounts, AI ranking or reader analytics.

**[Read the paper](https://dineshkrishna9999.github.io/meghasandesam/)** ·
[Live updates](https://dineshkrishna9999.github.io/meghasandesam/live/) ·
[Search editions](https://dineshkrishna9999.github.io/meghasandesam/archive/) ·
[RSS](https://dineshkrishna9999.github.io/meghasandesam/rss.xml) ·
[Browse sources](https://dineshkrishna9999.github.io/meghasandesam/about/#sources)

[![Desktop morning briefing with release and engineering picks](docs/briefing.png)](https://dineshkrishna9999.github.io/meghasandesam/)

## What to read

Use **My Stack** on the front page or Live to follow technologies and packages. Choose from
the list or enter names like `Ansible, node-forge`. Matches are based on mentions, not a scan
of your dependencies. Your choices stay in this browser and are not included in shared links.
If nothing matches on the current page, My Stack shows up to five matching stories from earlier
editions published in the past seven days, with dates. It does not resurface old package alerts.

Bookmark a story to keep it in **Reading list**. The same list shows the last 20 articles
you opened in this browser. Clearing history leaves your bookmarks in place.

**Tech Curiosity** adds an optional “What is…?” beside selected stories. Open it for a plain
English explanation, a practical example and a reference. These notes come from a
[small glossary](web/src/curiosity.ts), not from the publisher's article.

- **Fix now:** security problems in packages that many people use, and the version that fixes them.
- **AI:** new models, and changes to the AI tools that developers use.
- **Releases:** new versions of languages, frameworks and tools.
- **Architecture:** how companies build large systems, and what they learn when these fail.
- **Trending:** new GitHub projects that are popular this week.

*Meghasandesam* (మేఘసందేశం) is Telugu for "the message of the cloud". Say it
*may-gha-sun-day-shum*.

Funding, share prices, court cases and gadgets are left out. Every headline is the publisher's own
and links to the original article.

Open **Covered by** to compare reports and find the official announcement. Select a topic and
use **Share** to send that section of the dated paper to a teammate.
The share icon beside a bookmark links to the story and its sources in that edition.
On Live it shares the original article, since the Live page changes throughout the day.

<details>
<summary>See the phone layout in dark mode</summary>

<img src="docs/phone.png" width="320" alt="Mobile briefing and top story with a link to four newsrooms">

</details>

## Print an edition

You need [uv](https://docs.astral.sh/uv/).

```sh
uv run pressroom
```

This updates `live.json`. It also writes `editions/YYYY-MM-DD.json` if today's paper is missing. To
see them as a newspaper, you also need [Node.js](https://nodejs.org) 22.23 or later:

```sh
cd web
npm install
npm run dev
```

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

- Suggest a term for **Tech Curiosity** with a headline where it appeared and a link to the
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

Live refreshes are scheduled at minutes 7 and 37 of each hour. The first run after the press
hour prints the new edition. An extra run at 06:19 India time gives the morning paper a second
chance if GitHub skips the 06:07 run. The workflow checks the front page, dated edition, RSS
and Live before saving the paper. If the timer is late, run **Actions → Publish → Run workflow**.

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

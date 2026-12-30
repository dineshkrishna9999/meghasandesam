# Meghasandesam

**The tech newspaper for people who build software.** Every morning it tells you what to fix, what
launched and what to learn. No AI. No accounts. No tracking.

- **Fix now:** security problems in packages that many people use, and the version that fixes them.
- **AI:** new models, and changes to the AI tools that developers use.
- **Releases:** new versions of languages, frameworks and tools.
- **Architecture:** how companies build large systems, and what they learn when these fail.
- **Trending:** new GitHub projects that are popular this week.

*Meghasandesam* (మేఘసందేశం) is Telugu for "the message of the cloud". Say it
*may-gha-sun-day-shum*.

Funding, share prices, court cases and gadgets are left out. Every headline is the publisher's own
and links to the original article.

**[Read today's paper](https://dineshkrishna9999.github.io/meghasandesam/)** or
**[see the live news](https://dineshkrishna9999.github.io/meghasandesam/live/)**

[![Meghasandesam, The Tech Newspaper](web/public/share.png)](https://dineshkrishna9999.github.io/meghasandesam/)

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
story up.

**Fix now.** Problems come from the [GitHub Advisory Database](https://github.com/advisories). A
package needs 1 million downloads a week on npm or PyPI. Other ecosystems have no simple count, so
only critical problems are shown. A problem that
[CISA](https://www.cisa.gov/known-exploited-vulnerabilities-catalog) sees in real attacks is always
shown, and comes first. This is a short list and not a full security check.

**Trending.** New GitHub repositories and Hugging Face models from the last 7 days with the most
stars or likes. Each one is printed once. Popular does not mean safe.

Grouping uses word overlap, so it can make mistakes. If you see one, please open an issue.

## Make your own paper

1. Fork this repo.
2. Edit [`paper.toml`](paper.toml). It holds the name, web address, press hour,
   keywords and sources.
3. Replace `share.png` and `favicon.svg` in `web/public`.
4. In the repo settings, open **Pages** and set the source to **GitHub Actions**.
5. Open the **Actions** tab, turn on workflows, and run **Publish**.

The Live page then updates about every 30 minutes, and a new edition prints after your press hour.
GitHub can start these jobs late.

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

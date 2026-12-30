# Meghasandesam

**The Tech Newspaper.** One front page every morning and live news all day, built from public feeds.
No AI. No accounts. No tracking.

*Meghasandesam* (మేఘసందేశం) is Telugu for "the message of the cloud". Say it
*may-gha-sun-day-shum*.

It reads 40 sources and Hacker News, joins articles about the same event, and ranks each story by
how many independent newsrooms cover it. Every headline is the publisher's own and links to the
original article.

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

## How a story earns its place

1. Collect the 24 hours of articles before 6:00 in India. Later articles go to the Live page. Drop
   deals, quizzes, reviews and guides.
2. Join articles about the same event by comparing their words.
3. Count independent newsrooms. Shared owners and copied agency reports count once.
4. Add weight for a clear event, an official source and fresh news.
5. Use Hacker News points only to separate stories that are nearly equal.

Official posts and popular links that no newsroom covered go to a separate wire.

Grouping uses word overlap, so it can make mistakes. If you see one, please open an issue.

## Make your own paper

1. Fork this repo.
2. Edit [`paper.toml`](paper.toml). It holds the name, web address, press hour, sections,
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

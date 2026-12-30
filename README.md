# Meghasandesam

**The Tech Newspaper.** One front page a day, built from public feeds. No AI. No accounts. No
tracking.

*Meghasandesam* (మేఘసందేశం) is Telugu for "the message of the cloud". Say it
*may-gha-san-day-sham*.

It reads 40 sources and Hacker News, joins articles about the same event, and ranks each story by
how many independent newsrooms cover it. Every headline is the publisher's own and links to the
original article.

> Early work. The engine runs. The website comes next.

## Print an edition

You need [uv](https://docs.astral.sh/uv/).

```sh
uv run pressroom
```

This writes `editions/YYYY-MM-DD.json`.

## How a story earns its place

1. Collect the last 36 hours of articles. Drop deals, quizzes, reviews and guides.
2. Join articles about the same event by comparing their words.
3. Count independent newsrooms. Shared owners and copied agency reports count once.
4. Add weight for a clear event, an official source and fresh news.
5. Use Hacker News points only to separate stories that are nearly equal.

Official posts and popular links that no newsroom covered go to a separate wire.

Grouping uses word overlap, so it can make mistakes. If you see one, please open an issue.

## Make your own paper

Edit [`paper.toml`](paper.toml). It holds the name, sections, keywords and sources.

## Development

```sh
uv run pytest
uv run ruff check .
uv run mypy
```

## Licence

The code is [MIT](LICENSE). Headlines and articles belong to their publishers.

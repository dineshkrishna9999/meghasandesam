import rss from "@astrojs/rss";
import type { APIContext } from "astro";
import { formatDate, newestFirst, pagePath } from "../editions";
import { paper } from "../paper";

export async function GET(context: APIContext) {
  const editions = await newestFirst();
  return rss({
    title: `${paper.name}: ${paper.tagline}`,
    description: paper.description,
    site: new URL(pagePath(), context.site!),
    items: editions.map(({ id, data }) => ({
      title: `${formatDate(data.date)}: ${data.stories[0]?.headline.title}`,
      description: data.stories.slice(0, 3).map(({ headline }) =>
        `${headline.publisher}: ${headline.title}`
      ).join(" · "),
      link: pagePath(`${id}/`),
      pubDate: data.built_at,
    })),
  });
}

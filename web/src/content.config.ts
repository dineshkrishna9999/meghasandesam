import { defineCollection } from "astro:content";
import { glob } from "astro/loaders";
import { z } from "astro/zod";

const link = z.object({
  title: z.string(),
  url: z.url({ protocol: /^https?$/ }),
  publisher: z.string(),
  origin: z.enum(["newsroom", "official", "community"]),
  published_at: z.coerce.date(),
});

const story = z.object({
  section: z.string(),
  headline: link,
  coverage: z.array(link),
  // Editions printed before pictures were added do not have this field.
  image: z.object({ url: z.url(), publisher: z.string(), article_url: z.url() }).nullish(),
  newsroom_count: z.number(),
  discussion_url: z.url().nullable(),
  discussion_points: z.number(),
});

const editions = defineCollection({
  loader: glob({ base: "../editions", pattern: "*.json" }),
  schema: z.object({
    date: z.coerce.date(),
    built_at: z.coerce.date(),
    lead_style: z.enum(["banner", "standard", "none"]),
    stories: z.array(story).min(1),
    wire: z.array(story),
  }),
});

const live = defineCollection({
  loader: glob({ base: "..", pattern: "live.json" }),
  schema: z.object({ built_at: z.coerce.date(), stories: z.array(story) }),
});

export const collections = { editions, live };

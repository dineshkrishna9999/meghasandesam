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
  image: z.object({ url: z.url(), publisher: z.string(), article_url: z.url() }).nullable(),
  newsroom_count: z.number(),
  discussion_url: z.url().nullable(),
  discussion_points: z.number(),
});

const alert = z.object({
  package: z.string(),
  ecosystem: z.string(),
  severity: z.enum(["low", "medium", "high", "critical"]),
  summary: z.string(),
  url: z.url({ protocol: /^https$/ }),
  fixed_in: z.string().nullable(),
  weekly_downloads: z.number().nullable(),
  is_malware: z.boolean(),
  is_exploited: z.boolean(),
});

const project = z.object({
  kind: z.enum(["repository", "model"]),
  name: z.string(),
  about: z.string(),
  url: z.url({ protocol: /^https$/ }),
  likes: z.number(),
});

const edition = z.object({
  date: z.coerce.date(),
  built_at: z.coerce.date(),
  alerts: z.array(alert),
  stories: z.array(story).min(1),
  projects: z.array(project),
});

const editions = defineCollection({
  loader: glob({ base: "../editions", pattern: "*.json" }),
  schema: edition,
});

const live = defineCollection({
  loader: glob({ base: "..", pattern: "live.json" }),
  schema: z.object({
    built_at: z.coerce.date(),
    alerts: z.array(alert),
    stories: z.array(story),
    preview: edition.nullish(),
  }),
});

export const collections = { editions, live };

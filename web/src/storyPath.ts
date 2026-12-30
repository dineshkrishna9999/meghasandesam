import { createHash } from "node:crypto";
import { pagePath, type Story } from "./editions";

export function storySlug(story: Story): string {
  const { title, url } = story.headline;
  const words = title.toLowerCase().match(/[a-z0-9]+/g)?.slice(0, 8).join("-") || "story";
  // Two publishers can use the same headline. Rank can change on a reprint.
  const id = createHash("sha256").update(url).digest("hex").slice(0, 12);
  return `${words.slice(0, 72)}-${id}`;
}

export function storyPath(date: string, story: Story): string {
  return pagePath(`${date}/${storySlug(story)}/`);
}

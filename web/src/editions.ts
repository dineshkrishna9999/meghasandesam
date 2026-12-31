import { getCollection, getEntry, type CollectionEntry } from "astro:content";
import { paper } from "./paper";

export type Edition = CollectionEntry<"editions">;
export type Story = Edition["data"]["stories"][number];
export type Link = Story["headline"];
export type Alert = Edition["data"]["alerts"][number];
export type Project = Edition["data"]["projects"][number];
export type Page = "paper" | "live";

// The engine uses the same names, except for Trending, which holds projects and not stories.
export const Topic = {
  fixNow: "Fix now",
  ai: "AI",
  releases: "Releases",
  architecture: "Architecture",
  trending: "Trending",
} as const;
export type Topic = (typeof Topic)[keyof typeof Topic];

interface News {
  alerts: Alert[];
  stories: Story[];
  projects?: Project[];
}

export function topicOf(project: Project): Topic {
  return project.kind === "model" ? Topic.ai : Topic.trending;
}

/** Return the topics that have something to read, in reading order. */
export function findTopics({ alerts, stories, projects = [] }: News): Topic[] {
  const found = new Set<string>([
    ...alerts.map(() => Topic.fixNow),
    ...stories.map((story) => story.section),
    ...projects.map(topicOf),
  ]);
  return Object.values(Topic).filter((topic) => found.has(topic));
}

const longDate = new Intl.DateTimeFormat("en-GB", { dateStyle: "full", timeZone: "UTC" });
const clock = new Intl.DateTimeFormat("en-GB", {
  hour: "numeric",
  minute: "2-digit",
  hour12: true,
  timeZone: paper.timezone,
  timeZoneName: "short",
});

export async function newestFirst(): Promise<Edition[]> {
  const editions = await getCollection("editions");
  return editions.sort((a, b) => b.id.localeCompare(a.id));
}

export async function earlyCopy(latest: Edition) {
  const live = await getEntry("live", "live");
  const data = live?.data.preview;
  if (!live || !data || data.built_at <= latest.data.built_at) return;
  return { id: data.date.toISOString().slice(0, 10), data, collected: live.data.built_at };
}

export function formatDate(date: Date): string {
  return longDate.format(date);
}

export function formatTime(date: Date): string {
  return clock.format(date);
}

export function pagePath(path = ""): string {
  return `${import.meta.env.BASE_URL.replace(/\/$/, "")}/${path}`;
}

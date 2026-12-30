import { getCollection, type CollectionEntry } from "astro:content";
import { paper } from "./paper";

export type Edition = CollectionEntry<"editions">;
export type Story = Edition["data"]["stories"][number];
export type Link = Story["headline"];
export type Page = "paper" | "live";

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

export function formatDate(date: Date): string {
  return longDate.format(date);
}

export function formatTime(date: Date): string {
  return clock.format(date);
}

export function pagePath(path = ""): string {
  return `${import.meta.env.BASE_URL.replace(/\/$/, "")}/${path}`;
}

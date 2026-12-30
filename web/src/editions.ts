import { getCollection, type CollectionEntry } from "astro:content";

export type Edition = CollectionEntry<"editions">;
export type Story = Edition["data"]["stories"][number];
export type Link = Story["headline"];

const longDate = new Intl.DateTimeFormat("en-GB", { dateStyle: "full", timeZone: "UTC" });

export async function newestFirst(): Promise<Edition[]> {
  const editions = await getCollection("editions");
  return editions.sort((a, b) => b.id.localeCompare(a.id));
}

export function formatDate(date: Date): string {
  return longDate.format(date);
}

export function pagePath(path = ""): string {
  return `${import.meta.env.BASE_URL.replace(/\/$/, "")}/${path}`;
}

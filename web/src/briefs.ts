import { readFileSync } from "node:fs";

export const notes = new Map<string, string>();
try {
  const data = JSON.parse(readFileSync("../.briefs/notes.json", "utf8"));
  for (const [url, text] of Object.entries(data)) {
    if (typeof text === "string" && text.length <= 800) notes.set(url, text);
  }
} catch {
  // No cache on the first build or when optional generation is unavailable.
}

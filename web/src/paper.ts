import { readFileSync } from "node:fs";
import { parse } from "smol-toml";

interface Source {
  name: string;
  url: string;
  kind: "newsroom" | "official" | "releases";
  site?: string;
  section?: string;
}

interface Paper {
  name: string;
  tagline: string;
  description: string;
  native_name?: string;
  name_meaning?: string;
  url: string;
  repository: string;
  timezone: string;
  press_hour: number;
  sources: Source[];
}

// npm runs every script from web/, so this path is stable. The engine validates the file.
export const paper = parse(readFileSync("../paper.toml", "utf-8")) as unknown as Paper;

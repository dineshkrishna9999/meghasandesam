import { defineConfig } from "astro/config";
import { paper } from "./src/paper";

const { origin, pathname } = new URL(paper.url);

export default defineConfig({
  site: origin,
  base: pathname,
  trailingSlash: "always",
});

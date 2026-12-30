export const groups = {
  "Languages": ["Java", "JavaScript", "TypeScript", "Python", "Go", "Rust", "C++", "C#", "PHP", "Kotlin"],
  "Frameworks and tools": ["Spring Boot", "React", "Next.js", "Node.js", "Django", "Laravel", ".NET", "GitHub"],
  "Cloud and operations": ["Linux", "Windows", "AWS", "Azure", "Google Cloud", "Docker", "Kubernetes", "Terraform"],
  "Data and AI": ["PostgreSQL", "MySQL", "Redis", "MongoDB", "OpenAI", "Claude", "Gemini", "Hugging Face"],
};

const aliases: Record<string, string[]> = {
  "Node.js": ["nodejs", "npm"],
  "Next.js": ["nextjs"],
  Python: ["pip", "pypi"],
  Java: ["maven"],
  Rust: ["cargo", "crates.io"],
  PHP: ["composer"],
  ".NET": ["dotnet", "nuget"],
  "C#": ["csharp"],
  AWS: ["Amazon Web Services"],
  "Google Cloud": ["GCP"],
  Kubernetes: ["k8s"],
  PostgreSQL: ["postgres"],
  OpenAI: ["ChatGPT"],
};

export function matcher(term: string): RegExp {
  // Ordinary verbs such as "go rogue" should not count as language updates.
  if (term === "Go") return /\b(?:Go|[Gg]olang|[Gg][Oo](?=\s+\d+\.|:))\b/u;
  const names = [term, ...(Object.hasOwn(aliases, term) ? aliases[term] : [])];
  const pattern = names.map((name) => name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|");
  return new RegExp(`(?<![\\p{L}\\p{N}_])(?:${pattern})(?![\\p{L}\\p{N}_])`, "iu");
}

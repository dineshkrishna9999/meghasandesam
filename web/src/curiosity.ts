// Match headlines only. A source name or a related report can refer to a different subject.
const concepts = [
  {
    match: /\b(?:MCP|Model Context Protocol)\b/i,
    name: "MCP",
    explanation: "The Model Context Protocol gives AI apps a common way to connect to tools and data. A tool author can build one connector for several compatible apps.",
    example: "A coding assistant could use an issue tracker’s MCP server to read a ticket you give it permission to access.",
    docs: "https://modelcontextprotocol.io/docs/getting-started/intro",
  },
  {
    match: /\b(?:infrastructure as code|IaC)\b/i,
    name: "infrastructure as code",
    explanation: "You describe infrastructure in files instead of setting it up by hand. Teams can review the changes and repeat the setup.",
    example: "A team can use the same network configuration for staging and production, changing only the environment settings.",
    docs: "https://developer.hashicorp.com/terraform/intro",
  },
  {
    match: /\b(?:Kubernetes|K8s)\b/i,
    name: "Kubernetes",
    explanation: "Kubernetes runs applications in containers across a group of machines. It works to keep the running system in the state you requested.",
    example: "Ask for three copies of a web service. If one fails, Kubernetes can start a replacement.",
    docs: "https://kubernetes.io/docs/concepts/overview/",
  },
  {
    match: /\bDNS\b/i,
    name: "DNS",
    explanation: "The Domain Name System lets software look up information about a domain, including the addresses of its servers.",
    example: "If a site works by IP address but not by name, an outdated DNS record is one thing to check.",
    docs: "https://www.cloudflare.com/learning/dns/what-is-dns/",
  },
  {
    match: /\bglibc\b/i,
    name: "glibc",
    explanation: "The GNU C Library provides common functions that many Linux programs use to work with the operating system.",
    example: "Two unrelated apps can both rely on glibc to look up a server address. A library update can matter to both.",
    docs: "https://www.gnu.org/software/libc/",
  },
  {
    match: /\bCeph\b/i,
    name: "Ceph",
    explanation: "Ceph combines disks across multiple servers into a shared storage system. It can keep data available when a disk fails.",
    example: "A cloud team can use Ceph to provide virtual disks to machines running on different hosts.",
    docs: "https://docs.ceph.com/en/latest/architecture/",
  },
];

export function conceptFor(title: string) {
  return concepts.find((concept) => concept.match.test(title));
}

// ─────────────────────────────────────────────────────────────────────────
// Edit this file to update your profile, links, and external writing.
// Everything below is sourced from your resume + the blog links you gave me.
// ─────────────────────────────────────────────────────────────────────────

export const profile = {
  name: "Rehmanali Momin",
  role: "Lead Backend Engineer",
  company: "Nightfall.AI",
  // One-liner shown under the name.
  tagline:
    "Distributed systems, data platforms, and AI-native backends — built for scale and reliability.",
  // Landing intro. A couple of short paragraphs in your voice.
  intro: [
    "I'm a backend engineer with 8+ years building large-scale distributed systems and data platforms. I work at the layer where reliability, cost, and scale collide — storage re-architectures moving billions of records, ingestion pipelines doing millions of events a day, and the observability that keeps them honest.",
    "Right now I lead platform engineering for data-loss prevention across the SaaS apps enterprises live in, and I'm pushing on agentic, AI-driven software development — embedding AI through coding, review, deployment, and on-call to multiply what a team can ship.",
  ],
  email: "rehmanmomin@gmail.com",
  location: "Bengaluru, India",
};

export const github = "https://github.com/RehmanaliMomin";

export const socials = [
  { label: "GitHub", href: github },
  { label: "LinkedIn", href: "https://www.linkedin.com/in/rehmanali-momin/" },
  { label: "Medium", href: "https://medium.com/@rehmanmomin" },
  { label: "Email", href: "mailto:rehmanmomin@gmail.com" },
];

// Open-source projects. Shown on the home page in this order.
export const projects = [
  {
    name: "secretrail",
    href: `${github}/secretrail`,
    blurb:
      "Finds the secrets you've already sent to AI coding agents. Scans Claude Code, Codex, Cursor, Gemini CLI and OpenClaw transcripts on your machine: gigabytes in under a second, 100% local, with masked output and a redact command.",
    lang: "Go",
    install: "brew install RehmanaliMomin/tap/secretrail",
  },
  {
    name: "dafuq",
    href: `${github}/dafuq`,
    blurb:
      "Fixes your previous console command. A fast rebuild of thefuck: all 169 rules ported and passing its full test suite, about 5× faster, with a local-first AI fallback and a mode coding agents can call.",
    lang: "Go",
    install: "brew install RehmanaliMomin/tap/dafuq",
  },
  {
    name: "busfactor",
    href: `${github}/busfactor`,
    blurb:
      "Finds the code that only one person (or nobody left) understands. Bus factor per directory from git history, a CODEOWNERS audit, and a CI gate for critical paths. Analyses all of Kubernetes in about 15 seconds.",
    lang: "Go",
    install: "brew install RehmanaliMomin/tap/busfactor",
  },
  {
    name: "git-confess",
    href: `${github}/git-confess`,
    blurb:
      "Writes your standup from git and your coding-agent history. A clean professional summary by default, and an --honest mode for what really happened.",
    lang: "Go",
    install: "brew install RehmanaliMomin/tap/git-confess",
  },
  {
    name: "womm",
    href: `${github}/womm`,
    blurb:
      "Works On My Machine: works out what a project really needs (toolchain versions, undocumented tools, services, env vars) and generates a reproducible devcontainer, so it works on everyone's machine.",
    lang: "Go",
    install: "brew install RehmanaliMomin/tap/womm",
  },
];

export const experience = [
  {
    org: "Nightfall.AI",
    role: "Engineering — Platform / DLP",
    period: "Mar 2026 – Present",
    points: [
      "Lead the platform powering data-loss prevention across the SaaS apps enterprises run on.",
      "Scaling the Historical Scan Platform and real-time integration services to billions of records with strong reliability and observability.",
      "Championing an agentic-AI-driven SDLC — embedding AI assistants across coding, triage, review, deployment, and on-call.",
    ],
  },
  {
    org: "Observe.AI",
    role: "SDE I → SDE III",
    period: "Dec 2020 – Jan 2026",
    points: [
      "Re-architected the storage layer for 2B+ interactions onto S3 + Snowflake + Kafka — 95% MongoDB footprint reduction, 30% cost cut, zero-downtime migration.",
      "Redesigned the Snowflake warehouse strategy with compute/storage tuning and ML-driven autoscaling, saving $800k+ annually as org-wide SME.",
      "Built a workflow-agnostic reconciliation engine with atomic stage claims, stage-aware retries, and queue replays — turning DLQ-driven recovery into a self-healing system.",
      "Designed an agentic, multimodal AutoQA platform using planning + execution agents over transcripts, KBs, and screen recordings.",
      "Re-designed ElasticSearch into a multi-tenant, horizontally scalable cluster — 10× ingestion scale and improved search latency.",
    ],
  },
  {
    org: "Boeing India",
    role: "Full Stack Developer",
    period: "Jun 2018 – Dec 2020",
    points: [
      "Modernized legacy monoliths to Angular + scalable backend services adopted across Boeing programs.",
      "Built CI/CD pipelines with SonarQube & Coverity, raising quality and delivery velocity.",
    ],
  },
  {
    org: "FeetApart Wellness",
    role: "Software Engineer",
    period: "Jul 2017 – Jun 2018",
    points: [
      "Built RESTful microservices powering web/mobile wellness apps and automated customer-success workflows.",
    ],
  },
];

export const skills = {
  Languages: "Go, Java, JavaScript, TypeScript, Python, C#",
  "Data & Storage":
    "MongoDB, Snowflake, ElasticSearch, S3, Redis, MySQL, SQL Server, Neo4j",
  "Tools & Infra": "AWS, Kafka, Kong, Looker, Hevodata, n8n, Git, Cursor",
};

export const education = [
  {
    school: "NIT Surat",
    degree: "B.Tech, Electrical Engineering",
    period: "2013 – 2017",
  },
];

// Externally published articles (Medium, company blogs, etc.).
export const writing = [
  {
    title: "Calibrating Engineering Impact Beyond Commit Counts",
    href: "https://medium.com/@rehmanmomin/calibrating-engineering-impact-beyond-commit-counts-0dc54425df20",
    venue: "Medium",
    date: "2025-09-24",
    blurb:
      "What performance reviews get wrong about measuring an engineer's impact — and what to look at instead of code metrics.",
  },
  {
    title:
      "The Death of Long-Form Video: Why LLMs Make Hours-Long Content Obsolete",
    href: "https://medium.com/@rehmanmomin/the-death-of-long-form-video-why-llms-make-hours-long-content-obsolete-dfaee4c8aab0",
    venue: "Medium",
    date: "2025-08-16",
    blurb:
      "When you can extract, analyze, and converse with any video in seconds, the hours-long format stops being the unit of consumption.",
  },
  {
    title: "The Unfashionable Art of Actually Learning Things",
    href: "https://medium.com/@rehmanmomin/the-unfashionable-art-of-actually-learning-things-0cc7359dbb88",
    venue: "Medium",
    date: "2025-08-14",
    blurb:
      "A case for slow, hand-written, deliberately inefficient learning in an age that optimizes it away.",
  },
  {
    title:
      "How Observe.ai Migrated 1.8 Billion Documents with High Throughput and Zero Downtime",
    href: "https://www.observe.ai/blog/how-observe-ai-migrated-1-8-billion-documents-with-high-throughput-and-zero-downtime",
    venue: "Observe.ai Engineering",
    date: "2025-08-04",
    blurb:
      "Moving 1.8B interaction documents off legacy MongoDB onto S3 + Snowflake at 6,000 docs/sec — backfilled in four days with minimal disruption.",
  },
];

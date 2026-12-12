// ─────────────────────────────────────────────────────────────────────────
// Edit this file to update your profile, links, and external writing.
// Everything below is sourced from your resume + the blog links you gave me.
// ─────────────────────────────────────────────────────────────────────────

export const profile = {
  name: "Rehmanali Momin",
  role: "Staff Engineer",
  company: "Nightfall.AI",
  // One-liner shown under the name.
  tagline:
    "Staff Engineer (9+ years) designing zero-to-one backend platforms across distributed systems, data infrastructure, and AI security.",
  // Landing intro. A couple of short paragraphs in your voice.
  intro: [
    "I'm a Staff Engineer with 9+ years of experience designing and shipping zero-to-one backend platforms across distributed systems, data infrastructure, and AI security — owning them from architecture through load testing, launch, and on-call. Past work includes migrating 2B+ records with zero downtime and $800k+ a year in infrastructure savings.",
    "At Nightfall.AI, I build agentic AI systems and AI security infrastructure — from an end-to-end SecOps Copilot and inline AI DLP to a multi-tenant MCP Gateway and compliance-API scanning — while setting standards for agent-driven development and mentoring engineers across teams.",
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

export interface ExperiencePoint {
  label?: string;
  text: string;
}

export interface ExperienceItem {
  org: string;
  role: string;
  period: string;
  points: ExperiencePoint[];
}

export const experience: ExperienceItem[] = [
  {
    org: "Nightfall.AI",
    role: "Staff Engineer",
    period: "Feb 2026 – Present",
    points: [
      {
        label: "SecOps Copilot",
        text: "Architected and built Nightfall's agentic AI copilot end to end (LangGraph, Claude on AWS Bedrock) — answering security teams' questions, sending scheduled briefs, and proposing approval-gated fixes. Built the harness, RAG over product docs, per-tenant MCP/gRPC tools, verified Snowflake queries, and LLM-as-judge evals covering 105 of 113 product scenarios.",
      },
      {
        label: "Inline AI DLP",
        text: "Built a Go service from scratch that scans AI-agent prompts and tool calls before the model runs at 149 ms p95 in prod (load-tested to 800+ req/s). Launched on Claude Code and claude.ai with a vendor-neutral core for OpenAI Codex, GitHub Copilot, and Google Antigravity behind LaunchDarkly flags, shadow mode, and Chronosphere alerts.",
      },
      {
        label: "Managed MCP Gateway",
        text: "Drove a multi-tenant MCP gateway to GA connecting Claude Code and Cursor to approved MCP servers. Hardened per-tenant OAuth 2.1, per-user credential brokering, redacted audit logging, and k6 load/failure-injection tests.",
      },
      {
        label: "LLM Compliance-API DLP",
        text: "Built a service scanning AI vendors' compliance APIs for sensitive data, launching on Claude with a pluggable provider interface for OpenAI, M365 Copilot, and Gemini, backed by a Redis per-org rate limiter and delta + full reconciliation sweeps.",
      },
      {
        label: "Company-Wide AI Assistant",
        text: "Built Nightfall's internal Slack AI assistant over indexed code, deployments, feature flags, docs, tickets, and logs (940+ questions from 43 colleagues across 100+ channels in 90 days, 97% answered), and extended it into a bug-triage agent that opens fix PRs until CI and review pass.",
      },
      {
        label: "Scan Platform Migration & Security",
        text: "Led migration of the Historical Scan Platform's 6 Go services from CockroachDB to Aurora PostgreSQL with staged cutovers; hardened webhook secret rotation and SOC 2 compliance across 28 repos.",
      },
      {
        label: "AI-Driven SDLC",
        text: "Ran an AI-assisted workflow across coding, review, deployment, and on-call, merging 1,000+ PRs across 25+ repos in 9 months while driving manual and load testing for each launch.",
      },
    ],
  },
  {
    org: "Observe.AI",
    role: "SDE I → SDE III",
    period: "Dec 2020 – Jan 2026",
    points: [
      {
        label: "High-Volume Storage & Data Pipeline Re-Architecture",
        text: "Re-architected storage for 2B+ interactions across 6+ clusters onto S3 + Snowflake + Kafka — cutting MongoDB footprint by 95% and costs by 30% with zero-downtime migration and unified Kafka/Snowflake streaming.",
      },
      {
        label: "Cost, Efficiency & Data Warehouse Optimization",
        text: "Redesigned Snowflake warehouse strategy with compute/storage optimizations and ML-driven autoscaling, saving $800k+ annually as org-wide Snowflake SME, and built a Materialized Aggregations Platform for low-latency analytics.",
      },
      {
        label: "Org-Wide Service Layer Separation",
        text: "Introduced an org-wide architecture separating internal async workflows from external synchronous APIs via the API gateway to protect customer-facing reliability at scale.",
      },
      {
        label: "Reconciliation Framework & Agentic AutoQA",
        text: "Shipped a workflow-agnostic reconciliation engine (atomic stage claims, stage-aware retries, queue replays) turning DLQ recovery into self-healing pipelines, and designed the AI Evaluator multimodal AutoQA platform using planning and execution agents.",
      },
      {
        label: "Elasticsearch, Moment Builder & Analytics (SDE I–II)",
        text: "Redesigned Elasticsearch into a horizontally scalable multi-tenant cluster (10× ingestion scale), drove the rule- and ML-intent-based Advanced Moment Builder from prototype to GA, and built core components of the Snowflake/Looker analytics engine (20× scale).",
      },
    ],
  },
  {
    org: "Boeing India",
    role: "Full Stack Developer",
    period: "Jun 2018 – Dec 2020",
    points: [
      {
        label: "Modernization & CI/CD",
        text: "Migrated legacy monoliths to Angular and scalable backend services used across Boeing programs; built CI/CD pipelines with SonarQube & Coverity.",
      },
    ],
  },
  {
    org: "FeetApart Wellness",
    role: "Software Engineer",
    period: "Jul 2017 – Jun 2018",
    points: [
      {
        label: "Platform & Automation",
        text: "Built REST microservices for web and mobile wellness apps, and automated customer-success workflows to cut manual support.",
      },
    ],
  },
];

export const skills = {
  "AI & LLM":
    "Agentic systems, LangGraph, LangChain, MCP, tool calling, RAG, text-to-SQL, LLM-as-judge evals, guardrails, prompt-injection defense, AWS Bedrock, Claude Agent SDK, Claude Code, Cursor",
  Languages: "Go, Java, Python, TypeScript, JavaScript",
  "Data & Storage":
    "Snowflake, Elasticsearch, MongoDB, PostgreSQL, Redis/Valkey, MySQL, S3",
  Streaming: "Kafka, Snowflake streaming, AWS SQS",
  "Cloud & Infra":
    "AWS (Lambda, Secrets Manager, Aurora), Docker, Kubernetes, Terraform, CI/CD (GitHub Actions, CircleCI), gRPC/Protobuf, Kong, LaunchDarkly, Chronosphere",
};

export const education = [
  {
    school: "NIT Surat",
    degree: "B.Tech, Electrical Engineering · CGPA: 7.94",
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

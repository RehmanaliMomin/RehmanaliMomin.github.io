# rehmanmomin.com

Personal site — typography-first, static, built with [Astro](https://astro.build).

## Develop

```bash
npm install
npm run dev      # http://localhost:4321
npm run build    # static output → dist/
npm run preview  # preview the built site
```

## Where things live

| What | File |
| --- | --- |
| Profile, bio, social links, external writing | `src/data/site.ts` |
| Thoughts (posts on this site) | `src/content/thoughts/*.md` |
| About page (experience, skills) | `src/pages/about.astro` |
| Colors, fonts, typography | `src/styles/global.css` |
| Layout / `<head>` / nav | `src/layouts/BaseLayout.astro` |
| Portrait that follows the cursor | `src/components/GazePortrait.astro` — see [docs/gaze-portrait.md](docs/gaze-portrait.md) |

### Add a thought

Drop a new Markdown file in `src/content/thoughts/`:

```markdown
---
title: "Title here"
date: 2026-06-15
description: "One-line summary for the listing."
---

Body in Markdown.
```

It appears automatically on the home page, `/thoughts`, and the RSS feed. Set
`draft: true` in the frontmatter to hide it.

### Add an external article

Append an entry to the `writing` array in `src/data/site.ts`.

## Deploy (GitHub Pages)

Every push to `main` triggers `.github/workflows/deploy.yml`, which builds with
`withastro/action` and publishes to Pages — live at
[rehmanalimomin.github.io](https://rehmanalimomin.github.io). No other setup;
there's nothing to run by hand.

For a custom domain, add it in **Settings → Pages**, drop a `public/CNAME`, and
update `site:` in `astro.config.mjs` so canonicals, sitemap, RSS, and the OG
image URL follow.

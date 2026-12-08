# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Mintlify-powered documentation and API reference site for **Vaquill AI**: app guides, API docs, and developer resources for legal research and citation intelligence. This repo contains only the docs configuration, MDX content, and static assets; there is no application code, build step, or test suite.

## Related Repos

- **vaquill-ai-site**: Landing page and marketing site. Refer to that repo for product context, feature descriptions, and branding details.

## Key Files

- **docs.json**: Central Mintlify configuration: theme, navigation, API reference (OpenAPI), color scheme, logo/favicon paths, and footer/navbar links.
- **logo/**: Light/dark SVG logos referenced by docs.json.
- **images/**: Static images (hero banners, UI screenshots) used in documentation pages.
- **favicon.svg**: Site favicon.

## Development

Preview docs locally with the Mintlify CLI:

```
npx mintlify dev
```

This serves the site at `http://localhost:3000` with hot reload.

## Architecture Notes

- The API Reference tab is auto-generated from the OpenAPI spec at `https://api.vaquill.ai/external/openapi.json`: endpoint docs are not hand-written MDX.
- The workspace app docs (`guides/`, `workflows/`, `workspace-api/`, `integrations/dms/`, `introduction.mdx`) are kept in the repo but unpublished: they are listed in `.mintignore` and removed from `docs.json` navigation. The Workspace API reference tab is gone too. Old URLs are covered by the wildcard `redirects` in `docs.json`. To bring them back, remove the `.mintignore` lines, restore the tabs, and drop the matching redirects.
- The chatbot, widget and Chrome extension pages (`integrations/chatbots/`, `integrations/widgets/`, `integrations/browser/`) were unpublished the same way on 2026-11-07: ignored in `.mintignore`, removed from the Integrations nav, redirected to `/integrations`. Never delete unpublished pages; "remove" means unpublish.
- `api-guide/coverage/bills.mdx` was merged into `api-guide/bills.mdx` on 2026-12-08 (unpublished, redirected). One page per topic: coverage pages own counts, endpoint guides own parameters and charges.
- Also merged on 2026-12-08 (unpublished, redirected): `api-guide/errors.mdx` into `errors/codes.mdx`, `api-guide/grounding-llms.mdx` into `api-guide/recipes/rag-grounding.mdx`, `api-guide/use-cases.mdx` into `api-guide/overview.mdx`. `errors/codes.mdx` must stay at that path with every `<a id="<code>"></a>` anchor: the API error `type` URIs redirect there and a vaquill-qdrant-python test checks it.
- Guide nav order is data first: Get started (overview, quickstart), Data coverage, Case law, Legislation, Core concepts, Guides, then Build with the API (authentication, pagination, best practices, errors, SDKs), Bulk data and licensing, Reference, Releases.
- House style for every page (two audiences, code collapsed in Accordions except Quickstart, SDKs and Recipes, banned words, lean figures) lives in `.claude/agents/docs-editor.md`. Use that agent, or brief subagents with that file, for any docs rewrite. Run `python3 scripts/lint_docs.py` before shipping.
- Auth method is Bearer token via the `Authorization` header (configured in `docs.json > api > mdx > auth`).
- Light and dark mode: light is the default and readers switch with the navbar toggle (`appearance.strict: false`, enabled 2026-12-08). Dark mode uses `colors.light` for accents, `background.color.dark`, the github-dark code theme and `html.dark` overrides in `custom.css`; any new hard-coded colour in `custom.css` needs a dark override.
- Navbar: "Open US Law Dataset" link and a "Get API key" button to https://app.vaquill.ai/developer. No Support link.

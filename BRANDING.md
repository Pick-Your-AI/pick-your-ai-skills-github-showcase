# Pick Your AI Skills: branding and handoffs

[Start here](ONBOARDING.md) · [Asset rights](BRAND_ASSETS.md) · [Specialist instructions](SKILL.md) · [Pick Your AI Brand Kit](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit)

## Pick Your AI identity first

This repository (`Pick-Your-AI/pick-your-ai-skills-github-showcase`) is Pick Your AI's fork of upstream [`CompleteTech-Skills/github-showcase-skill`](https://github.com/CompleteTech-Skills/github-showcase-skill) (MIT). When generating assets for **Pick Your AI** repositories, the authoritative brand specification is [`Pick-Your-AI/pick-your-ai-brand-kit`](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit) (Decisions `0001`–`0005`):

- **Name:** Always write **Pick Your AI** in prose, titles, README headings, alt text, and metadata (`Pick-Your-AI` only for the GitHub org/URL, `pickyour.ai` only for the domain). Never write `"PickYour.AI"`, `"PickYourAI"`, `"PYA"`, or `"the PCPartPicker of AI"`.
- **No CompleteTech branding on Pick Your AI repos:** `Pick-Your-AI` has `footer: false` in `references/brand.yaml` and `tier: T3`. Never emit a CompleteTech LLC footer, CompleteTech logo, or CompleteTech claim on any Pick Your AI repository.
- **Single-amber palette:** Deep teal `#042F2E` canvas, teal scale (`#F0FDFA`, `#CCFBF1`, `#5EEAD4`, `#14B8A6`, `#0F766E`, `#115E59`), and **one** small amber accent (`#B45309` on the light icon card, `#FBBF24` on the Pick Your AI mark). Keep `docs/images/card.svg` and `AGENTS.md` passing `pick-your-ai-brand-kit/scripts/brand_check.py`.
- **Logos:** Copy Pick Your AI mark and lockups byte-for-byte from `pick-your-ai-brand-kit/logo/` matching `logo/checksums.txt`. Never redraw, trace, recolour, or regenerate the mark with an image model.

## Resolve identity before rendering (multi-org engine)

The underlying skill engine renders the identity of the organization that owns the target repository from `references/brand.yaml` — never a guess. Excluded, hold, and T3 owners are refused by default; `Pick-Your-AI` requires `--allow-t3` plus a valid private `--t3-signoff-file`. Multi-org brand rows and synthetic fixtures (including the fictional `Northwind Trading Co.` demo client and upstream `CompleteTech` test fixtures) are retained in `references/brand.yaml`, `assets/brand/`, and `assets/orgs/` so the upstream multi-org test suite and package contract stay green; they never authorize applying another organization's branding to Pick Your AI repositories.

## Palette and type

The generator palette, fonts and asset paths live in [`references/brand.yaml`](references/brand.yaml) (with lock file `references/brand.lock.json`). Generators read nothing else, and the quality gate rejects colour literals in `scripts/`. Every surface uses one dark design on both GitHub themes (decision 21), with all text outlined to paths at build time. For web/app UIs in Pick Your AI repositories, self-host Space Grotesk, DM Sans, and IBM Plex Mono from `pick-your-ai-brand-kit/fonts/`.

## Footer and attribution boundaries

`Pick-Your-AI` sets `footer: false`, so `showcase.py readme` and `showcase.py footer --check` emit zero CompleteTech footers or credit lines on Pick Your AI repositories. Upstream T1/T2 multi-org footer support remains in the engine solely for upstream compatibility and test coverage.

## Handoff to the next skill

Carry verified facts and their sources, artifact paths/versions, approved identity, `logs[]` codes, change records, `brand_check.py` status, approval owner/status, blockers, and next specialist. Missing approval stays unknown or draft. Rendering, a passing lint, or a clean `doctor` row never authorizes a GitHub write, push, publication, visibility change, or launch. Judge art as a set on dark and light contact sheets before approval.

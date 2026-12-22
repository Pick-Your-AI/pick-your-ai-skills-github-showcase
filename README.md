<!-- showcase:banner:start -->
<p align="center">
  <img src="docs/images/banner.png" alt="pick-your-ai-skills-github-showcase by Pick Your AI" width="100%">
</p>
<!-- showcase:banner:end -->

<!-- showcase:nav:start -->
**Pick Your AI** · [Start here](ONBOARDING.md) · [Agent instructions](SKILL.md) · [Brand kit](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit) · [Contributing](CONTRIBUTING.md) · Upstream: [CompleteTech LLC Skills](https://github.com/CompleteTech-Skills/github-showcase-skill)
<!-- showcase:nav:end -->

<div align="center">

# Pick Your AI — GitHub Showcase Skill

<!-- showcase:badges:start -->
![Language Python](https://img.shields.io/badge/language-Python-115E59)
![Agent skill](https://img.shields.io/badge/agent%20skill-Claude%20%7C%20Codex-0F766E)
![License MIT](https://img.shields.io/badge/license-MIT-115E59)
[![Tests](https://github.com/Pick-Your-AI/pick-your-ai-skills-github-showcase/actions/workflows/test-portability.yml/badge.svg)](https://github.com/Pick-Your-AI/pick-your-ai-skills-github-showcase/actions/workflows/test-portability.yml)
<!-- showcase:badges:end -->

<!-- showcase:tagline:start -->
**Generate Pick Your AI GitHub banners, cards, icons and READMEs, with repository checks and metadata plans.**
<!-- showcase:tagline:end -->

</div>

---

> [!NOTE]
> **Pick Your AI fork of [`CompleteTech-Skills/github-showcase-skill`](https://github.com/CompleteTech-Skills/github-showcase-skill)** (MIT). Pick Your AI is a volunteer project that is being set up as a non-profit. Authoritative Pick Your AI colours, typography, logos, voice, and `brand-check` rules live in [`Pick-Your-AI/pick-your-ai-brand-kit`](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit).

A Claude and Codex skill maintained for **Pick Your AI** that generates deterministic README hero banners, repository cards, icons, and social previews, and checks descriptions, topics, labels, links, images, and READMEs before anything is written to GitHub.

## About

Maintained in the `Pick-Your-AI` organization as a fork of upstream `CompleteTech-Skills/github-showcase-skill` (MIT). This skill packages the deterministic showcase renderer and repository audit CLI (`scripts/showcase.py`) alongside the `pickyourai` single-amber brand family aligned with [`Pick-Your-AI/pick-your-ai-brand-kit`](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit) (`footer: false`, T3 co-owner sign-off enforced via `--allow-t3 --t3-signoff-file`). Upstream multi-org engine support, contract validators, and synthetic Northwind Trading Co. fixtures are preserved for full test parity.

## OpenClaw / ClawHub Metadata

- Skill key: `github-showcase-skill`
- Pick Your AI repository: https://github.com/Pick-Your-AI/pick-your-ai-skills-github-showcase
- Upstream package homepage: https://github.com/CompleteTech-Skills/github-showcase-skill
- Runtime binaries: `python3`
- Python packages: `fonttools==4.67.0`, `uharfbuzz==0.57.0`, `pillow==13.0.0`, `pyyaml==6.0.3`
- Intended registry/discovery tags: `latest`, `pick-your-ai`, `claude-skill`, `codex-skill`, `agent-skills`, `github`, `svg`, `python`
- License: repository code, templates, and documentation use MIT; the repository is prepared for ClawHub publishing, not yet published (see `CLAW_HUB_PUBLISHING.md`).
- Brand assets: Pick Your AI and upstream CompleteTech LLC names, logos, and brand assets are reserved separately; see `BRAND_ASSETS.md`.

## Workflow Diagram

Source: [assets/diagrams/workflow.mmd](assets/diagrams/workflow.mmd).

```mermaid
flowchart LR
  A[Repository metadata and checkout] --> B[Detect type, variant and family]
  B --> C{Description, topics and labels pass?}
  C -->|No| D[Change records for the writer queue]
  C -->|Yes| E[Hero banner and repo card]
  D --> E
  E --> F[README header, body and footer]
  F --> G{Lint and doctor pass?}
  G -->|No| H[needs-input or art-fail logged, nothing written]
  G -->|Yes| I[Coverage row and contact sheet for review]
  classDef source fill:#eef6ff,stroke:#3778c2,color:#102a43;
  classDef gate fill:#fff7e6,stroke:#c97a12,color:#3d2600;
  classDef output fill:#eefaf0,stroke:#2f8f46,color:#12351d;
  classDef final fill:#e8fff4,stroke:#15803d,color:#052e16;
  class A,B source;
  class C,G gate;
  class D,E,F,H output;
  class I final;
```

## What It Does

- Generates Pick Your AI README hero banners (`2560×720` PNG) in the `pickyourai` single-amber dark layout: deep teal `#042F2E` grid canvas, light `#F0FDFA` icon card holding the repository's Option A icon (or organization mark fallback), mint eyebrow, monospace slug, one-line subtitle, teal fact chips, and bottom teal accent bar (`footer: false`).
- Generates `1280×640` social previews, `1600×400` organization banners, `400×160` repository cards (`docs/images/card.svg`), organization tiles, and profile intros as GitHub-safe outlined SVGs with one dark design on both GitHub themes — verified against `pick-your-ai-brand-kit/scripts/brand_check.py`.
- Generates Option A repository icon prompts, normalizes and QAs icon candidates (`--strict --min-contrast 4.5 --ocr`), and renders dark and light GitHub review contact sheets (including G4 cross-surface proofs).
- Checks descriptions, topics, labels, relative links and anchors, language bars, Actions health and merge side effects, README images, and About sidebars against closed deterministic rules, proposing the smallest passing change as diffs, `gh` command lines, change records, and `scripts/writer.py` jobs, and reporting one definition-of-done row per repository.
- Renders org profile READMEs from the public slice (leak-checked via `lint public-leak`), and plans org About fields, pins and star lists, labels, and `.github` health files, with an O-check row per org.
- Captures, normalizes, lints, and copies GitHub Projects boards from templates in two stages (structure only, nothing deleted), writes board READMEs, and plans cross-org boards.
- Snapshots GitHub Enterprise accounts read-only (E1–E14 checks) and maps one account as a tree (personal repos, enterprises, organizations, and public repositories as Mermaid source, dark SVG, HD PNG, and Markdown summary; private and internal repos are counted, never named, and T3/HOLD/excluded gates apply).
- Keeps repositories current with additive README scaffolds that never drop a line (`readme-shrink` guard) and a composite GitHub Action (`action.yml`) that refreshes banners, cards, and README headers when descriptions, topics, type, or icons change.

## Contents

- `SKILL.md` — agent instructions: when to use the skill, the workflow, every command, and decision overrides.
- `scripts/showcase.py` — single CLI entry point for every generator, check, and plan (`org`, `project`, `enterprise`, `content`, `account-chart`).
- `scripts/ctshowcase/` — implementation package: typesetting, SVG/PNG scene backends, generators, linters, provenance, and checks.
- `action.yml` — composite GitHub Action for automated banner/card/README header refreshes.
- `references/` — condensed standard, decisions, `brand.yaml` / `brand.lock.json` (with aligned `pickyourai` single-amber tokens), and machine-readable rules in `references/standard/`.
- `assets/icon.png`, `assets/PROMPTS.md`, `docs/images/` — Pick Your AI repository icon, provenance record, hero banner, and card for this repository.
- `assets/brand/`, `assets/orgs/`, `assets/fonts/` — upstream multi-org masters/marks kept for engine test parity and bundled SIL OFL fonts (`FONTS.json`).
- `examples/` — synthetic Northwind Trading Co. metadata, fixture checkouts, synthetic estate registry, account snapshot, and `render_examples.sh`.
- `requirements.txt` — pinned Python dependencies (`fonttools`, `uharfbuzz`, `pillow`, `pyyaml`).

## Quick Start

```bash
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/showcase.py fonts --check
python scripts/showcase.py config
# Offline synthetic fixture demo:
python3 scripts/showcase.py --meta examples/meta/northwind-support-triage-agent.json --repo-dir examples/repos/northwind-support-triage-agent banner --out output/banner.png
python3 scripts/showcase.py --meta examples/meta/northwind-support-triage-agent.json --repo-dir examples/repos/northwind-support-triage-agent card --out output/card.svg
# On a real Pick Your AI repository (requires private T3 sign-off file):
cd ../your-pick-your-ai-repo && python3 ../pick-your-ai-skills-github-showcase/scripts/showcase.py --allow-t3 --t3-signoff-file ~/.config/github-showcase/t3-signoffs.yaml --meta meta.json doctor --header
```

On a real repository, run `scripts/showcase.py` from inside that repository's checkout (or pass `--repo-dir`): with `--meta`, a checkout whose `origin` belongs to another repository is refused, and default outputs (`docs/images/...`) land in the target checkout, never inside the skill. Every GitHub change is printed as a proposal for a reviewed writer to approve and apply.

## Commands

Every command runs through `python3 scripts/showcase.py`. All commands are read-only toward GitHub: proposed changes leave as diffs, `gh` command lines, change records, and `scripts/writer.py` jobs.

| Command | What it does |
|---|---|
| `banner`, `card`, `content social` | Hero banner PNG, repo card SVG, and `1280×640` social preview for one repository |
| `org-banner`, `org-tile`, `intro` | Org profile banner, org tile, and profile intro |
| `readme`, `footer` | README scaffold or upgrade (never drops a line) and footer applicability check (`exempt` for `Pick-Your-AI`) |
| `describe`, `topics`, `labels` | Description keep-or-edit, topic merge, and Rule 0-safe label plan |
| `lint`, `doctor`, `contact-sheet` | SVG, README, banner, public-leak, and prose lint; definition-of-done row; dark/light GitHub review sheets |
| `new`, `adopt` | Plan a new repository or bring an existing repository into compliance as writer jobs |
| `meta`, `fingerprint`, `fonts`, `config` | Metadata capture, render fingerprint, font check, and brand config validation |
| `org profile`, `about`, `pins`, `labels`, `health`, `doctor` | Org profile README, About payload, pins, labels, `.github` health files, and O-check row |
| `project capture-query`, `normalize`, `copy-plan`, `readme`, `lint`, `estate-plan` | GitHub Projects board capture, normalization, and lint |
| `enterprise snapshot-query`, `discover`, `snapshot`, `doctor`, `seat-check`, `diff`, `plan` | Read-only Enterprise snapshot and compliance checks |
| `content social`, `icon`, `links`, `linguist`, `actions`, `images`, `sidebar` | Repository content checks, icon prompt/normalize/QA, and social preview jobs |
| `account-chart capture-query`, `capture`, `render` | Account repository map as Mermaid, dark SVG, and HD PNG |

`SKILL.md` documents every option; `references/org.md`, `references/projects.md`, `references/enterprise.md`, `references/content.md`, and `references/account-chart.md` cover each command group.

## Example

Synthetic multi-org demonstration outputs bundled for offline testing (Northwind Trading Co., no real repository data):

![Northwind Trading Co. support triage agent hero banner](assets/examples/banner-example.png)

<p align="center">
  <img src="assets/examples/card-example.svg" alt="support-triage-agent: Run the Northwind customer support email triage agent from the command line, offline-first." width="400">
</p>

Example files: [Banner](assets/examples/banner-example.png) · [Card](assets/examples/card-example.svg) · [Org tile](assets/examples/org-tile-example.svg) · [Intro](assets/examples/intro-example.svg) · [README](assets/examples/readme-example.md) · [Footer](assets/examples/footer-example.md) · [Golden-layout render](assets/examples/banner-php2shell-golden.png) · [Social preview](assets/examples/social-preview-example.png) · [Org banner](assets/examples/org-banner-example.jpg) · Contact sheets: [banners](assets/examples/contact-sheet-banners.on-github-dark.png), [cards](assets/examples/contact-sheet-cards.on-github-dark.png), [profile](assets/examples/contact-sheet-profile.on-github-dark.png).

**Hero banner and repo card: Northwind Trading Co. support triage agent**

- Rendered from the synthetic metadata in `examples/meta/northwind-support-triage-agent.json`; no real repository data.
- The eyebrow, slug, subtitle, and chips are typeset from the description, topics, and manifests, never drawn by an image model.
- The same dark design serves both GitHub light and dark themes.
- The card lints clean against the GitHub-safe SVG rules and stays under its 40 KB budget.

**Account chart: a synthetic Northwind account**

<p align="center">
  <img src="assets/examples/account-chart-example.svg" alt="GitHub account map of Northwind Developer (@northwind-dev): personal repositories, one enterprise and four organizations, each with its public repositories" width="100%">
</p>

<p align="center">
  <img src="assets/examples/account-chart-example-summary.svg" alt="Northwind Developer: the languages of the code in this map, excluding forks, as a bar and key with percentages" width="100%">
</p>

- Rendered from the synthetic snapshot in `examples/account-chart/northwind.snapshot.json`: [Mermaid source](assets/examples/account-chart-example.mmd), [SVG](assets/examples/account-chart-example.svg), [HD PNG](assets/examples/account-chart-example.png), the [Markdown block](assets/examples/account-chart-example.md) that links every repository, and the closing [summary SVG](assets/examples/account-chart-example-summary.svg) in the profile intro's design.
- `account-chart capture` reads the signed-in account with read-only GraphQL queries; private and internal repositories are counted, never named.
- The chart shows public work by default: organizations without public repositories, the "private work" note, `.github` repositories, and external forks are omitted unless requested (`--show all-orgs`, `--show private-work`, `--show .github`, `--show external-forks`), and HOLD organizations stay off unless `--allow-hold`. Pills show stars for non-fork repositories with more than 10 stars, and the legend gives each language's share of the code.

```bash
python3 scripts/showcase.py --meta examples/meta/northwind-support-triage-agent.json --repo-dir examples/repos/northwind-support-triage-agent banner --out assets/examples/banner-example.png
python3 scripts/showcase.py --meta examples/meta/northwind-support-triage-agent.json --repo-dir examples/repos/northwind-support-triage-agent card --out assets/examples/card-example.svg --png assets/examples/card-example.png
python3 scripts/showcase.py account-chart capture --out account.snapshot.json
python3 scripts/showcase.py account-chart render --snapshot account.snapshot.json --out-dir output/chart
```

## Inputs

| Input | Source | Used for |
|---|---|---|
| Repository metadata | `--meta FILE`, or `meta --from-gh OWNER/REPO` (read-only GETs) | description, topics, license, language, visibility, labels |
| Repository checkout | `--repo-dir DIR` | README, manifests, `assets/icon.png`, `.github/showcase.yml` |
| Per-repository overrides | `.github/showcase.yml` (content only: type, icon, subtitle, chips, category, variant; `for: OWNER/REPO` scopes them) | banner and card text, README variant |
| Brand data | `references/brand.yaml` | palettes, fonts, logo paths, eyebrows, footer policy |

## Assets

| Asset | Path | Note |
|---|---|---|
| Pick Your AI repository showcase art | `assets/icon.png`, `assets/PROMPTS.md`, `docs/images/banner.png`, `docs/images/card.svg`, `assets/social-preview.png` | Generated for `Pick-Your-AI/pick-your-ai-skills-github-showcase` under the Pick Your AI single-amber palette. |
| Upstream multi-org masters & contract logo pair | `assets/brand/`, `assets/logo.png`, `assets/logo-dark.png`, `assets/orgs/` | Retained unchanged for upstream multi-org test parity and package contract validation (`scripts/validate_package.py`). |
| Fonts | `assets/fonts/` | Poppins, JetBrains Mono, Fraunces, Bricolage Grotesque, and Press Start 2P under SIL OFL, verified by `FONTS.json`. |

## Brand Notes

Follow [`Pick-Your-AI/pick-your-ai-brand-kit`](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit) for every Pick Your AI repository: plain, factual, evidence-first copy; write **Pick Your AI** (never `"PickYour.AI"`, `"PickYourAI"`, or `"PYA"`); keep `footer: false` so zero third-party footers appear on Pick Your AI repositories; never invent numbers, stars, or claims; never let an image model draw text or marks; and never crop, recolour, or redraw official logo files.

## Runtime Permissions

This skill needs local filesystem access only for the documented showcase workflow. It reads the target repository checkout, a metadata JSON file, `references/`, and `assets/`, then writes only to selected `--out`, `--png`, `--records`, `--jobs`, `--report`, or `--out-dir` paths, or, with `--write`, README marker blocks and `docs/images/`. It runs `scripts/showcase.py` and does not require credential access, persistence, privilege escalation, or destructive file operations. T3 owners (`Pick-Your-AI`) require explicit `--allow-t3 --t3-signoff-file <PATH>` pointing to a private sign-off record outside every git repository.

## Network Boundary

Generation and checks are local. The only network calls are read-only `gh api` GETs (`meta --from-gh`, `labels --plan`, `adopt`, opt-in `org labels ORG --repos-from-gh`), read-only GraphQL queries (`enterprise`, `account-chart capture`), opt-in `content links --online` / `content images --online`, `fonts --fetch`, and `footer --check --online`, each only when requested. No command performs a GitHub write; the composite Action pushes only into the repository it runs in.

## Source

Forked from [`CompleteTech-Skills/github-showcase-skill`](https://github.com/CompleteTech-Skills/github-showcase-skill) (`ct-std-v1` and `references/decisions.md`), aligned with [`Pick-Your-AI/pick-your-ai-brand-kit`](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit) (`v1.0.1`, Decisions `0001`–`0005`).

## License

Code, templates, and documentation are licensed under the [MIT License](LICENSE). Pick Your AI's name, mark, and lockups are reserved under [`Pick-Your-AI/pick-your-ai-brand-kit/logo/README.md`](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit/blob/main/logo/README.md#use-of-the-name-and-logo); upstream CompleteTech LLC names, logos, seals, and brand assets retained for multi-org test parity remain reserved by CompleteTech LLC. See [`BRAND_ASSETS.md`](BRAND_ASSETS.md).

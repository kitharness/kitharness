# Site components

Shared pieces for the custom pages under `src/pages/`. Each `.astro` file starts with a usage
comment; this page is the overview. No framework: Astro components, small vanilla scripts, and
every component works without JavaScript and with `prefers-reduced-motion`.

## Adding a page (both languages)

1. Write the English page at `src/pages/<name>/index.astro` and the Chinese one at
   `src/pages/zh-cn/<name>/index.astro`. Same structure; English is the reference.
2. Both use `Site.astro`. For a long page, put the body in one component that takes `lang`
   (see `src/components/home/Home.astro`: `const L = (en, cn) => (zh ? cn : en)`) and keep the
   two route files three lines long.
3. Link with `href(lang, '/path/')` so Chinese pages stay under `/zh-cn/`. The language switch
   and hreflang links assume the mirrored path exists.
4. Run `npm run build && node scripts/check-links.mjs`.

```astro
---
import Site from '../../layouts/Site.astro';
import PageHero from '../../components/site/PageHero.astro';
import Section from '../../components/site/Section.astro';
---
<Site lang="en" title="Why KHP" description="One sentence for search results and link previews.">
  <PageHero eyebrow="Why" title="…" lead="…" actions={[{ label: 'Read the spec', href: '/spec/' }]} />
  <Section id="cause" eyebrow="01 · Cause" title="…" lead="…">…</Section>
</Site>
```

Starlight pages (spec, connect, implement, conformance) do not use `Site.astro`; they
get the same top bar through `src/components/overrides/Header.astro` and the same colours through
`tokens.css`. `Tag`, `Callout` and `CodeTabs` also work inside those `.mdx` pages (pass `lang`);
the others rely on `site.css` utilities (`.container`, `.mono`, …) and are meant for custom pages.

## Layout: `src/layouts/Site.astro`

| Prop | |
| --- | --- |
| `lang` | `'en'` or `'zh-cn'` (required) |
| `title` | Page title; ` | Kit Harness Protocol` is appended unless `bareTitle` |
| `description` | Meta and Open Graph description (defaults to the site's) |
| `bareTitle` | Use `title` as is |
| `search` | Index the page for Pagefind (default `true`) |
| slot `head` | Extra elements for `<head>`, e.g. `<link slot="head" rel="alternate" type="application/rss+xml" …>` (added by card N for /updates/) |

Renders the head (canonical, Open Graph, Twitter card, hreflang en / zh-CN / x-default), the top
bar (`TopBar.astro`), `<main id="main">`, and the footer (`SiteFooter.astro`). The theme is read
before paint from `localStorage['starlight-theme']` (dark unless `light`), the same key Starlight
pages use, so the two stay in step. Page transitions use the browser's cross-document View
Transitions (`@view-transition` in `site.css`), not Astro's client router, because the router
does not work with Starlight's pages; both kinds of page name the top bar `khp-topbar`.

## Components

### `SessionReplay.astro`
Plays a recorded session: call log left, preview right, play/pause/step/restart, arrow keys.
Autoplays once in view; with reduced motion it opens on the last step; without JavaScript all
steps are listed.

```astro
import session from '../data/sessions/docx-basic.json';
<SessionReplay session={session} lang={lang} />
<SessionReplay session={session} lang={lang} autoplay={false} interval={3000} label="docx · Report.docx" />
```

Props: `session`, `lang`, `label?`, `autoplay?` (true), `interval?` (2600 ms per step).
Per-step preview, first match wins: a slot `step-<n>` (`<div slot="step-2">…</div>`, n from 0),
`steps[n].preview.image`, a document drawn from `_inspect` results (paragraphs and tables, with
changed text marked and a ghost row for a refused out-of-range cell), the command list for
`_commands`, else the JSON result.

**Session JSON** (`src/data/sessions/*.json`, types in `replay.ts`):

```jsonc
{
  "id": "docx-basic",
  "kind": "recording",            // or "illustration" (caption then says it is not a recording)
  "recorded": "2026-11-18",
  "driver": "scripted",           // or "model"
  "driverNote": { "en": "…", "zh-cn": "…" },
  "kit": { "id": "…", "name": "…", "level": "basic", "repo": "kitharness/kitharness", "commit": "<sha>", "source": "<url>" },
  "file": "Report.docx",
  "sourceNote": { "en": "…", "zh-cn": "…" },   // illustrations: where it comes from
  "steps": [
    { "tool": "docx_inspect", "args": { "path": "Report.docx" }, "status": "ok",  // ok | error | diagnostics
      "summary": "3 body paragraphs; 1 body tables.", "note": { "en": "…", "zh-cn": "…" },
      "result": { /* the structured result, trimmed */ },
      "preview": { "image": "/sessions/x/1.png", "alt": { "en": "…", "zh-cn": "…" } } }   // optional
  ]
}
```

To record `docx-basic.json` again (real calls to khp's public example kit, no model):

```sh
python3 -m venv /tmp/khp-docx-venv
/tmp/khp-docx-venv/bin/pip install -r ../examples/docx-python/requirements.txt
/tmp/khp-docx-venv/bin/python -B scripts/record-session.py
```

Sessions recorded from the reference implementation's kits (`slide.json`, `scene.json`, …) add,
all optional: `kit.version`, `kit.build` (`source`: built from the repository at `kit.commit`),
`kit.sdk`; `steps[n].preview.width`/`height` (the box keeps that aspect ratio, so nothing shifts
while it loads) and `preview.video` (`{ mp4, webm? }`, with `preview.image` as its poster: played
muted and looped, only for the current step, only while in view, never under reduced motion);
`mediaNote` (how clips were made, shown in the caption). In a session with pictures, a step without
its own shows the latest earlier one, labelled with its step and dimmed when the file was edited
since, under a card with the step's result. The replay fires `khp:replay-end` (bubbling) when it
plays to the end by itself, starts on `khp:replay-mount` dispatched on a root added later, and stops
on `khp:replay-stop`.

To record them again (real calls, scripted, no model; kits served by `kition mcp` with a
throwaway `KITION_HOME`; kits the SDK release does not carry yet are built from their public
repositories and named with `KITION_KIT_<KIT>_BINARY`; needs `cwebp` and `ffmpeg`): see the header
of `scripts/record-kits.py`.

```sh
KITION_HOME=/tmp/kition-home KITION_KIT_SLIDE_BINARY=../../kition-slide/target/debug/kition-slide \
  /tmp/khp-mcp-venv/bin/python -B scripts/record-kits.py --kition /tmp/kition-home/bin/kition slide
```

### `KitSwitcher.astro`
The home hero: a row of tabs named by kind of file, each a recorded session. Switching fades the
session out and in and restarts its replay; `#kit=<id>` opens a tab; after a replay ends on its
own the next tab opens, until the reader clicks or types anything (never with reduced motion).
Tablist semantics, arrow keys, Home and End. Only the first tab is rendered live; the others are
`<template>`s, so their pictures and clips load when opened. Without JavaScript the first
session's steps are listed and each tab links to its kit's source.

```astro
<KitSwitcher lang={lang} label="Recorded sessions, by kind of file" tabs={[
  { id: 'scene', label: '3D scenes', ext: '.kscene', icon: 'scene', session: scene, href: 'https://github.com/…', line: 'What this kit is.' },
]} />
```

Icons: `scene`, `motion`, `photo`, `slide`, `sheet`, `doc`, `pdf`, `vector`, `code`.

### `ProtocolFlow.astro`
Animated SVG of person, agent harness and kit, with one change travelling through inspect,
commands, run (draft), check (a diagnostic with a fix), run, check, draft_ready, review, merge.
Follows the spec's worked example (section 4) and is tagged as an illustration.

```astro
<ProtocolFlow lang={lang} />
<ProtocolFlow lang={lang} caption="Your own caption." />
```

### `Section.astro`
One screen of a page: eyebrow, title, lead, content. Props: `id`, `eyebrow`, `title`, `lead`,
`tone` (`'default' | 'raised'`), `narrow`, `headingLevel` (2), `class`. Slot `aside` goes right of
the heading on wide screens.

```astro
<Section id="defines" tone="raised" eyebrow="02 · The protocol" title="What KHP defines" lead="…">
  <a slot="aside" class="btn btn-ghost" href="/spec/">Spec</a>
  …
</Section>
```

### `Card.astro` and `CardGrid.astro`
Card props: `title`, `eyebrow` (mono label), `href` (makes the card a link), `cta` (link text at
the bottom), `headingLevel` (3). Slots: default, `visual` (top, edge to edge). CardGrid props:
`cols` (2, 3 or 4 on wide screens).

```astro
<CardGrid cols={3}>
  <Card eyebrow="A46" title="Absolute addresses" href="/spec/agent/" cta="Read it">One sentence.</Card>
</CardGrid>
```

### `Tag.astro`
What kind of evidence something is: `measured`, `derived`, `conjecture`, `demo`, `example`,
`illustration`. The tooltip explains the label.

```astro
<Tag kind="derived" lang={lang} />
```

### `CodeTabs.astro`
Code blocks behind tabs, with a copy button; the choice is remembered per `group` and synced
across the page. Without JavaScript all blocks are shown under their labels.

```astro
<CodeTabs lang={lang} group="mcp-client" tabs={[
  { label: 'Claude Code', code: 'claude mcp add …', syntax: 'sh' },
  { label: 'Codex', code: '[mcp_servers.docx]\n…', syntax: 'toml', note: 'In ~/.codex/config.toml' },
]} />
```

Props: `tabs` (`{ label, code, syntax?, note? }[]`, `syntax` is a Shiki language, default `sh`),
`lang`, `group?`, `title?`.

### `Callout.astro`
An aside: `kind` `note` (accent) or `warn` (amber), optional `title`.

```astro
<Callout kind="warn" title="Not on npm yet">Build khp check from a khp checkout.</Callout>
```

### `PageHero.astro`
The top of an inner page on the faint grid. Props: `title`, `eyebrow`, `lead`, `actions`
(`{ label, href, variant? }[]`, first is primary). Default slot under the actions.

```astro
<PageHero eyebrow="Cases" title="What KHP looks like in use" lead="…"
  actions={[{ label: 'Connect an agent', href: href(lang, '/connect/') }]} />
```

### Also here
- `TopBar.astro`: the top bar (custom and Starlight pages). Links come from `topNav` and
  `docsNav` in `i18n.ts`; change them there.
- `SiteFooter.astro`: footer of custom pages; keeps the spec source and reference implementation
  links and the maintainer disclosure.
- `Logo.astro`: the mark (`<Logo size={28} />`).

## i18n: `i18n.ts`

- `t(lang, key)`: UI strings shared by components (`'nav.why'`, `'copy'`, `'tag.measured'`, …).
  Add a key to `en` (the type) and to `zh`; a missing Chinese string falls back to English.
- `pick(lang, { en, 'zh-cn' })`: one-off strings.
- `href(lang, '/path/')`: locale-prefixed site path.
- `specVersion`, `specVersionParts`, `specCommit`, `specDate`: from `src/data/spec-source.json`.
  Never hard-code the version.
- `langOf(Astro)`, `otherLocalePath`, `basePath` live in `src/components/locale.ts`.

Page copy belongs in the page, not in `i18n.ts`.

## Tokens: `src/styles/tokens.css`

Dark is the default; `:root[data-theme='light']` overrides colours.

| Group | Names |
| --- | --- |
| Colour | `--color-bg`, `--color-bg-raised`, `--color-surface`, `--color-surface-2`, `--color-border`, `--color-border-strong`, `--color-text`, `--color-text-muted`, `--color-text-faint`, `--color-accent`, `--color-accent-strong`, `--color-accent-soft`, `--color-accent-line`, `--color-accent-ink` (text on accent), `--color-warn`, `--color-warn-soft`, `--color-warn-line` (amber: diagnostics and warnings only), `--color-grid`, `--color-paper`, `--color-paper-ink`, `--color-overlay`, `--shadow-lg` |
| Type | `--font-sans` (Inter), `--font-mono` (JetBrains Mono); `--fs-2xs` `--fs-xs` `--fs-sm` `--fs-base` `--fs-md` `--fs-lg` `--fs-xl` `--fs-2xl` `--fs-3xl` `--fs-display`; `--lh-tight` `--lh-snug` `--lh-body`; `--tracking-tight` `--tracking-label` |
| Space | `--space-1` (4px) to `--space-10` (128px) |
| Layout | `--width-page` (75rem), `--width-prose` (42rem), `--gutter`, `--topbar-height` |
| Radius | `--radius-sm` `--radius-md` `--radius-lg` `--radius-pill` |
| Motion | `--dur-fast` `--dur` `--dur-slow`, `--ease`, `--ease-in-out` |

The second half of `tokens.css` maps Starlight's `--sl-*` variables onto these. Utility classes
for custom pages are in `src/styles/site.css`: `.container`, `.prose`, `.lead`, `.eyebrow`,
`.mono`, `.btn` with `.btn-primary` / `.btn-ghost`, `.grid-bg`, `.sr-only`.

Visual rules: one accent (mint/teal), amber only for diagnostics, 1px borders, mono for tool
names, ids, versions and small labels. Documents and benchmark figures are drawn on white in both
themes.

## Docs pieces for agents (card D): `src/components/docs/`

- **`CopyForAI.astro`**: a "Copy for AI" menu: copy the page as Markdown, copy a prompt naming the
  page's Markdown URL and `/llms-full.txt`, open the Markdown, open `/llms.txt`. Works as a
  `<details>` without JavaScript (the two links); the copy items need JavaScript. Every Starlight
  page has it beside its title (`overrides/PageTitle.astro`). A custom page can adopt it once it has
  a Markdown version: `<CopyForAI lang={lang} md="/why.md" />` (props: `lang`, `md`, `url?`,
  `title?`). Today only docs pages have Markdown versions (`src/pages/[...slug].md.ts`, from
  `markdown.ts`); a custom page would need its own `.md` endpoint first.
- **`RequirementSearch.astro`**: added to `TopBar.astro` next to Starlight's `<Search />`. Typing a
  requirement id (`A44`) in the search dialog offers the requirement first; Enter opens it. Reads
  `/requirements.json`. Only in the built site (Pagefind does not run in `astro dev`).
- **`rehype-requirements.mjs`** (in `astro.config.mjs`): anchors (`/spec/agent/#a44`) and copy-link
  buttons on requirement ids in the spec pages, and links from id mentions on every docs page.
- `ClientChooser`, `StepRail`, `SourceExcerpt`, `TierBadges`: used by connect, implement and
  conformance; each file starts with a usage comment. Styles for docs pages are in
  `src/styles/docs.css`.
- For agents: `/llms.txt`, `/llms-full.txt`, `/<page>.md` (e.g. `/connect.md`, `/spec/agent.md`,
  `/spec.md`), `/requirements.json`.

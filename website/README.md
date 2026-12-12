# kitharness.org

KHP's public website uses Astro and Starlight. It serves English pages at the root
and Simplified Chinese pages under `/zh-cn/`. Both locales show the normative
specification in English.

## Run locally

Use a Git checkout and Node.js 22.18 or later. From the repository root, run

```sh
npm ci --prefix website
npm run dev --prefix website
```

Run the same checks as CI with

```sh
npm run check --prefix website
```

This builds the static site in `website/dist/`, checks internal links and anchors,
then tests the generated pages and machine-readable files. Run the checks again
after changing protocol sources. Restart the dev server to pick up changes to
files outside the Astro content collection.

## Edit the source

| To change | Edit |
| --- | --- |
| Requirements, tiers, protocol month | [The four specification files](../spec/index.md) |
| Protocol changes | [CHANGES.md](../CHANGES.md), with the newest month first |
| DOCX example code and manifest | [The Python example](../examples/docx-python/) |
| Implementation and conformance guides | [Guide templates](src/guides/) and their `zh-cn/` translations |
| Connection guide and error pages | [Content](src/content/docs/) |
| Updates and their RSS feeds | Paired `<slug>.en.md` and `<slug>.zh-cn.md` files in [updates](src/data/updates/) |
| Homepage, cases, governance and other narrative pages | [Pages](src/pages/) and [components](src/components/) |

Astro loads [prepare-docs.mjs](scripts/prepare-docs.mjs) before it collects pages.
It reads the current working tree and uses Git history to cite the latest commit for
each source. A full clone preserves these citations. Uncommitted edits are visible
in previews with the last committed revision as their base.

The build produces the four Markdown pages, both translations of the generated
guides and the source metadata. Git ignores those outputs. Update the source
files above. The build checks that the protocol month agrees across the spec,
the example manifest and the newest entry in the change log.

A guide's self-closing `SourceExcerpt` selects a file under
`examples/docx-python/` and a range of lines. Review line ranges in both languages
when editing the example. The guide placeholders `{{khp}}`, `{{exampleVersion}}`
and `{{exampleCommit}}` expand at build time. An update can quote a section of the
change log by setting `changes` to its six-digit string.

## Recordings and attribution

The pages use scripted examples. See the [component guide](src/components/site/README.md)
for recording instructions. Store results from actual runs with their source and
date. Keep the registry in [implementations.json](src/data/implementations.json)
limited to public implementations. The paper and benchmark routes show a short
notice in both languages.

The site shares the repository's [Apache-2.0 license](../LICENSE). Dependencies
retain their own licenses. The build writes `THIRD_PARTY_LICENSES.txt` for the
browser assets, including Pagefind and the self-hosted fonts.

## Deployment

[The website workflow](../.github/workflows/website.yml) runs on pull requests
and pushes that affect these sources. It can deploy a successful build of
`main` to the existing Cloudflare Workers Static Assets site. The deploy step
requires the repository variable `KHP_DEPLOY_WEBSITE` set to `true` and the
Actions secrets `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN`. Pull requests
only run the checks. Leave the variable unset for build-only CI.

For a local deployment rehearsal, run the checks above, then run
`npx wrangler@4.171.1 deploy --dry-run` from this directory. The
[Wrangler configuration](wrangler.jsonc) serves only `dist/` on the existing
domains. The redirect from www to the apex domain is managed in Cloudflare.

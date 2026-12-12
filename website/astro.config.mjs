// @ts-check
import './scripts/prepare-docs.mjs';
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import { thirdPartyLicenses } from './scripts/third-party-licenses.mjs';
import rehypeRequirements from './src/components/docs/rehype-requirements.mjs';

const site = 'https://kitharness.org';

// The blueprint pages described the Kition products; they moved to kition.ai/blueprint.
// Old URLs go to the same page on kition.ai (Chinese copies to kition.ai/zh-CN/blueprint), or to the
// nearest protocol page when the content is now part of the protocol.
const blueprint = {
	'/blueprint': 'https://kition.ai/blueprint',
	'/blueprint/why-now': 'https://kition.ai/blueprint/why-now',
	'/blueprint/architecture': 'https://kition.ai/blueprint/architecture',
	'/blueprint/kits': '/spec/',
	'/blueprint/data-model': 'https://kition.ai/blueprint/data-model',
	'/blueprint/ai': '/spec/agent/',
	'/blueprint/collaboration': 'https://kition.ai/blueprint/collaboration',
	'/blueprint/integrate': 'https://kition.ai/blueprint/integrate',
	'/blueprint/open': 'https://kition.ai/blueprint/open',
};
const toChinese = (to) =>
	to.startsWith('/') ? `/zh-cn${to}` : to.replace('https://kition.ai/blueprint', 'https://kition.ai/zh-CN/blueprint');
const redirects = Object.fromEntries(
	Object.entries(blueprint).flatMap(([from, to]) => [
		[from, to],
		[`/zh-cn${from}`, toChinese(to)],
	]),
);

// https://astro.build/config
export default defineConfig({
	site,
	redirects,
	// Requirement ids (A44, K2): anchors and copy-link buttons on the spec pages, links from mentions
	// on every docs page. Render time only; the spec text itself is never edited.
	markdown: { rehypePlugins: [[rehypeRequirements, { specDir: './src/content/docs/spec' }]] },
	integrations: [
		// THIRD_PARTY_LICENSES.txt at the site root; Starlight copies Pagefind's search UI in after bundling.
		// The fonts are @import-ed into tokens.css, so the bundle does not name their packages: list them.
		thirdPartyLicenses({ extra: ['pagefind', '@pagefind/default-ui', '@fontsource-variable/inter', '@fontsource-variable/jetbrains-mono'], licenseFrom: { '@pagefind/default-ui': 'pagefind' } }),
		starlight({
			title: 'Kit Harness Protocol',
			description:
				'The Kit Harness Protocol (KHP): how an AI agent uses a kit, a program that makes one kind of file workable by AI. A kit is an MCP server that follows KHP’s tool conventions.',
			// English first (at the root), Simplified Chinese second (under /zh-cn/).
			defaultLocale: 'root',
			locales: {
				root: { label: 'English', lang: 'en' },
				'zh-cn': { label: '简体中文', lang: 'zh-CN' },
			},
			social: [{ icon: 'github', label: 'GitHub (kitharness)', href: 'https://github.com/kitharness' }],
			favicon: '/favicon.svg',
			// The site's top bar replaces Starlight's header; the theme defaults to dark and is shared with
			// the custom pages (src/layouts/Site.astro); the mobile menu carries the site's links.
			components: {
				Header: './src/components/overrides/Header.astro',
				Footer: './src/components/overrides/Footer.astro',
				ThemeProvider: './src/components/overrides/ThemeProvider.astro',
				MobileMenuFooter: './src/components/overrides/MobileMenuFooter.astro',
				// The title plus spec source and Copy for AI (src/components/docs/).
				PageTitle: './src/components/overrides/PageTitle.astro',
			},
			head: [
				{ tag: 'meta', attrs: { property: 'og:image', content: `${site}/og.png` } },
				{ tag: 'meta', attrs: { property: 'og:image:width', content: '1200' } },
				{ tag: 'meta', attrs: { property: 'og:image:height', content: '630' } },
				{ tag: 'meta', attrs: { property: 'og:image:alt', content: 'Kit Harness Protocol' } },
				{ tag: 'meta', attrs: { name: 'twitter:image', content: `${site}/og.png` } },
			],
			// tokens.css maps Starlight's variables to the site's design tokens; custom.css adjusts details.
			customCss: ['./src/styles/tokens.css', './src/styles/custom.css'],
			sidebar: [
				{
					label: 'Protocol',
					translations: { 'zh-CN': '协议' },
					items: [
						// The home page is a custom page (src/pages/index.astro), outside Starlight.
						{ label: 'Home', translations: { 'zh-CN': '首页' }, link: '/' },
						{ label: 'Connect an agent', translations: { 'zh-CN': '让 agent 接入' }, slug: 'connect' },
						{ label: 'Implement a kit', translations: { 'zh-CN': '实现一个 kit' }, slug: 'implement' },
						{ label: 'Tiers and khp check', translations: { 'zh-CN': '等级和 khp check' }, slug: 'conformance' },
					],
				},
				{
					label: 'Specification',
					translations: { 'zh-CN': '规范' },
					items: [
						{ label: 'KHP in one page', translations: { 'zh-CN': '一页看懂 KHP' }, slug: 'spec' },
						{ label: 'Tools, results, and rules', translations: { 'zh-CN': '工具、结果和规则' }, slug: 'spec/agent' },
						{ label: 'The kit manifest', translations: { 'zh-CN': 'kit 清单' }, slug: 'spec/manifest' },
						{ label: 'Conformance', translations: { 'zh-CN': '一致性测试' }, slug: 'spec/conformance' },
					],
				},
			],
		}),
	],
});

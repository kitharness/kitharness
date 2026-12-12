// /llms.txt: the site map for language models (https://llmstxt.org): one line per page, docs pages
// pointing at their Markdown versions. Docs titles and descriptions come from the pages themselves;
// the narrative pages are listed here by hand (keep this list in step with the top bar).
import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import spec from '../data/spec-source.json';
import { SITE, hasMarkdown, mdPath, pagePath } from '../components/docs/markdown';

const narrative = [
	['/', 'Home', 'What KHP is and where to start.'],
	['/why/', 'Why KHP', 'The problem KHP addresses, and what it does not do.'],
	['/innovations/', 'Innovations', 'What is new in KHP, at the protocol level and in the theory behind it.'],
	['/cases/', 'Cases and implementations', 'Sessions with real kits and the list of public implementations.'],
	['/updates/', 'Updates', 'Changes to the specification, the conformance tool, and this site.'],
	['/about/', 'About KHP', 'Who maintains KHP, how versions work, and how to propose a change.'],
];
const order = ['spec', 'spec/agent', 'spec/manifest', 'spec/conformance', 'connect', 'implement', 'conformance'];

export const GET: APIRoute = async () => {
	const docs = (await getCollection('docs')).filter((e) => hasMarkdown(e.id) && !e.id.startsWith('zh-cn/'));
	docs.sort((a, b) => (order.indexOf(a.id) + 99) % 99 - (order.indexOf(b.id) + 99) % 99);
	const line = (e: (typeof docs)[number]) => `- [${e.data.title}](${SITE}${mdPath(pagePath(e.id))}): ${e.data.description ?? ''}`.trimEnd();
	const zh = (await getCollection('docs')).filter((e) => e.id.startsWith('zh-cn/') && hasMarkdown(e.id));
	const text = [
		'# Kit Harness Protocol (KHP)',
		'',
		`> KHP says how an AI agent uses a kit: an MCP server that makes one kind of file workable by AI, with tools to inspect, edit, check, and export real files. Specification: ${spec.version} (khp commit ${spec.commit.slice(0, 7)}, ${spec.date}). Source: https://github.com/kitharness/kitharness`,
		'',
		'Docs pages are linked as Markdown; each is also an HTML page at the same path without `.md` (for example /connect.md and /connect/). The specification pages are copied from the khp repository; requirement ids such as A44 or K2 are anchors on them (/spec/agent/#a44). /requirements.json lists every requirement id with its page and anchor.',
		'',
		'## Specification',
		'',
		...docs.filter((e) => e.id.startsWith('spec')).map(line),
		'',
		'## Guides',
		'',
		...docs.filter((e) => ['connect', 'implement', 'conformance'].includes(e.id)).map(line),
		'',
		'## Site',
		'',
		...narrative.map(([p, t, d]) => `- [${t}](${SITE}${p}): ${d}`),
		'',
		'## Optional',
		'',
		`- [Full text](${SITE}/llms-full.txt): the four specification pages and the connect, implement, and conformance guides in one Markdown file.`,
		`- [Requirement index](${SITE}/requirements.json): every requirement id, its page, anchor, and first sentence.`,
		...zh.map((e) => `- [${e.data.title}](${SITE}${mdPath(pagePath(e.id))}): Chinese (简体中文) version of ${pagePath(e.id.slice(6))}`),
		'',
	].join('\n');
	return new Response(text, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};

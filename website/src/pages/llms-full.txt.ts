// /llms-full.txt: the four specification pages and the connect, implement, and conformance guides,
// in full Markdown, in reading order (see /llms.txt for the site map).
import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import spec from '../data/spec-source.json';
import { toMarkdown } from '../components/docs/markdown';

const order = ['spec', 'spec/agent', 'spec/manifest', 'spec/conformance', 'connect', 'implement', 'conformance'];

export const GET: APIRoute = async () => {
	const docs = await getCollection('docs');
	const pages = order.map((id) => {
		const e = docs.find((d) => d.id === id);
		if (!e) throw new Error(`llms-full.txt: no docs page ${id}`);
		return toMarkdown(e);
	});
	const head = `# Kit Harness Protocol (KHP): specification and guides\n\n> ${spec.version}, khp commit ${spec.commit.slice(0, 7)} (${spec.date}). The specification and guides live at https://github.com/kitharness/kitharness. Pages are separated by lines of five equals signs.\n`;
	return new Response([head, ...pages].join('\n=====\n\n'), { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};

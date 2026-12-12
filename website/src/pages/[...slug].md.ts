// The Markdown version of every docs page: /connect.md, /spec/agent.md, /spec.md, /zh-cn/connect.md …
// (see src/components/docs/markdown.ts). Chinese spec pages are English fallbacks, so they have no
// Markdown of their own: use /spec/….md.
import type { APIRoute, GetStaticPaths } from 'astro';
import { getCollection } from 'astro:content';
import { hasMarkdown, toMarkdown, pagePath } from '../components/docs/markdown';

export const getStaticPaths = (async () => {
	const docs = await getCollection('docs');
	return docs
		.filter((e) => hasMarkdown(e.id))
		.map((entry) => ({ params: { slug: pagePath(entry.id).replace(/^\/|\/$/g, '') }, props: { entry } }));
}) satisfies GetStaticPaths;

export const GET: APIRoute = ({ props }) =>
	new Response(toMarkdown(props.entry as Parameters<typeof toMarkdown>[0]), {
		headers: { 'Content-Type': 'text/markdown; charset=utf-8' },
	});

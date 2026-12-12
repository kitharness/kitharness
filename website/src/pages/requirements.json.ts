// /requirements.json: every requirement id of the specification, with its page, anchor, and first
// sentence. Used by the search dialog (typing "A44" offers the requirement) and offered to agents
// in /llms.txt. Built from the generated spec pages by the same code that adds their anchors.
import type { APIRoute } from 'astro';
import { join } from 'node:path';
import spec from '../data/spec-source.json';
import { requirementIndex } from '../components/docs/rehype-requirements.mjs';

export const GET: APIRoute = () => {
	// Relative to the project root: this module is bundled elsewhere at build time.
	const items = requirementIndex(join(process.cwd(), 'src/content/docs/spec')).map(({ id, anchor, page, text }) => ({ id, url: `${page}#${anchor}`, text }));
	if (items.length < 50) throw new Error(`requirements.json: only ${items.length} requirements found in src/content/docs/spec`);
	return new Response(JSON.stringify({ version: spec.version, commit: spec.commit, requirements: items }, null, '\t'), {
		headers: { 'Content-Type': 'application/json; charset=utf-8' },
	});
};

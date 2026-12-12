// Facts for the narrative pages, read from src/data/claims.json, never typed into a page, and
// requirement links.
//   import { fact, reqHref } from './claims';
//   fact('docx-kit-lines')             // '575'
//   reqHref(lang, 'A46')               // '/spec/agent/#a46'
// An unknown id throws at build time, so a page cannot show a number that has no source.
import data from '../../data/claims.json';
import { href, type Lang } from '../site/i18n';

const facts = new Map<string, string>(data.facts.items.map((f) => [f.id, f.value]));

/** A fact that is not an experiment result (line counts, number of kits). */
export function fact(id: string): string {
	const f = facts.get(id);
	if (f === undefined) throw new Error(`claims.json has no fact "${id}"`);
	return f;
}

/** A requirement's anchor on the spec pages: A46 -> /spec/agent/#a46, K2 -> /spec/manifest/#k2. */
export function reqHref(lang: Lang, id: string): string {
	const page = id.startsWith('K') ? 'manifest' : 'agent';
	return `${href(lang, `/spec/${page}/`)}#${id.toLowerCase()}`;
}

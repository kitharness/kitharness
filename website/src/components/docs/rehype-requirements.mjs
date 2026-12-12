// Requirement ids (A44, K2, …) at render time, without touching the specification's text.
//
// - On the spec pages, each requirement's list item (`- **A44** …`) gets an anchor (`#a44`), the id
//   becomes a link to that anchor, and a "copy link" button sits beside it (made live by
//   RequirementLinks.astro; without JavaScript the id link is the permalink).
// - On every docs page, a mention of a defined id in running text links to its definition.
//   Code, headings, and existing links are left alone.
//
// The ids and the page that defines each come from the generated spec pages
// (src/content/docs/spec/*.md), read once when the config loads: see requirementIndex().
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const PAGES = { 'agent.md': '/spec/agent/', 'manifest.md': '/spec/manifest/', 'conformance.md': '/spec/conformance/', 'index.md': '/spec/' };
const DEF = /^\s*- \*\*([A-Z]{1,2}\d+[a-z]?)\*\*\s*(.*)$/;

/**
 * Every requirement defined in the spec pages: [{ id, anchor, page, file, text }], in page order.
 * `text` is the first line or so of the requirement, without Markdown emphasis, for search hints.
 * An id defined twice (A3 and A16 have an observe part and an act part) gets `a3`, then `a3-2`.
 */
export function requirementIndex(specDir) {
	const out = [];
	for (const [file, page] of Object.entries(PAGES)) {
		let src;
		try {
			src = readFileSync(join(specDir, file), 'utf8');
		} catch {
			continue;
		}
		const seen = new Map();
		const lines = src.split('\n');
		lines.forEach((line, i) => {
			const m = line.match(DEF);
			if (!m) return;
			const id = m[1];
			const n = (seen.get(id) ?? 0) + 1;
			seen.set(id, n);
			// The requirement's first sentence, up to about 160 characters, from the following lines.
			let text = m[2];
			for (let j = i + 1; j < lines.length && text.length < 200 && /^\s{2,}\S/.test(lines[j]); j++) text += ' ' + lines[j].trim();
			text = text.replace(/[*`]/g, '').replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').replace(/\s+/g, ' ').trim();
			const cut = text.search(/[.:;](\s|$)/);
			if (cut > 40 && cut < 180) text = text.slice(0, cut + 1);
			else if (text.length > 180) text = text.slice(0, 177).replace(/\s\S*$/, '') + '…';
			out.push({ id, anchor: n === 1 ? id.toLowerCase() : `${id.toLowerCase()}-${n}`, page, file, text });
		});
	}
	return out;
}

const textOf = (node) => (node.type === 'text' ? node.value : (node.children ?? []).map(textOf).join(''));
const el = (tagName, properties, children) => ({ type: 'element', tagName, properties, children });
const SKIP = new Set(['code', 'pre', 'a', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'script', 'style', 'button', 'svg']);
const MENTION = /\b([AK]\d+[a-z]?)\b/g;

/** rehype plugin. Options: { specDir } (the folder of the generated spec pages). */
export default function rehypeRequirements({ specDir }) {
	const index = requirementIndex(specDir);
	const first = new Map();
	for (const r of index) if (!first.has(r.id)) first.set(r.id, r);

	return (tree, file) => {
		const path = (file.path ?? file.history?.[0] ?? '').replace(/\\/g, '/');
		const m = path.match(/\/content\/docs\/(zh-cn\/)?(.+?)\.mdx?$/);
		if (!m) return;
		const zh = Boolean(m[1]);
		const slug = m[2];
		if (slug === '404') return;
		const specFile = slug.startsWith('spec/') || slug === 'spec' ? `${slug === 'spec' ? 'index' : slug.slice(5)}.md` : null;
		const prefix = zh ? '/zh-cn' : '';
		const seen = new Map();

		const hrefFor = (r) => (specFile && PAGES[specFile] === r.page ? `#${r.anchor}` : `${prefix}${r.page}#${r.anchor}`);

		// Definitions: <li> whose first element is <strong>ID</strong>, or <p><strong>ID</strong>… in a loose list.
		const definition = (li) => {
			const firstEl = (li.children ?? []).find((c) => c.type === 'element' || (c.type === 'text' && c.value.trim()));
			if (!firstEl || firstEl.type !== 'element') return null;
			const host = firstEl.tagName === 'p' ? firstEl : li;
			const strong = (host.children ?? []).find((c) => c.type === 'element' || (c.type === 'text' && c.value.trim()));
			if (!strong || strong.type !== 'element' || strong.tagName !== 'strong') return null;
			const id = textOf(strong).trim();
			if (!/^[A-Z]{1,2}\d+[a-z]?$/.test(id) || !first.has(id)) return null;
			return { host, strong, id };
		};

		const walk = (node, inSkip) => {
			if (node.type === 'element') {
				if (specFile && node.tagName === 'li') {
					const d = definition(node);
					if (d) {
						const n = (seen.get(d.id) ?? 0) + 1;
						seen.set(d.id, n);
						const anchor = n === 1 ? d.id.toLowerCase() : `${d.id.toLowerCase()}-${n}`;
						node.properties = { ...node.properties, id: anchor, className: [...(node.properties?.className ?? []), 'khp-req'], dataReq: d.id };
						const at = d.host.children.indexOf(d.strong);
						d.host.children.splice(
							at,
							1,
							el('a', { className: ['khp-req-id'], href: `#${anchor}` }, [d.strong]),
							el('button', { type: 'button', className: ['khp-req-copy'], dataReqCopy: anchor, hidden: true, ariaLabel: `Copy link to ${d.id}` }, [
								el('svg', { viewBox: '0 0 24 24', ariaHidden: 'true' }, [
									el('path', { d: 'M10 14a4 4 0 0 0 5.66 0l3-3a4 4 0 0 0-5.66-5.66l-1 1' }, []),
									el('path', { d: 'M14 10a4 4 0 0 0-5.66 0l-3 3a4 4 0 0 0 5.66 5.66l1-1' }, []),
								]),
							]),
						);
						// The rest of the item is walked below: mentions inside it still link (the id
						// itself is now inside an <a>, which is skipped).
					}
				}
				const skip = inSkip || SKIP.has(node.tagName);
				if (!node.children) return;
				const next = [];
				for (const c of node.children) {
					if (c.type === 'text' && !skip && c.value.match(MENTION)) next.push(...linkMentions(c.value));
					else {
						walk(c, skip);
						next.push(c);
					}
				}
				node.children = next;
			} else if (node.children) {
				node.children.forEach((c) => walk(c, inSkip));
			}
		};

		const linkMentions = (value) => {
			const parts = [];
			let last = 0;
			for (const mm of value.matchAll(MENTION)) {
				const r = first.get(mm[1]);
				if (!r) continue;
				if (mm.index > last) parts.push({ type: 'text', value: value.slice(last, mm.index) });
				parts.push(el('a', { className: ['khp-req-ref'], href: hrefFor(r) }, [{ type: 'text', value: mm[1] }]));
				last = mm.index + mm[1].length;
			}
			if (last < value.length) parts.push({ type: 'text', value: value.slice(last) });
			return parts;
		};

		walk(tree, false);
	};
}

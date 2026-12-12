#!/usr/bin/env node
// Checks every internal link, image, and #anchor in the built site (dist/), and lists the
// external links. Run after `npm run build`:  node scripts/check-links.mjs [--external]
// With --external it also requests each external URL once and reports non-2xx/3xx answers.
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { dirname, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const dist = join(dirname(fileURLToPath(import.meta.url)), '..', 'dist');
const files = [];
(function walk(d) {
	for (const n of readdirSync(d)) {
		const p = join(d, n);
		if (statSync(p).isDirectory()) walk(p);
		else if (p.endsWith('.html')) files.push(p);
	}
})(dist);

const ids = new Map();
const idsOf = (file) => {
	if (!ids.has(file)) ids.set(file, new Set([...readFileSync(file, 'utf8').matchAll(/\sid="([^"]+)"/g)].map((m) => m[1])));
	return ids.get(file);
};
const target = (path) => {
	if (path === '/404/') return join(dist, '404.html'); // the 404 page names itself /404/
	const p = join(dist, decodeURI(path));
	if (existsSync(p) && statSync(p).isFile()) return p;
	if (existsSync(join(p, 'index.html'))) return join(p, 'index.html');
	if (existsSync(`${p}.html`)) return `${p}.html`;
	return null;
};

const broken = [];
const external = new Map();
for (const file of files) {
	const html = readFileSync(file, 'utf8');
	const page = '/' + relative(dist, file).replace(/index\.html$/, '');
	for (const [, attr, raw] of html.matchAll(/\s(href|src)="([^"]+)"/g)) {
		const url = raw.replace(/&amp;/g, '&');
		if (/^(mailto:|data:|javascript:)/.test(url)) continue;
		if (/^https?:\/\//.test(url)) {
			if (!url.startsWith('https://kitharness.org/')) {
				if (!external.has(url)) external.set(url, new Set());
				external.get(url).add(page);
				continue;
			}
		}
		const abs = new URL(url, `https://kitharness.org${page}`);
		if (abs.host !== 'kitharness.org') continue;
		const t = target(abs.pathname);
		if (!t) {
			broken.push(`${page}: ${attr} ${url} (no such file)`);
			continue;
		}
		if (abs.hash && t.endsWith('.html') && !idsOf(t).has(decodeURIComponent(abs.hash.slice(1)))) {
			broken.push(`${page}: ${url} (no such anchor)`);
		}
	}
}

console.log(`${files.length} pages checked.`);
console.log(`External links (${external.size}):`);
for (const [url, pages] of [...external].sort()) console.log(`  ${url}  (${pages.size} page${pages.size > 1 ? 's' : ''})`);
if (process.argv.includes('--external')) {
	for (const url of external.keys()) {
		try {
			const res = await fetch(url, { method: 'GET', redirect: 'follow' });
			if (res.status >= 400) broken.push(`external ${url}: HTTP ${res.status}`);
		} catch (e) {
			broken.push(`external ${url}: ${e.message}`);
		}
	}
}
if (broken.length) {
	console.log(`Broken (${broken.length}):`);
	for (const b of broken) console.log(`  ${b}`);
	process.exit(1);
}
console.log('No broken links.');

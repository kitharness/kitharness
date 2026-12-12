// Entries of /updates/: short posts in src/data/updates/<slug>.<lang>.md, each optionally carrying
// the matching section of the repository's CHANGES.md (prepared by scripts/prepare-docs.mjs).
//   import { updates, typeLabel } from './updates';
//   updates('en')   // newest first
import changes from '../../data/changes.json';
import type { Lang } from '../site/i18n';

export type UpdateType = 'spec' | 'conformance' | 'implementations' | 'site';
export interface Update {
	slug: string;
	title: string;
	date: string;
	types: UpdateType[];
	summary: string;
	link?: string;
	source?: string;
	changes?: { title: string; html: string; commit: string };
	Content: any;
}

const files = import.meta.glob<{ frontmatter: Record<string, any>; Content: any }>('../../data/updates/*.md', { eager: true });

export function updates(lang: Lang): Update[] {
	const list: Update[] = [];
	for (const [path, mod] of Object.entries(files)) {
		const m = path.match(/([\w-]+)\.(en|zh-cn)\.md$/);
		if (!m || m[2] !== lang) continue;
		const fm = mod.frontmatter;
		const section = fm.changes ? changes.versions.find((v) => v.version === fm.changes) : undefined;
		if (fm.changes && !section) throw new Error(`Missing CHANGES.md section ${fm.changes} for ${path}`);
		list.push({
			slug: m[1],
			title: fm.title,
			date: fm.date,
			types: fm.types,
			summary: fm.summary,
			link: fm.link,
			source: fm.source,
			changes: section ? { title: section.title, html: section.html, commit: changes.commit } : undefined,
			Content: mod.Content,
		});
	}
	return list.sort((a, b) => b.date.localeCompare(a.date) || a.slug.localeCompare(b.slug));
}

export const changesSource = { commit: changes.commit, date: changes.date, repo: changes.repo };

const labels: Record<UpdateType, { en: string; 'zh-cn': string }> = {
	spec: { en: 'spec', 'zh-cn': '规范' },
	conformance: { en: 'conformance', 'zh-cn': '一致性' },
	implementations: { en: 'implementations', 'zh-cn': '实现' },
	site: { en: 'site', 'zh-cn': '站点' },
};
export const updateTypes = Object.keys(labels) as UpdateType[];
export const typeLabel = (lang: Lang, t: UpdateType) => labels[t][lang];

/** "2026-11-18" -> "18 Nov 2026" or "2026 年 11 月 18 日" */
export function formatDate(lang: Lang, iso: string): string {
	const [y, m, d] = iso.split('-').map(Number);
	if (lang === 'zh-cn') return `${y} 年 ${m} 月 ${d} 日`;
	const mon = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][m - 1];
	return `${d} ${mon} ${y}`;
}

// RSS 2.0 for /updates/rss.xml and /zh-cn/updates/rss.xml, written by hand (no dependency).
import type { Lang } from '../site/i18n';
import { href } from '../site/i18n';
import { typeLabel, updates } from './updates';

const site = 'https://kitharness.org';
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

export function rss(lang: Lang): Response {
	const zh = lang === 'zh-cn';
	const items = updates(lang)
		.map((u) => {
			const url = `${site}${href(lang, `/updates/${u.slug}/`)}`;
			const [y, m, d] = u.date.split('-').map(Number);
			return `    <item>
      <title>${esc(u.title)}</title>
      <link>${url}</link>
      <guid isPermaLink="true">${url}</guid>
      <pubDate>${new Date(Date.UTC(y, m - 1, d, 12)).toUTCString()}</pubDate>
${u.types.map((t) => `      <category>${esc(typeLabel(lang, t))}</category>`).join('\n')}
      <description>${esc(u.summary)}</description>
    </item>`;
		})
		.join('\n');
	const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>${zh ? 'Kit Harness Protocol 动态' : 'Kit Harness Protocol updates'}</title>
    <link>${site}${href(lang, '/updates/')}</link>
    <atom:link href="${site}${href(lang, '/updates/rss.xml')}" rel="self" type="application/rss+xml" />
    <description>${zh ? '规范、一致性检查工具、实现和站点的变化。' : 'Changes to the specification, the conformance tool, the implementations, and this site.'}</description>
    <language>${zh ? 'zh-CN' : 'en'}</language>
${items}
  </channel>
</rss>
`;
	return new Response(xml, { headers: { 'Content-Type': 'application/rss+xml; charset=utf-8' } });
}

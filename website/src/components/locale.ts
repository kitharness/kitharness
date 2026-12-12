// The site's two languages: English at the root, Simplified Chinese under /zh-cn/.
// Works on Starlight pages and on custom pages (src/pages/), where `locals.starlightRoute` throws.
export type Lang = 'en' | 'zh-cn';

interface PageContext {
	url: URL;
	locals: object;
}

export function langOf({ url, locals }: PageContext): Lang {
	try {
		const route = (locals as { starlightRoute?: { locale?: string } }).starlightRoute;
		if (route?.locale === 'zh-cn') return 'zh-cn';
	} catch {
		// Not a Starlight page: decide from the URL.
	}
	return /^\/zh-cn(\/|$)/.test(url.pathname) ? 'zh-cn' : 'en';
}

// Prefix a root-relative site path with the page's locale.
export function localePath(lang: Lang, path: string): string {
	return lang === 'zh-cn' ? `/zh-cn${path}` : path;
}

// The same page in the other language: /x/ <-> /zh-cn/x/.
export function otherLocalePath(lang: Lang, pathname: string): string {
	if (lang === 'zh-cn') return pathname.replace(/^\/zh-cn(?=\/|$)/, '') || '/';
	return `/zh-cn${pathname === '/' ? '/' : pathname}`;
}

// The page's path without the locale prefix, always starting with '/'.
export function basePath(pathname: string): string {
	return pathname.replace(/^\/zh-cn(?=\/|$)/, '') || '/';
}

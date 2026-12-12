// Data side of SessionReplay.astro: the session JSON format, and how each step's preview is derived.
// The format is documented in src/components/site/README.md ("Session JSON").
import type { Lang } from '../locale';

export type Localized = { en: string; 'zh-cn': string };

export interface SessionStep {
	/** Tool name as called, e.g. `docx_inspect`. */
	tool: string;
	/** The arguments as sent. */
	args: Record<string, unknown>;
	/** `ok`, `error` (structured tool error), or `diagnostics` (check found something). */
	status: 'ok' | 'error' | 'diagnostics';
	/** One short line shown under the call. */
	summary?: string;
	/** What this step is for, in both languages. */
	note?: Localized;
	/** The tool's structured result (trimmed). */
	result?: Record<string, any>;
	/** Optional explicit preview: an image under public/ (with alt text, and its size in pixels).
	 *  With `video`, the image is the clip's poster; the clip plays muted and looped. */
	preview?: { image: string; alt: Localized; width?: number; height?: number; video?: { mp4: string; webm?: string } };
}

export interface Session {
	id: string;
	/** `recording`: real calls to a real kit. `illustration`: drawn from a text, not recorded. */
	kind: 'recording' | 'illustration';
	recorded?: string;
	/** `scripted` (fixed client, no model) or `model` (a model chose the calls). */
	driver?: 'scripted' | 'model';
	driverNote?: Localized;
	kit?: {
		id?: string;
		name: string;
		/** The kit's version, as its tools reported it (`interface`). */
		version?: string;
		level?: string;
		source?: string;
		repo?: string;
		commit?: string;
		/** `source`: built from the repository at `commit`; `release`: a published build. */
		build?: 'source' | 'release';
		/** The MCP server and SDK that served the kit (`kition 0.3.0`). */
		sdk?: string;
	};
	file?: string;
	fixture?: Localized;
	/** How the session's clips were made from the kit's output. */
	mediaNote?: Localized;
	/** For illustrations: where it comes from. */
	sourceNote?: Localized;
	steps: SessionStep[];
}

export interface DocParagraph {
	index: number;
	style: string;
	text: string;
}
export interface DocTable {
	index: number;
	rows: string[][];
}
export interface DocState {
	file: string;
	version?: string;
	paragraphs: DocParagraph[];
	tables: DocTable[];
}

export type StepView =
	| {
			kind: 'image';
			image: string;
			alt: string;
			/** A clip the kit rendered; `image` is its poster. */
			video?: { mp4: string; webm?: string };
			width?: number;
			height?: number;
			/** Set when the image is an earlier step's preview, shown behind this step's result. */
			from?: number;
			/** The file was edited since that preview was drawn (this step included). */
			stale?: boolean;
			card?: ResultCard;
	  }
	| { kind: 'commands'; commands: { id: string; title?: string; description?: string; closest?: boolean }[]; doc?: DocState }
	| { kind: 'doc'; doc: DocState; changed: string[]; ghost?: { table: number; row: number; column: number }; card?: ResultCard }
	| { kind: 'json'; json: string };

export interface ResultCard {
	tone: 'ok' | 'warn';
	head: string;
	lines: string[];
}

/** A document state from an inspect-like result (`paragraphs` and `tables` with cells). */
function docFrom(result: Record<string, any> | undefined, file: string): DocState | null {
	if (!result || !Array.isArray(result.paragraphs)) return null;
	const tables: DocTable[] = (result.tables ?? []).map((t: any) => {
		const rows: string[][] = [];
		for (const c of t.cells ?? []) {
			(rows[c.row] ??= [])[c.column] = c.text;
		}
		return { index: t.index, rows };
	});
	return {
		file: result.path ?? file,
		version: result.version,
		paragraphs: result.paragraphs.map((p: any) => ({ index: p.index, style: p.style ?? 'Normal', text: p.text ?? '' })),
		tables,
	};
}

/** Addresses that differ between two states: `p1`, `t0r1c1`. */
function diff(a: DocState | null, b: DocState): string[] {
	if (!a) return [];
	const out: string[] = [];
	for (const p of b.paragraphs) {
		const q = a.paragraphs.find((x) => x.index === p.index);
		if (!q || q.text !== p.text) out.push(`p${p.index}`);
	}
	for (const t of b.tables) {
		const u = a.tables.find((x) => x.index === t.index);
		t.rows.forEach((row, r) =>
			row.forEach((cell, c) => {
				if (u?.rows[r]?.[c] !== cell) out.push(`t${t.index}r${r}c${c}`);
			})
		);
	}
	return out;
}

const short = (v?: string) => (v ? v.slice(0, 7) : '');

/** A result card for a step of a session with rendered previews (kits served by any MCP server). */
function genericCard(step: SessionStep, labels: { rolledBack: string; noDiagnostics: string }): ResultCard | undefined {
	const r = step.result ?? {};
	const action = step.tool.replace(/^[a-z0-9]+_/, '');
	if (step.status === 'error' || r.error) {
		const e = r.error ?? {};
		return { tone: 'warn', head: `${e.code ?? 'error'}${e.index != null ? ` · step ${e.index}` : ''}`, lines: [e.message ?? step.summary ?? ''].filter(Boolean) };
	}
	if (action === 'run' || action === 'batch') {
		const done: string[] = (r.completed ?? []).map((c: any) => `✓ ${c.command}`);
		const ch = r.changes ?? {};
		const count = (k: string) => (Array.isArray(ch[k]) ? ch[k].filter((x: any) => typeof x === 'object').length : 0);
		const changes = ['created', 'changed', 'moved', 'deleted'].filter((k) => count(k)).map((k) => `${count(k)} ${k}`);
		const fresh: any[] = r.diagnostics?.new ?? [];
		const resolved: any[] = r.diagnostics?.resolved ?? [];
		const lines = [done.join('  ')];
		if (changes.length) lines.push(`changes: ${changes.join(', ')}`);
		for (const d of fresh) lines.push(`+ ${d.code}`);
		for (const d of resolved) lines.push(`− ${d.code} (resolved)`);
		const where = r.draft || step.args.draft ? 'draft' : r.saved ? 'saved' : '';
		return { tone: fresh.some((d) => d.severity !== 'info') ? 'warn' : 'ok', head: `${done.length} steps${where ? ` · ${where}` : ''}`, lines: lines.filter(Boolean) };
	}
	if (action === 'check') {
		const diags: any[] = r.diagnostics ?? [];
		if (!diags.length) return { tone: 'ok', head: labels.noDiagnostics, lines: [] };
		const serious = diags.some((d) => d.severity !== 'info');
		const counts = ['error', 'warning', 'info'].map((s) => [s, diags.filter((d) => d.severity === s).length] as const).filter(([, n]) => n);
		return {
			tone: serious ? 'warn' : 'ok',
			head: counts.map(([s, n]) => `${n} ${s === 'info' ? 'note' : s}${n > 1 ? 's' : ''}`).join(' · '),
			lines: diags.slice(0, 3).map((d) => `${d.code}: ${d.message ?? ''}${d.fix ? `  → fix: ${d.fix.command}` : ''}`),
		};
	}
	if (/^draft_/.test(action)) {
		return { tone: 'ok', head: `${r.state ?? 'ok'}`, lines: [step.summary ?? ''].filter(Boolean) };
	}
	return undefined;
}

/** Compute what each step's preview shows. */
export function stepViews(session: Session, lang: Lang, labels: { rolledBack: string; noDiagnostics: string }): StepView[] {
	const file = session.file ?? '';
	const steps = session.steps;
	const inspectState = steps.map((s) => (/_inspect$/.test(s.tool) ? docFrom(s.result, file) : null));
	const first = inspectState.find(Boolean) ?? null;
	let current: DocState | null = null;
	const imaged = steps.map((s, i) => (s.preview?.image ? i : -1)).filter((i) => i >= 0);

	return steps.map((step, i) => {
		const pv = step.preview;
		if (pv?.image) return { kind: 'image', image: pv.image, alt: pv.alt[lang] ?? pv.alt.en, width: pv.width, height: pv.height, video: pv.video };
		if (imaged.length && !/_commands$/.test(step.tool)) {
			// A session with rendered previews: show this step's result over the latest picture
			// (the one before it, or the first one), marked as an earlier step's.
			const from = [...imaged].reverse().find((j) => j < i) ?? imaged[0];
			const p = steps[from].preview!;
			const stale = steps.slice(from + 1, i + 1).some((s) => /_(run|batch)$/.test(s.tool) && s.status !== 'error');
			return { kind: 'image', image: p.image, alt: p.alt[lang] ?? p.alt.en, width: p.width, height: p.height, from, stale, card: genericCard(step, labels) };
		}
		const r = step.result ?? {};
		const action = step.tool.replace(/^[a-z0-9]+_/, '');

		if (inspectState[i]) {
			const doc = inspectState[i]!;
			const changed = current ? diff(first, doc) : [];
			current = doc;
			return { kind: 'doc', doc, changed };
		}
		if (action === 'commands' && Array.isArray(r.commands)) {
			return { kind: 'commands', commands: r.commands, doc: current ?? undefined };
		}
		if (action === 'run' && current) {
			if (r.error) {
				const failing = (step.args.steps as any[])?.[r.error.index ?? 0];
				const p = failing?.params ?? {};
				const ghost =
					failing?.command === 'table.set-cell' && current.tables[p.table] && p.row >= current.tables[p.table].rows.length
						? { table: p.table, row: p.row, column: p.column }
						: undefined;
				const rolled = (r.rolledBack ?? []).map((s: any) => `${s.command} (step ${s.index})`);
				return {
					kind: 'doc',
					doc: current,
					changed: [],
					ghost,
					card: {
						tone: 'warn',
						head: `${r.error.code} · step ${r.error.index ?? 0}`,
						lines: [r.error.message, ...(rolled.length ? [`${labels.rolledBack}: ${rolled.join(', ')}`] : [])],
					},
				};
			}
			// The state after a successful run is what the next inspect reports.
			const next = inspectState.slice(i + 1).find(Boolean) ?? current;
			const changed = diff(current, next);
			const files = (r.files ?? []).map((f: any) => `${f.path} → ${short(f.version)}`);
			const card: ResultCard = {
				tone: 'ok',
				head: `${(r.completed ?? []).length} steps${r.saved ? ' · saved' : ''}`,
				lines: [(r.completed ?? []).map((s: any) => `✓ ${s.command}`).join('  '), ...files].filter(Boolean),
			};
			current = next;
			return { kind: 'doc', doc: next, changed, card };
		}
		if (action === 'check' && current) {
			const diags: any[] = r.diagnostics ?? [];
			return {
				kind: 'doc',
				doc: current,
				changed: diff(first, current),
				card: diags.length
					? { tone: 'warn', head: `${diags.length} diagnostics`, lines: diags.map((d) => `${d.code}: ${d.message ?? ''}`) }
					: { tone: 'ok', head: labels.noDiagnostics, lines: r.summary ? [r.summary] : [] },
			};
		}
		return { kind: 'json', json: JSON.stringify(r, null, 2).slice(0, 1200) };
	});
}

/** A compact rendering of a call's arguments for the log line. */
export function shortArgs(args: Record<string, unknown>): string {
	const parts: string[] = [];
	for (const [k, v] of Object.entries(args)) {
		if (k === 'path') parts.unshift(String(v));
		else if (k === 'steps' && Array.isArray(v)) parts.push(`[${v.map((s: any) => s.command).join(', ')}]`);
		else parts.push(`${k}: ${JSON.stringify(v)}`);
	}
	return parts.join(', ');
}

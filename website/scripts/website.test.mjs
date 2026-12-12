// Check the public build against the repository inputs, including the agent-facing routes.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

const read = (name) => readFileSync(new URL('../' + name, import.meta.url), 'utf8');
const built = (name) => read('dist/' + name);
const example = JSON.parse(read('../examples/docx-python/kit.json'));
const version = read('../spec/index.md').match(/^\| Version \| (KHP \d{6}[^|]*) \|$/m)[1];
const label = 'KHP ' + example.khp;

test('The specification, change log and example use the same month', () => {
	assert.match(example.khp, /^\d{4}(0[1-9]|1[0-2])$/);
	assert.equal(version.split(',')[0], label);
	assert.equal(read('../CHANGES.md').match(/^## (KHP \d{6})\b/m)[1], label);
});

test('Both languages include the current specification and example', () => {
	for (const lang of ['', 'zh-cn/']) {
		for (const page of ['', 'about/', 'spec/', 'conformance/', 'implement/']) {
			const file = lang + page + 'index.html';
			const html = built(file);
			assert.ok(html.includes(label), file);
			assert.doesNotMatch(html, /\{\{(khp|exampleCommit|exampleVersion)\}\}/);
		}
		const guide = built(lang + 'implement.md');
		assert.ok(guide.includes(`"khp": "${example.khp}"`));
		assert.ok(guide.includes(example.id));
		assert.match(guide, /kitharness\/kitharness\/blob\/[a-f0-9]{40}\/examples\/docx-python\/kit\.json#L2-L5/);
		assert.ok(built(lang + 'updates/rss.xml').includes('kitharness.org'));
	}
});

test('Agent-readable pages include the specification and resolvable rule anchors', () => {
	const index = JSON.parse(built('requirements.json'));
	assert.equal(index.version, version);
	assert.match(index.commit, /^[a-f0-9]{40}$/);
	for (const page of ['spec.md', 'spec/agent.md', 'spec/manifest.md', 'spec/conformance.md', 'llms.txt', 'llms-full.txt']) {
		const text = built(page);
		assert.ok(text.includes(version), page);
		assert.ok(text.includes(index.commit.slice(0, 7)), page);
	}
	assert.ok(index.requirements.some((r) => r.id === 'K2'));
	const pages = new Map();
	for (const { url } of index.requirements) {
		const [path, anchor] = url.split('#');
		if (!pages.has(path)) pages.set(path, built(path.slice(1) + 'index.html'));
		assert.ok(pages.get(path).includes(`id="${anchor}"`), url);
	}
});

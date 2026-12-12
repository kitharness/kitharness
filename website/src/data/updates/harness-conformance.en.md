---
title: 'Checking agent harnesses with KHP'
date: '2026-11-14'
types: [spec, conformance]
summary: 'khp check can now test an agent harness with scripted turns, and reports what it cannot observe as not checked. Kits are checked as before.'
source: 'kitharness/kitharness CHANGES.md and spec/conformance.md (Agent harnesses)'
---

The KHP draft adds conformance for the other side of the protocol: the
agent harness. `khp check --harness` drives an adapter with scripted turns, without calling a
model, and checks session logging, previews, fixes, drafts, errors, and file handling.

Some duties cannot be observed this way: a model's reasoning, how an approval screen behaves,
or privacy from unrelated processes. The report says **not checked** for them, never pass.
Harness conformance adds no requirement on kits; kit tiers and kit checks are unchanged. The
protocol is still a draft.

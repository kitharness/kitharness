---
title: 'An example kit: python-docx at the basic tier'
date: '2026-11-15'
types: [implementations]
summary: 'examples/docx-python wraps python-docx in an MCP server with six tools. It shows that wrapping an existing file library is enough for the basic tier.'
link: '/cases/#library'
source: 'kitharness/kitharness examples/docx-python; khp check run on 2026-11-18'
---

`examples/docx-python` in kitharness/kitharness is a small third-party-style kit: a Python MCP server
around python-docx that edits body paragraphs and simple tables in real `.docx` files. It keeps
every path inside the workspace, applies a run's steps all or none, reports links as data, and
claims the basic tier, nothing more.

Its README walks through each file and the `khp check` command that tests it. On 18 November
2026 that command passed at basic; see the [registry](/cases/#registry).

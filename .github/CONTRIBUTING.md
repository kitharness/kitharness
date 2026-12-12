# Contributing to the Kit Harness Protocol

Thank you for helping. This repository holds the KHP specification (`spec/`), the conformance
checker (`tools/conformance/`), example kit (`examples/docx-python/`) and [website](../website/README.md).

## Before you start

- For a change to the specification, open an issue first and describe the problem it solves. A
  specification change affects every kit and harness, so it is discussed before it is written.
- For a bug in the checker or the example, open an issue with the command you ran and its output,
  or send a pull request with a fix.
- Security problems are not reported in public issues; see [SECURITY.md](SECURITY.md).

## Rules for changes

- Use English for code, documentation and commits. Keep website translations in sync with
  the English pages. Requirements use the RFC 2119 keywords and keep their ids
  (A, K): never renumber an id or reuse a skipped one
  ([spec/index.md](../spec/index.md#51-where-each-requirement-lives) lists them).
- Name each KHP version by the year and month of the specification (`YYYYMM`). Record added,
  changed and removed requirements in [CHANGES.md](../CHANGES.md).
- A specification page is readable alone and stays implementation-neutral: no product notes,
  private repositories, or local paths in `spec/`.
- Never write a local username, home directory, absolute path, secret, or token into a file.
  Links are repository-relative; command examples use placeholders such as `$REPO_ROOT`.

## Local checks

Before you open a pull request, build and type-check the checker (`pnpm --dir tools/conformance
build` and `typecheck`) and run the local-path scan in the pull request template, and say in it what
you ran.

For changes to the website, specification, change log or DOCX example, also run
`npm ci --prefix website` and `npm run check --prefix website` from the repository root.

## License

By contributing you agree that your contribution is licensed under the Apache License 2.0, the
license of this repository ([LICENSE](../LICENSE)).

# Changes

## KHP 202612 (draft)

The first public text of the Kit Harness Protocol: how an AI agent uses a kit
through MCP. The specification is [spec/agent.md](spec/agent.md),
[spec/manifest.md](spec/manifest.md), and [spec/conformance.md](spec/conformance.md),
introduced by [spec/index.md](spec/index.md). Implementation-specific data models, editors, hosts, embedding,
and sync are outside its scope.

- Tools, parameter schemas, canonical JSON results, previews, diagnostics,
  structured errors, and the MCP binding.
- Workspace containment, file parameters, file-write records, attribution,
  session logging, person-approved draft merge and discard, atomic runs, and
  edits that address only their intended changes.
- KHP versions use the year and month (`YYYYMM`). Manifests and both kinds
  of conformance report carry the same six-digit string in `khp` (K2).
- The minimal manifest, its MCP resource, and the basic, Agent-ready, and
  Agent-ready complete conformance tiers.
- Kit conformance and harness conformance with `khp check`.
- A harness may lend a kit the fonts installed where it runs (section 10.6;
  A37 and A39 name them beside the fonts the kit ships).

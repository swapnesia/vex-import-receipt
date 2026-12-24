# Construct a local observation

A snapshot is a UTF-8 JSON object. Only share synthetic or sanitized examples publicly; operational reports may reveal sensitive inventory.

```json
{
  "schema": "vex-receipt/1",
  "project": "demo-project",
  "batch": "review-017",
  "complete": false,
  "findings": [
    {"component":"alpha@1", "source":"DEMO", "id":"TEST-01", "state":"in_triage", "suppressed":false}
  ]
}
```

1. Take one observation before and one after the batch. Keep project/version, component identities, observation method, filters and coverage scope the same. Reuse the same project and batch label. Do not mix state labels from different systems.
2. For each observed finding, identify the component with a stable reference that is unique **within this project**, include the originating source and finding ID. If adapting saved DT exports, use the metadata project ref and the component ref from the adapter; preserve both routes' identifiers exactly. A component name alone generally is not unique.
3. Supply the recorded state and an explicit suppression boolean when available from your already authorized auditing workflow. If the flag was not recorded at capture time, omit it or set it to null. An unobserved flag is not false. Likewise `state: null` means no comparable state value was recorded, not the explicitly recorded string `"NOT_SET"`.
4. Use `complete: true` **only** when the observation really includes every finding (including suppressed findings) in the promised shared scope, with pagination and filtering accounted for. The tool cannot check that promise. Use false for a partial page, filtered view or unknown coverage. Completeness controls absence claims, not whether fields on observed rows may be compared.
5. Run `compare`. JSON exposes both observed values and presence for each row. A report intentionally ignores author names, notes, timestamps and explanations: it is a compact review aid, not a tamper-evident audit log. A row missing on both sides cannot be reported.
6. For CI, `--require-known --fail-on-change` distinguishes a partial capture (3) from a confirmed difference (1). Do not treat either as success. Use `--fail-on-state-change` or `--fail-on-suppression-change` instead when only a specific known field transition should fail the job. The targeted checks do not fail on added, removed or missing evidence by themselves. Combine with `--require-known` when a guarantee is required; incomplete evidence takes priority and exits 3. For human review, omit the exit-code flags.

The DT adapter expects a named source for each entry, a project ref, and a top-level component for each affected ref. Exports without a vulnerability list are rejected rather than mistaken for an empty audit. An explicitly empty list is accepted. The adapter does not support XML, generic SBOMs, global analyses, nested-only component references, or side effects such as applying an import. Normalize other schemas yourself or use the native JSON shown above.

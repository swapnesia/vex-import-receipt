# VEX Import Receipt

<picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/media/vex-import-receipt-still.png"><img src="docs/media/vex-import-receipt-motion.svg" width="580" alt="VEX Import Receipt: the analysis stays not_affected; the suppression flag changes from false to true."></picture>

[Read this example step by step](docs/walkthrough.md) · [Animated GIF](docs/media/vex-import-receipt.gif) · [Still image](docs/media/vex-import-receipt-still.png)

A finding disappeared from the default audit view after a VEX import. Was its analysis changed, was it suppressed, or did your export simply stop listing it? This offline CLI compares **two local observations** and keeps those questions separate. It never infers a suppression flag from the analysis state.

**[Walk through two cases: Did suppression change, or is the evidence missing?](docs/walkthrough.md)** Predict each result, then reveal the real CLI output. For the offline browser version, open `docs/index.html` from the downloaded project.

```text
 BEFORE                     AFTER
    |                          |
    +----- match same row -----+
       (component, source, ID)
                 |
                 v
               RECEIPT
        presence: seen -> seen
           state: triage -> not affected
      suppressed: false -> true
        missing evidence: ?
```

## Try it in 30 seconds

From the repository root, with Python 3.9+ (no install, internet or account required):

```console
python3 -m vex_receipt compare examples/before.json examples/after.json
```

On Windows use `py -3` instead of `python3`. The two fixtures represent one synthetic batch. Both rows were present in both snapshots. For **alpha**, the state *and* suppression changed; for **beta**, **only** the suppression flag changed:

```text
[changed] beta@1 / DEMO / TEST-02
  presence:   observed -> observed
  state:      not_affected -> not_affected (unchanged)
  suppressed: false -> true (changed)
```

Text receipts keep the console’s native characters. If a strict output encoding cannot represent a character, the CLI prints a backslash escape for that character rather than dropping the receipt or changing the CI result. Use JSON for machine comparisons.

To produce a review artifact, redirect JSON to a **new** file:

```console
python3 -m vex_receipt compare examples/before.json examples/after.json --format json > receipt.json
```

Optional installation in a virtual environment: `python -m pip install .`, then `vex-receipt --help`. Installation builds locally; pip may fetch packaging tools, but the CLI has **no runtime dependencies**. For offline use prefer the no-install command.

## Use a local Dependency-Track VEX export

This is a **read-only adapter**, not a scanner, VEX importer or API connector. It reads the documented **project CycloneDX JSON export shape from Dependency-Track**, not arbitrary CycloneDX documents. Demo fixtures are invented; no live instance or real finding was tested.

```console
python3 -m vex_receipt adapt examples/dt-export.json --batch review-017 > normalized.json
python3 -m vex_receipt compare normalized.json normalized.json --require-known
```

The second command **intentionally exits 3**: identical VEX exports do not prove identical suppression. `adapt` expands each entry's `affects[].ref` into a row, keeps the component reference, source and finding ID, and copies `analysis.state` without translating it. It rejects missing identities, unmatched top-level component refs, and duplicate row identities instead of guessing. Use the same state vocabulary in both inputs.

On Windows PowerShell 5.1, use `| Out-File -Encoding utf8 normalized.json` instead of `> normalized.json`; plain redirection there writes UTF-16. JSON escapes non-ASCII characters for portable redirection, but readers recover the original strings.

The [upstream export reference](https://dependencytrack.github.io/docs/next/reference/vex-and-vdr/) specifies stable project/component references for exports from the same project, excludes inactive findings, and explicitly lists suppression as **not emitted**. The adapter therefore sets `suppressed: null` and `complete: false`. To include flags, normalize an authorized audit observation of the **same rows at the same time** using the [input guide](docs/observations.md). No automatic fetch or hidden-state inference. The [user-reported case on version 5.1.1](https://github.com/DependencyTrack/dependency-track/issues/7512) motivated the separate columns; do not assume its behavior holds in other versions.

## Interpret a receipt

| Row status | Meaning |
|---|---|
| changed | At least one independent observed field changed; another may still be unknown. |
| unchanged | Same row, with **both** state and suppression known and equal. |
| added / removed | Row absent from a snapshot explicitly marked complete for the same scope; not proof a finding was created or deleted in the service. |
| unknown | Missing row on an incomplete side, or no observed change with a missing field. |

The summary counts **row status**, not missing values. A `changed` row can have an unknown suppression flag, for example. Check **Evidence gaps** (JSON: `evidence_gaps`): each counter counts affected rows once, and a row can count in multiple columns. Missing values are counted for rows actually observed on at least one side; confirmed absent rows are not expected to have values on the absent side.

Presence is membership in the supplied snapshot, **not proof a UI displayed a row**. Suppression is a flag, not proof of resolution. Before/after snapshots alone do not establish the import *caused* a change. A batch label is a comparison label, not proof of isolation. Other processes could have changed the audit state.

For a targeted CI check, use `--fail-on-state-change` or `--fail-on-suppression-change`. Each one exits 1 only for a change to a known value on both sides of the same finding. For example, a suppression-only change passes the state check, but fails the suppression check. Additions, removals and unknown values do not trigger either targeted check. Select both flags to fail on either kind of change, or use `--fail-on-change` to include additions and removals too.

If `compare` cannot read or validate one snapshot, its error identifies the positional input. For example, `vex-receipt: after input: complete: expected true or false` means to fix the second file. No partial report is written. If both files are valid but use different project or batch labels, the error refers to the pair instead.

**Exit codes:** 0 report generated (even if changes), 1 a selected change check found a difference, 2 invalid/unreadable input or CLI usage, 3 incomplete coverage or missing observations with `--require-known`. Code 3 takes priority over 1. Flags do not change the report. Redirection overwrites files in your shell; never use an input path as the output.

Run tests: `python3 -m unittest discover -s tests -v`. See [release notes](CHANGELOG.md) and the [format and handoff guide](docs/observations.md). This is an independent project, not an official Dependency-Track component.

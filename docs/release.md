# Release draft: v0.1.0

**Title:** VEX Import Receipt v0.1.0 — what changed after import?

An offline before/after review for Dependency-Track users. This first release compares three independent signals: whether a row occurs in the supplied evidence, its analysis state, and an explicitly recorded suppression flag. Run the two bundled examples with Python; no test server or runtime dependency is needed.

Evidence-gap totals remain visible when a row has an observed change but some fields are unavailable. JSON reports preserve non-ASCII identifiers even when the terminal cannot display them.

**Discovery description:** Compare VEX import audit snapshots locally. Separate analysis changes from suppression and missing evidence in text or JSON.

**Suggested GitHub topics:** `dependency-track`, `cyclonedx`, `vex`, `devsecops`, `sbom`, `audit`, `python-cli`.

**Before publishing:** verify that the MIT LICENSE is included; verify hosted CI and the quickstart from a fresh checkout, tag the reviewed commit, and publish the release. No hosted release, registry distribution or live compatibility is implied by this file.

# Changelog

## 0.2.2

- Keep text receipts and their change-check exit codes when a strict console or redirected stream cannot encode a project or finding name. Only characters outside the output encoding are escaped; UTF-8 and JSON reports are unchanged.

## 0.2.1

- Label invalid or unreadable compare inputs as before or after while preserving the underlying error. Pair-level mismatch messages, reports and exit codes are unchanged.

## 0.2.0

- Add separate CI checks for observed analysis state changes and suppression flag changes. Findings added, removed or missing evidence do not count as field transitions. Report output and existing exit-code flags are unchanged.

## 0.1.1

- Keep the Python 3.9 compatibility check on Ubuntu 22.04, where setup-python can install 3.9.25. Continue to test Python 3.12 and 3.13 on ubuntu-latest.

## 0.1.0 — initial release candidate

- Reject affected component entries with nonempty version scopes the receipt schema cannot represent. Omitted and empty scopes remain supported; malformed ones are diagnosed.
- Read BOM-marked UTF-16 LE and BE JSON in addition to UTF-8. Parsing still rejects duplicate fields and invalid documents.

- Compare presence, analysis state and observed suppression separately; provide text and machine-readable JSON receipts.
- Normalize saved Dependency-Track CycloneDX project JSON without inventing suppression or assuming complete coverage.
- Ship synthetic fixtures and opt-in change/coverage exit codes. No service connection or runtime package dependencies.
- Expose incomplete evidence separately from change totals, including rows with a known state change but a missing suppression observation.
- Preserve Unicode identifiers in JSON when output is redirected through a non-UTF-8 console.

See README for the documented adapter scope. Verified locally with synthetic inputs; not certified against a live Dependency-Track deployment.

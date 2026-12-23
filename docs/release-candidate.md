# VEX Import Receipt 0.1.0 · local release candidate

Did the recorded analysis change, or did a finding just become hidden?

Compare presence, state and suppression independently, without treating an unknown value as false. No live Dependency-Track access.

## Included in this candidate

- Reject affected component entries with nonempty version scopes the receipt schema cannot represent. Omitted and empty scopes remain supported; malformed ones are diagnosed.
- Read BOM-marked UTF-16 LE and BE JSON in addition to UTF-8. Parsing still rejects duplicate fields and invalid documents.

The older features and fixes from the saved source package are included; see the [changelog](../CHANGELOG.md). The two maintenance behaviors above were reimplemented against that package. This is not a byte-identical reconstruction of earlier unpublished commits.

[Run two synthetic cases](walkthrough.md) · [Compatibility and input contract](observations.md) · [MIT license](../LICENSE)

No GitHub tag, release or registry upload was created by this build. The version here denotes the first publication candidate, not a previous public release.

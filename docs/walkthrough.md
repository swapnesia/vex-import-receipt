# Did suppression change, or is the evidence missing?

Follow beta@1 through two versions of a synthetic after snapshot. Its analysis state stays the same. Predict the result when the suppression flag is known, then when it is missing.

From the repository root, use Python 3.9+. No install, account or live service needed.

Both examples use the shipped synthetic fixtures. On Windows, use `py -3` if `python` is unavailable; on Unix, `python3` also works.

## 1. Flag recorded

The after capture records suppressed: true.

```sh
python -m vex_receipt compare examples/before.json examples/after.json --require-known
```

<details><summary>Reveal the result</summary>

For beta, the state did not change. The observed suppression flag did. Requiring known evidence succeeds; it is not a gate against changes.

```text
VEX import receipt | demo-project | review-017
changed: 2 | unchanged: 0 | added: 0 | removed: 0 | unknown: 0

[changed] alpha@1 / DEMO / TEST-01
  presence:   observed -> observed
  state:      in_triage -> not_affected (changed)
  suppressed: false -> true (changed)

[changed] beta@1 / DEMO / TEST-02
  presence:   observed -> observed
  state:      not_affected -> not_affected (unchanged)
  suppressed: false -> true (changed)
```

Exit code: **0**.

</details>

## 2. Flag unrecorded

Only beta’s after flag is null.

```sh
python -m vex_receipt compare examples/before.json examples/after-unrecorded.json --require-known
```

<details><summary>Reveal the result</summary>

Beta's suppression is unknown, not unchanged. Alpha still has a confirmed change. Exit 3 is the intended missing-evidence signal from --require-known.

```text
VEX import receipt | demo-project | review-017
changed: 1 | unchanged: 0 | added: 0 | removed: 0 | unknown: 1
Evidence gaps (rows; may overlap): presence: 0 | state: 0 | suppressed: 1

[changed] alpha@1 / DEMO / TEST-01
  presence:   observed -> observed
  state:      in_triage -> not_affected (changed)
  suppressed: false -> true (changed)

[unknown] beta@1 / DEMO / TEST-02
  presence:   observed -> observed
  state:      not_affected -> not_affected (unchanged)
  suppressed: false -> ? (unknown)
```

Exit code: **3**.

</details>

## What this does not prove

These are recorded observations, not proof that the import caused a change. A missing suppression value is not false.

## Try it on your own evidence

Keep presence, analysis state and explicit suppression as separate fields in your local exports. Use --require-known when a review requires complete comparison evidence.

[View the first input](../examples/before.json) · [Full CLI instructions](../README.md)

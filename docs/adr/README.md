# Architecture Decision Records

Decisions about ganita — what we chose, the context, and the consequences we accept. Use these when a future reader would reasonably ask *"why did we do it this way?"*

## Conventions

- **Filename**: `NNNN-kebab-case-title.md`, zero-padded to four digits. Never renumber.
- **One decision per ADR.** If a decision supersedes a prior one, add a new ADR and set the old one's status to `Superseded by NNNN`.
- **Status lifecycle**: `Proposed` → `Accepted` → (optionally) `Superseded` or `Deprecated`.
- Use [`template.md`](template.md) as the starting point.

## ADR vs. architecture note vs. guide

| Kind | Lives in | Answers |
|---|---|---|
| ADR | `docs/adr/` | *Why did we choose X over Y?* |
| Architecture note | `docs/architecture/` | *What non-obvious constraint is true about the code?* |
| Guide | `docs/guides/` | *How do I do X?* |

## Index

| ADR | Title | Status |
|---|---|---|
| [0001](0001-failure-vocabulary.md) | One failure vocabulary across the matrix and linalg surface | Accepted (amended 1.2.12, 1.3.0, 1.3.1, 1.4.0, 1.4.1, 1.5.0, 1.5.3, 1.6.0) |
| [0002](0002-element-cap-is-policy.md) | `GANITA_MAT_MAX_ELEMS` is a policy limit, kept below the allocator's | Accepted (amended 1.3.1) |
| [0003](0003-tan-uses-stdlib-rem-pio2.md) | `ganita_f64_tan` reduces through stdlib math's private `_f64_rem_pio2` | Accepted |
| [0004](0004-non-finite-input.md) | NaN and infinite input: refuse where a function judges the matrix, propagate where it carries values | Accepted (QR gap closed 1.3.0; amended 1.3.1, 1.4.1, 1.5.2; last exceptions closed 1.4.0) |
| [0005](0005-svd-is-jacobi-on-a-pivoted-qr.md) | The SVD is one-sided Jacobi on a column- and row-pivoted QR | Accepted |
| [0006](0006-correctly-rounded-tier-is-opt-in.md) | The correctly rounded tier is opt-in `_cr` names, vendored from sibling tags | Accepted (amended 1.3.1, 1.5.1, 1.5.2, 1.6.0, 1.6.1) |
| [0007](0007-tanh-fast-is-opt-in.md) | A fast tanh is a separate opt-in name; `ganita_f64_tanh` keeps its bits | Accepted (amended 1.3.1, 1.6.0) |
| [0008](0008-hot-loops-walk-pointers.md) | Hot loops walk pointers after the shape checks, in the accessors' order | Accepted |
| [0009](0009-exact-sums-are-fixed-width-integers.md) | An exact running sum is a fixed-width whole number, not an expansion | Accepted |
| [0010](0010-the-steps-below-the-rounding-have-names.md) | The steps below the rounding have public names, and promise a bound, not bits | Accepted |

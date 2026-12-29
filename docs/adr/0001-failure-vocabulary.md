# ADR 0001 — One failure vocabulary across the matrix and linalg surface

**Status**: Accepted (amended at 1.2.12, 1.3.0, 1.3.1, 1.4.0, 1.4.1, 1.5.0, 1.5.3 and 1.6.0, see the end)
**Date**: 2026-09-07
**Version**: 1.2.3

## Context

By 1.2.2 ganita had accumulated failure returns one function at a time. `mat_new`
returned null. `lu` returned 0 for singular. `cholesky` returned 0 for
not-positive-definite. `eigen_sym` returned -1 for max-iterations, and 1.2.2 added
-2 there for allocation failure. `det` returned 0.0 for singular and, as of 1.2.2,
NaN for allocation failure. Nothing said any of this in one place, so each function
had to be read individually to find out how it fails.

The P(-1) sweep then added a second *kind* of failure — the contract violation.
Twenty functions gained shape, range and null preconditions, and every one needed
a way to say "your argument was wrong" that a caller could tell apart from "I ran
out of memory" and from a real answer about the matrix.

Without a rule, that would have been twenty more local decisions.

## Decision

One vocabulary, stated once at the top of `src/linalg.cyr`:

| The function returns | Success | Failure |
|---|---|---|
| a matrix or a flat array | the pointer | `0` |
| a status | `0` or a positive count | **negative**: `-1` allocation · `-2` contract violation · `-3` non-convergence |
| an f64 | the value | **NaN** |

A caller that only wants "did it work" tests `< 0` on every status function and
`== 0` on every constructor.

Two consequences worth stating explicitly:

**f64-returning functions must use NaN, not a sentinel value.** `det` already
returns `0.0` to mean *singular* and `condition` returns `-1.0` to mean *singular*.
Both are real answers about the matrix. Overloading either to also mean "the run
failed" would report a perfectly invertible matrix as singular — a wrong answer
dressed as a right one.

**`ganita_mat_lu` is the one exception** (one of four — see the 1.2.12 and 1.3.0 amendments). Its successful returns are the
permutation sign `+1` and `-1`, so it has no negative to spend. It folds a
contract violation into its existing `0` ("cannot decompose"), which is what a
caller already tests for.

`eigen_sym`'s non-convergence code moved from `-1` to `-3` to fit. That is a
consumer-visible change, and it is safe to make now because the `-2` allocation
code was itself only three days old (1.2.2), the existing idiom in both the test
suite and the internal callers is `>= 0` rather than a specific code, and ganita's
only downstream consumer takes it through the `dist/` fold, which had not yet been
refolded.

## Alternatives considered

**A Result/Option type.** cyrius has `Result` and `Tagged` in stdlib. Rejected:
ganita's whole surface is untyped i64 by convention, matching the stdlib modules it
was carved from and the fold target it must remain byte-compatible with. Changing
the return representation of 40 public functions is a different project from
hardening them, and it would break every existing consumer at once.

**A single `ganita_errno` global.** Rejected: it is not thread-safe, and stdlib has
`thread.cyr`. It also separates the error from the call that produced it, which is
exactly the property that made the original defects hard to see.

**Distinct positive error codes.** Rejected: several of these functions return a
meaningful count (`rank`, `eigen_sym`'s rotations), so positive values are taken.

  ## Consequences

  - Callers get one rule instead of forty.
  - `< 0` is a valid universal failure test on status functions — `lu`, `cholesky`,
  `gaussian_elim` and `inv_into` excepted (they fail with `0`; see the amendments), and each
  exception is documented at its function.
  - Adding a new failure kind means adding `-4`, not inventing a local convention.
  - NaN-returning failures require callers to test with a NaN predicate rather than
  `==`, because NaN compares false against everything including itself. That is a
  real cost, and it is the reason `_linalg_is_nan` is now a shared helper rather
  than something each caller reinvents.

## Amendment — 1.2.12 (2026-10-04)

Three corrections, found by the 1.2.12 non-finite audit and the SVD filing. The decision above
stands; these make the code and this record agree with it.

**Three exceptions, not one.** `ganita_mat_cholesky` and `ganita_mat_gaussian_elim` return `1` on
success and `0` on any failure. They predate the vocabulary, and this ADR missed them, so a caller
following the universal `< 0` test read every refusal of theirs as success. They **stay 1/0**. A
caller's `== 0` test keeps working, while moving them to negative codes would turn every existing
`if (ganita_mat_cholesky(...) == 0)` into a test that never fires. The rule is now: `< 0` on every
status function except `lu`, `cholesky` and `gaussian_elim`, and `== 0` on those three. The module
header of `src/linalg.cyr` says the same.

**The SVD family follows the vocabulary.**
- Through 1.2.11 `ganita_mat_svd` folded non-convergence into `-1`, the allocation code, contrary
  to this ADR. It is now `-3`
  ([`2026-10-03-mat-svd-no-convergence-on-tiny-columns`](../development/issues/archived/2026-10-03-mat-svd-no-convergence-on-tiny-columns.md),
  [ADR 0005](0005-svd-is-jacobi-on-a-pivoted-qr.md)).
- `ganita_mat_rank` passes the SVD's status through (`-2`, `-3`), where it mapped every failure to
  `-1`. `condition` maps every SVD failure to NaN and `pseudo_inv` to null, as before.
- `ganita_mat_eigen_sym` returned `-2` when its working copy could not be allocated, against its
  own doc and this ADR. It is now `-1`.

**A NaN or infinite input is a contract violation**, `-2` in a status function and each function's
own failure shape elsewhere, in every function that judges a matrix. Where that line falls, and
why the carriers propagate instead, is [ADR 0004](0004-non-finite-input.md).

## Amendment — 1.3.0 (2026-12-07)

**Four exceptions.** `ganita_mat_inv_into(m, out, scratch)` (1.3.0) returns `1` on success and `0`
on any failure, with `out` untouched. It is `ganita_mat_inv` into caller memory, whose failure is
null, so `0` keeps the "no inverse" reading, and its requester asked for `1 / 0`
([`2026-11-11-mat-inv-allocates-per-call`](../development/issues/archived/2026-11-11-mat-inv-allocates-per-call.md)).
The rule is now: `< 0` on every status function except `lu`, `cholesky`, `gaussian_elim` and
`inv_into`, and `== 0` on those four.

**`-1` only where memory is taken.** `ganita_mat_lu_solve` and `ganita_mat_cholesky_solve` allocated
their forward-substitution vector per call, and so could return `-1`. From 1.3.0 they solve in
`out_x` and take no memory, so `-1` is no longer returned; `-2` is unchanged. A caller testing `< 0`
or `!= 0` is unaffected.

## Amendment — 1.3.1 (2026-12-07)

Found by the [1.3.1 audit](../audit/2026-12-07-v1.3.1-audit.md). The vocabulary stands; these
record what its codes now cover.

**More contract violations, each in the function's own failure shape.** A mis-shaped out-param
(`lu`, `cholesky`: `0`, before anything is written); overlapping out-params (`qr`, `svd`,
`eigen_sym`: `-2`; `lu`, `inv_into`, `cholesky`: `0`); a `LINALG_EPS` outside its valid range
([ADR 0004](0004-non-finite-input.md)); an infinite `rank` tolerance (`-2`); a `submatrix` window
whose extent wraps i64 (null); and the null arguments that were still dereferenced.
`ganita_mat_print` now returns `0`, or `-2` for a null `m` with nothing printed (and from 1.5.3 a
failed write's errno: the last amendment); `frobenius`,
`max_norm` and `dot` (n > 0) return NaN; `from` returns null; `set_row` and `set_col` return `-2`
for a null `data`. The raw accessors `rows`, `cols`, `get` and `set` stay unchecked by design
(SECURITY.md).

**`least_squares`' `-2`** also means the design is rank-deficient, or numerically so at
`LINALG_EPS` (full column rank is now a documented precondition; `pseudo_inv` gives the
minimum-norm solution), or that its back substitution overflows with no move left (at
x' = x·2^-64; for A below 2^-900, back at b's own scale): a component above about 2^1088 always
does, and a product or partial sum can for a representable x when R is strongly graded. On `-2`,
`out_x` is not written. Through 1.3.0 both cases returned `0` with a NaN, an infinite or a wrong x.

**`gaussian_elim`'s `0`** also means an elimination, b's column after its move, or a back
substitution that overflows even with the 2^64 of room: growth 2^64 past the first overflow, y =
L^-1·P·b past about 2^1088, or a component, product or partial sum past about 2^1088 (a component
above it always; a strongly graded U with x representable too, which `lu` factors); and a pivot that
the move rounds to 0 (singular, as `lu`). A step that would overflow only in the caller's scale is
not a failure: it moves to the working scale and the elimination goes on.

**`det`.**
- NaN also when the elimination overflows even in the working scale, the case `lu` refuses with `0`.
  `0.0` also when the move into the working scale rounds a pivot to 0, which `lu` calls singular.
- `0.0` does not mean only "singular" (it never did; 1.3.1 documents it). A nonsingular matrix
  whose determinant underflows to zero returns `0.0` too (the smallest positive double is 2^-1074;
  1e-20·I_17 is one, though `lu` factors it with sign 1), and one whose determinant is above
  DBL_MAX returns ±∞. `0.0` is still an answer, never a failure, but whether A is singular is for
  `lu`'s sign, or `condition`, to say.
- `ganita_mat_det_into(m, scratch)` (1.3.1), `det` into held scratch with no allocation, returns
  what `det` returns, and NaN also for a null scratch or one that overlaps `m`. A refusal of bad
  input writes nothing to the scratch; an elimination that overflows even in the working scale has
  already used it.

**`inv`'s null and `inv_into`'s `0`** also mean that, after the move into the working scale, a
column of the inverse overflows even in A's own scale (an entry above DBL_MAX, or a product past
about 2^1088): the one case where their verdict and `lu`'s part. Nothing is written, in place too.

**Fewer refusals.** `rank`, `condition` and `pseudo_inv` take a wide A from 1.3.1, through A^T,
so a wide input is no longer their `-2`, NaN and null; `svd`, whose out-params are shaped for
m ≥ n, still refuses one with `-2`.

**One failure NaN.** The NaN these functions create as their failure value (`trace`, `det`,
`det_into`, `condition`, `frobenius`, `max_norm`, `dot`) is `0x7FF8000000000000` on every target.
Through 1.3.0 `trace`, `det` and `condition` made it with `f64_div(0, 0)`, whose sign is the
target's: `0xFFF8000000000000` on x86_64, `0x7FF8000000000000` on aarch64 (`det_into` is new, and
`frobenius`, `max_norm` and `dot` dereferenced a null). A NaN that arithmetic makes from the
caller's values (a NaN entry carried through, inf − inf) is still the target's, so the
NaN-predicate test above is still how a caller tests.

## Amendment — 1.4.0 (2026-12-07)

The vocabulary stands. Two codes gain a range meaning, found during the call rather than before
it, so these are the cases where a failure comes after output was written.

**`lu_solve` and `cholesky_solve`'s `-2`** also means the solution is past the watch's room: a
component past about 2^3072, which their watched substitutions (roadmap G-9,
[ADR 0004](0004-non-finite-input.md)'s 1.4.0 entry) cannot hold in 32 levels of 2^64. It is found
during the solve, so `out_x` holds no solution then (and `b` neither, when `out_x` is `b`). Every
other `-2` is decided before anything is written, as before. Through 1.3.2 such a solve returned
`0` with ±inf or NaN components.

**`inv`'s null and `inv_into`'s `0`** also mean that a column of an unmoved factor's inverse is
past the watch's room (roadmap G-10). The columns are solved in order and the refusal comes at the
first such column, after the earlier ones were written: `inv_into`'s `out` (in place, `m`) is then
partly written, and `inv` has allocated its result. The moved factor's refusal (1.3.1) still
checks every column first and writes nothing. Through 1.3.2 the unmoved inverse returned `1` with
±inf or NaN entries.

## Amendment — 1.4.1 (2026-12-07)

The vocabulary stands; two range codes now mean less.

**`gaussian_elim`'s `0` and `least_squares`' `-2` for range** mean a component past about 2^3072:
their back substitutions run through lu_solve's watched pass (roadmap G-18), with its 32 levels of
2^64. Through 1.4.0 they had one move (gaussian_elim) or three (least_squares), and refused a
component past about 2^1088, and a product or partial sum of a strongly graded U or R with x
representable; those systems now solve, a component above DBL_MAX as ±inf. gaussian_elim's other
range `0`s stand: an elimination that overflows even in the working scale, and b's column
overflowing again after its move. As before, `least_squares` writes nothing to `out_x` on `-2`,
and `gaussian_elim`'s b column is unspecified on a range `0`.

## Amendment — 1.5.0 (2026-12-07)

Roadmap G-8 adds an allocation-free `_into` form for every linalg function that took working
memory, and for `mul`. The vocabulary stands, and they follow it:

- **Each `_into` form returns what its allocating twin returns, never `-1`.** `eigen_sym_into`,
  `svd_into`, `singular_values_into`, `rank_into`, `qr_into` and `least_squares_into` are status
  functions (`-2`, `-3` where the twin has it); `condition_into` returns the value or
  `_GANITA_MAT_QNAN`. Each also refuses a null `scratch`, or one that overlaps an input or an
  out-param, in that same shape (`-2`, or NaN), before writing anything.
- **`mul_into` and `pseudo_inv_into` are status functions** where their twins return a matrix or
  null: `0` on success, `-2` for a contract violation (null argument, mismatched or mis-shaped
  operands, an overlap, and for `pseudo_inv_into` an invalid `LINALG_EPS` or a non-finite entry),
  and `pseudo_inv_into`'s `-3` for an SVD that does not converge. A status says which failure it
  was, where `pseudo_inv`'s null also stood for an allocation failure. So `< 0` is the failure
  test for both; `inv_into` (`1` / `0`, 1.3.0) stays the one `_into` exception.
- **The `_scratch_bytes` functions return `0` for a shape no call can have** (a dimension <= 0,
  an element count past `GANITA_MAT_MAX_ELEMS`, `least_squares`' m < n, a `want_uv` other than
  0 or 1), as `inv_scratch_bytes` does: a size, never a status, and `0` is never a valid one.

## Amendment — 1.5.3 (2026-12-25)

**`ganita_mat_print` answers the failed write's errno.** It is the one function here that asks the
operating system for something, and through 1.5.2 it dropped the answer: a matrix printed to a full
disk or a closed stdout returned `0`, success. It now returns the negative errno of the first
`write(2)` that failed (`-28` on a full disk, `-9` on a closed stdout, `-11`, on macOS `-35`, when a
non-blocking one takes no more; `-1` for any failure on agnos, whose kernel gives no reason), and
writes nothing after it.

- **`< 0` stays the failure test**, and `0` stays success: all of the text went out.
- **`-2` stays the null matrix**, a contract violation as everywhere. `write(2)` has no such error of
  its own (it is `ENOENT`, a name that is not found).
- **Every other negative of this function is the system's code, not this vocabulary's**: its `-1` is
  not an allocation failure, for it takes no memory, and its `-3` is not non-convergence.
- The errno, not one code for "not written", because cyrius's own print helpers answer it since
  6.8.3, so one test serves both, and because the caller can act on the difference.

## Amendment — 1.6.0 (2026-12-29)

**The exact running sums follow it** ([ADR 0009](0009-exact-sums-are-fixed-width-integers.md)). What
writes to a sum is a status function: `0`, or `-2` for an infinity, a NaN or a null sum, with nothing
changed. It never returns `-1` or `-3`.

- **A comparison (`_cmp`) returns `-1`, `0` or `1` as an answer**, so `< 0` is not its failure test: `-2`
  is, for a NaN or a null sum. `-1` there is "less", not an allocation failure. The common question, "is x
  reached", is `>= 0`, which no failure passes.
- **A null sum reads as a NaN**, `0x7FF8000000000000`, or the pattern `0x7FC00000` in binary32.

**`ganita_mat_is_symmetric` is a `bool`** (and its alias). It answers what it did, `true` and `false`
reading as the integers `1` and `0`, so no caller's test changes; a caller may now bind it to a `bool`.
A failure is still `false`.

# ganita examples

Runnable programs, one topic each. Every one is a real Cyrius program against the real
API, and every one **checks the results it prints**: a wrong value prints a `FAIL` line
and the program exits 1. CI builds them all with `--no-deps` and runs them on each push
(zero compiler warnings, exit 0), so an example that stopped being true fails the gate
rather than quietly becoming a lie.

They are a tour of the main contracts, not a reference: many functions appear in none of
them. Each function's doc comment in `src/` is its reference.

Build and run any of them from the repo root:

```sh
cyrius build docs/examples/01-matrix-basics.cyr /tmp/ex01 && /tmp/ex01
```

| | File | Covers |
|---|---|---|
| 01 | [`01-matrix-basics.cyr`](01-matrix-basics.cyr) | construction, the CWE-190 dimension guard, element access, arithmetic, norms, rows/cols/submatrix |
| 02 | [`02-solving-systems.cyr`](02-solving-systems.cyr) | LU · Cholesky · Gaussian elimination on one system, cross-checked; determinant and inverse; what each route does with a singular matrix |
| 03 | [`03-least-squares.cyr`](03-least-squares.cyr) | over-determined fits, consistent and inconsistent; a rank-deficient design refused (`-2`, 1.3.1) and solved by the pseudo-inverse instead; polynomial fitting at 1,000 / 5,793 / 20,000 samples |
| 04 | [`04-decompositions.cyr`](04-decompositions.cyr) | QR, symmetric eigendecomposition, SVD, rank, condition number, pseudo-inverse — all checked as *properties* |
| 05 | [`05-f32-tier.cyr`](05-f32-tier.cyr) | the single-precision bit-pattern contract, one rounding per call, the sign-magnitude trap, half-to-even rounding, lerp's three roundings |
| 06 | [`06-correctly-rounded-and-allocation-free.cyr`](06-correctly-rounded-and-allocation-free.cyr) | the correctly rounded `_cr` tier in f64 and f32, called untyped and typed; exact `fmod`; `tanh_fast`; `inv_into` with held scratch and in-place `lu_solve`, and (1.5.0) `eigen_sym_into` and `mul_into`, with the heap measured |
| 07 | [`07-exact-running-sums.cyr`](07-exact-running-sums.cyr) | a clock, a blend and a distance kept in exact sums (1.6.0), beside the plain f64 and f32 loops that drift; comparing the sum and not what it reads as |
| 08 | [`08-a-formula-rounded-once.cyr`](08-a-formula-rounded-once.cyr) | a number in two and in three f64s (1.6.1): what a product loses, e^(ln 10) there and back, and a normal number that is rounded once, beside the same formula made of `_cr` functions |

## Three things every example does, that your code should too

**Carry your own includes.** Each example names every file it uses: the stdlib leaves,
then the ganita modules it needs, in `cyrius.cyml`'s `[lib].modules` order — matrix,
linalg, math_advanced, math_f32, exact_sum, crmath_data, crmath, crmath_api, crmath_wide, and
`_compat` last for the deprecated aliases. The compiler is single pass, so a module follows the ones it
calls: linalg calls into matrix, and math_f32 widens onto math_advanced. crmath_data,
crmath and crmath_api are the correctly rounded tier; they need nothing else in ganita and no
stdlib leaf, and only the `_cr` names, `tanh_fast` and crmath_wide need them. crmath_wide
needs exact_sum too. A complete list matters
because inside this repo `cyrius build` also prepends `cyrius.cyml`'s `[deps].stdlib`,
even to a file with includes of its own, which hides a missing stdlib include until the
file is built somewhere else. `cyrius build --no-deps` compiles with the file's own list
alone, and every example builds that way.

**Check every constructor.** `ganita_mat_new` returns **0** for a non-positive
dimension, for an element count past `GANITA_MAT_MAX_ELEMS`, and for an allocation
failure — it does not abort. So does every function that builds a matrix for you.
ganita 1.2.2 fixed a SIGSEGV that existed only because one *internal* caller skipped
this check, on a caller's matrix that was 0.05 % of the cap.

**Read the failure return, not just the value.** Each function reports failure in its
own vocabulary, and the ones that already used a sentinel for a real answer needed a
different one:

| Returns | Success | Failure |
|---|---|---|
| a matrix (`copy`, `inv`, `transpose`, `mul`, `pseudo_inv`, …) | pointer | `0` |
| a flat array (`row`, `col`) | pointer | `0` |
| a status (`qr`, `least_squares`) | `0` | `-1` allocation · `-2` contract violation; for `least_squares` also a rank-deficient design or a solution beyond the range (1.3.1) |
| a status that takes no memory (`lu_solve`, `cholesky_solve`, 1.3.0) | `0` | `-2` contract violation |
| `svd`, `singular_values` (1.3.1) | `0` | `-1` allocation · `-2` contract · `-3` no convergence (1.2.12; no finite input is known to reach it) |
| `eigen_sym` | rotation count ≥ 0 | `-1` allocation · `-2` contract · `-3` max iterations |
| `rank` | count ≥ 0 | `-1` allocation · `-2` contract · `-3` the SVD's, passed through (1.2.12) |
| `det`, `det_into` (1.3.1) | the determinant, `0.0` if singular (an underflowed one can be `0.0` too) | **NaN** |
| `condition` | the ratio, `-1.0` if singular | **NaN** |
| `trace`; `frobenius`, `max_norm`, `dot` (1.3.1) | the value | **NaN** for a null matrix (`trace`: or a non-square one; `dot`: a null array when n > 0) |
| `lu` | permutation sign ±1 | `0` on any failure (singular, a bad shape, a NaN or infinity) |
| `cholesky` | `1` | `0` on any failure (not positive-definite, …) |
| `gaussian_elim` | `1` | `0` on any failure (singular, …) |
| `inv_into` (1.3.0) | `1` | `0` on any failure (singular, a bad shape, null scratch, …); `out` untouched |

`det` and `condition` return NaN rather than `0.0` / `-1.0` because those two values
are real answers *about the matrix*. Overloading either to also mean "the run failed"
would report a perfectly invertible matrix as singular.

The negative codes are uniform across every status function, so `< 0` is a
universal failure test — see [ADR 0001](../adr/0001-failure-vocabulary.md) — with
**four exceptions that fail with `0`**: `ganita_mat_lu`, whose successful returns
are the permutation signs `+1` and `-1`, leaving no negative to spend, and
`ganita_mat_cholesky`, `ganita_mat_gaussian_elim` and `ganita_mat_inv_into`, which
return `1` on success. Test those four with `== 0`.

**A NaN or an infinity in the input is refused**, in the function's own failure
shape, by every function that judges a matrix (the decompositions, the solvers,
`det`, `rank`, `condition`, `eq`, `is_symmetric`). The ones that only carry values
(`add`, `mul`, `transpose`, `frobenius`, `max_norm`, …) propagate it as IEEE
arithmetic does. See [ADR 0004](../adr/0004-non-finite-input.md).

## Contracts the examples rely on

- **`ganita_mat_get` / `ganita_mat_set` do not bounds-check.** They compute
  `m + 16 + (r*cols + c)*8` and dereference it, because they are the per-element
  accessors a caller's loop calls, where a per-element branch is measurable
  (`linalg.cyr`'s own factor and solve loops walk row pointers instead, as of 1.3.1:
  [ADR 0008](../adr/0008-hot-loops-walk-pointers.md)). If your indices come from
  untrusted input, check them first. See [`SECURITY.md`](../../SECURITY.md).
- **`ganita_mat_qr`'s `out_q` is m × m** by contract, which bounds `m` at roughly 5792
  for anyone who needs Q explicitly. If you only want to *solve*, `ganita_mat_least_squares`
  forms no Q at all and is O(m·n) — example 03 fits 20,000 samples, which was
  impossible at any cap before 1.2.2.
- **`ganita_mat_max_norm` is the infinity norm** — the largest absolute *row sum*, not
  the largest absolute element. The name reads the other way round.
- **`ganita_f32_*` speaks bit patterns**, not f64 values: an f32 is its IEEE-754 single
  pattern in the low 32 bits with the high 32 clear. `f32_to` before you print.
- **The `_cr` tier is typed**: the binary64 functions take `f64` parameters and return an
  `f64` (`sincos` a pair), and the binary32 ones take `f32` parameters and return the
  pattern in an i64. An untyped value crosses that boundary by its bits, so ganita's
  bit-pattern style works (example 06 uses both styles), as long as a binary32 function
  gets an f32's pattern (`f32_from`): an f64's there is read by its low 32 bits. A typed
  `f64` given to a binary32 function is narrowed, and a typed `f32` given to a binary64
  function is widened exactly, from cyrius 6.7.23. Through 6.7.22 that f32 was read by its
  bits, with no warning (`ganita_f64_exp_cr` of a typed f32 0.75 returned 1); `f32_to` it
  first where your code must build on an older toolchain. A bare integer literal keeps its
  integer bits, and the compiler warns about most (6.7.23 on): in an `f32` parameter any
  non-zero one, such as `2` or `0x3F800000`, but not an infinity's or a NaN's pattern; in
  an `f64` one, a non-zero literal below 2^52, but not a binary64 pattern like
  `0x3FF0000000000000`; pass a variable instead. A binary64
  result bound with a plain `var y` is an `f64`: passing it on keeps its bits, but
  arithmetic on it is binary64 (`y + 1` leaves y as it is), so integer work on the
  pattern starts from `load64(&y)`. `ganita_f64_tanh_fast` is untyped; `ganita_f32_tanh_fast`
  is typed like the others from 1.6.0 (it read a typed `f64` by its low 32 bits before).
- **A number in parts is the sum of its parts** (1.6.1), the largest first, each at most half a
  unit in the last place of the one before it. The functions that end in `_dd` and `_td` return it so
  and take it so; the first part alone is the number only to an f64's digits.
  `ganita_f64_sum3_cr` rounds the whole of it. A NaN among the parts means that there is no number,
  and it need not be the first.
- **An exact sum's `_cmp` answers -1, 0 or 1, and -2 for a NaN** (1.6.0), so `< 0` is not its
  failure test: ask `>= 0` for "is it reached". Its other functions return `0`, or `-2` for an
  infinity or a NaN, which changes nothing. A local sum is not zeroed: clear it first.

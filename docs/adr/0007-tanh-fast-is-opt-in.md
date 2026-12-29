# 0007 — A fast tanh is a separate opt-in name; `ganita_f64_tanh` keeps its bits

**Status**: Accepted (amended at 1.3.1 and 1.6.0, see the end; its "`ganita_f64_tanh` keeps its bits" ends with 1.7.0)
**Date**: 2026-12-07
**Version**: 1.3.0

## Context

1.2.11 routed `ganita_f64_tanh` through `_gn_expm1`, a port of fdlibm's `s_expm1.c`, for
2^-26 ≤ |x| ≤ 20. That ended a cancellation worth up to 3.36e7 ulp, and it roughly doubled the cost:
about 92 ns a call where 1.2.4's quotient of two `f64_exp` builtins took 47 ns. attn11 measured the
difference as the largest part of a 25 % generation slowdown, because its GELU calls tanh once per
hidden activation in each direction
([`2026-11-09-tanh-cost-on-gelu-consumers`](../development/issues/archived/2026-11-09-tanh-cost-on-gelu-consumers.md)).
attn11 and rupantara both call `f64_tanh` and must agree bit for bit, so neither can patch it
locally.

Three things were measured before deciding:
- **`_gn_expm1` cannot get cheaper with its bits kept.** The same operations on typed `f64` locals
  took about 10 % longer; the code is latency-bound through memory, and the Horner chain is the
  cost.
- **The correctly rounded tanh is slower, not faster**: ushma's `_us_cr_tanh` (the tier's
  `ganita_f64_tanh_cr`, [ADR 0006](0006-correctly-rounded-tier-is-opt-in.md)) costs about 1.6× the
  1.2.15 tanh.
- **The filing's option 2** (the `f64_exp` builtin for 1 ≤ |x| ≤ 20) gives up cross-target
  identity, because the builtin is x87 on x86_64 and a polyfill on aarch64. It leaves the |x| < 1
  band, where most GELU inputs fall, as slow as before.

## Decision

Add **`ganita_f64_tanh_fast(x)`** and **`ganita_f32_tanh_fast(x)`**, and leave `ganita_f64_tanh`
unchanged. A caller that wants the speed opts in by name.

- |x| < 0.625: Cephes' rational, x + x·z·P(z)/Q(z) with z = x², three and three coefficients.
- 0.625 ≤ |x| ≤ 20: 1 − 2/(e^{2|x|} + 1), with e^{2|x|} from `ganita_f64_exp_cr`. That is the
  tier's correctly rounded exp, plain arithmetic, so the result is the same on every target.
- |x| > 20 (±∞ included): ±1, which is the correctly rounded value there. A NaN comes back as
  itself. The function is odd bit for bit, signed zeros included.
- The f32 form widens, calls the f64 one and narrows.

## Consequences

- **Positive.** The opt-in form is faster everywhere it was measured, and it is also more accurate
  than `ganita_f64_tanh` there. The measured figures are in the function's doc comment and the
  1.3.0 CHANGELOG. Every existing caller's bits are untouched.
- **Negative.** There are two tanh functions with different bits. A consumer pair that must agree,
  such as attn11 and rupantara, has to switch together. The opt-in form is not correctly rounded,
  so its documented error bound is the contract.
- **Neutral.** Because the opt-in form measured more accurate as well as faster, routing
  `ganita_f64_tanh` itself through it is a reasonable later change. It changes every tanh bit for
  every consumer, so it is a separate decision.

## Alternatives considered

- **Route `ganita_f64_tanh` through the new form.** Rejected for 1.3.0: every consumer's tanh bits
  would change without anyone asking for it.
- **The filing's option 2** (the `f64_exp` builtin in 1 ≤ |x| ≤ 20). Rejected: it changes
  `ganita_f64_tanh`'s bits, makes them differ between targets, and leaves the GELU band as slow as
  before.
- **A rational over the whole range.** The Cephes rational is accurate only below 0.625 (1.8 ulp
  just above it, hundreds of ulp by 0.8). A wider fit would need its own Remez work and
  verification, against an exp call that already costs less than `_gn_expm1`.

## Amended at 1.3.1

- **The error bound.** 1.3.0's figures, 0.83 ulp below 0.625, 1.33 on [0.625, 2) and 0.55 above, were
  the maxima of a 2,000,000-argument sample, and the tails exceed them: 1.3448 ulp at
  0x3FE4000000193037. Since the bound is the contract, the doc comment now states first-order error
  bounds, 0.95, 1.35 and 0.57 ulp, with the worst arguments known in each band, and
  `scripts/oracle/gen_crmath_tests.py` stops if any of its tanh_fast rows (those arguments among them)
  is further from tanh than the doc comment says. Every bound is under 1.5 ulp, so tanh_fast is within
  1 ulp of `ganita_f64_tanh_cr` everywhere, by analysis rather than by sample. No bit changed.
- **`ganita_f32_tanh_cr` is built on it.** The binary32 correctly rounded tanh is now
  `ganita_f64_tanh_fast` narrowed (x itself below 2^-27, ±1 from 10), about twice as fast as narrowing
  the correctly rounded binary64 tanh, and identical to it at all 2^32 arguments. The reason:
  RN64(tanh x) stays at least 5 binary64 ulps from every binary32 midpoint on [2^-27, 10) (an
  exhaustive scan; nearest at 0x3AC37DE2), and tanh_fast is within 1 ulp of RN64 there. So tanh_fast's
  bits are no longer free to change: a change must keep it within 4 binary64 ulps of RN64 at binary32
  arguments, and must re-run that exhaustive comparison.
- **Untyped, on purpose.** Both forms keep untyped parameters and results, unlike the typed `_cr`
  functions. Typing the binary64 form would make an untyped caller's `var y = ganita_f64_tanh_fast(x)`
  an f64 binding, so its later arithmetic and comparisons would change meaning. Typing the binary32
  form would change no result for a bit-pattern caller (checked at all 2^32 patterns), but a non-zero
  integer literal passed to it, as ganita's own tests pass two, would then draw a compiler warning (at
  cyrius 6.7.18 any non-zero literal below 2^52 in a typed slot does, nested in another call or not;
  from 6.7.23 an infinity's or a NaN's binary32 pattern in an f32 slot does not),
  which a warnings-as-errors build (ganita's gate among them) rejects. So a typed f64 given to
  `ganita_f32_tanh_fast` is read by its low 32 bits, not narrowed as `ganita_f32_tanh_cr` narrows it.
  The module header's calling convention says what a typed caller must pass. Typing the binary32
  form is left for a later release (G-13 in the [roadmap](../development/roadmap.md)): it would then
  narrow a typed f64, and ganita's own two literal calls would move into variables first.

## Amended at 1.6.0

- **`ganita_f32_tanh_fast` takes `x: f32`** (roadmap G-13). A caller that passes a binary32 pattern or a typed
  f32 gets the bits it got. A typed f64 is narrowed to binary32 first, where through 1.5.3 it was read by its low
  32 bits (0 for 0.75, whose tanh came out as +0). An integer literal in the call now draws a compiler warning,
  unless it is 0 or the pattern of an infinity or a NaN: pass a variable. The binary64 form stays untyped, for the
  reason above.
- **`ganita_f64_tanh` becomes this function in 1.7.0** (roadmap G-7). The *Neutral* consequence above left it as a
  separate decision; the maintainer took it on 2026-12-29, and 1.6.0's CHANGELOG announces it one release line ahead,
  because it changes bits that consumers may pin. The reasons are the ones measured: it is more accurate and faster at
  once, so keeping the old bits served only whoever had pinned them. What it does, against `ganita_f64_tanh_cr` at a
  million arguments a band:

  | \|x\| | results that change | tanh not correctly rounded | tanh_fast not correctly rounded |
  |---|---|---|---|
  | [0.001, 0.625) | 43 % | 43 %, up to 2 ulp | 3 %, 1 ulp |
  | [0.625, 2) | 15 % | 19 %, up to 2 ulp | 13 %, 1 ulp |
  | [2, 20) | under 0.1 % | under 0.1 %, 1 ulp | under 0.1 %, 1 ulp |

  Over GELU's [-3, 3] it takes 0.55 of the time. `ganita_f64_tanh_fast` stays, under its own name and with its bits, so
  a consumer can move before 1.7.0. `ganita_f32_tanh` is not expected to move: it equals `ganita_f32_tanh_cr`, as this
  function narrowed does at all 2^32 arguments, at each of the 35,067,132 compared. One cost comes with it:
  `src/math_advanced.cyr`, which needs only stdlib today, will need the correctly rounded tier's files for its tanh.

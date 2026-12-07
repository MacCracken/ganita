# 0007 — A fast tanh is a separate opt-in name; `ganita_f64_tanh` keeps its bits

**Status**: Accepted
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

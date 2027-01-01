# 0010 — The steps below the rounding have public names, and promise a bound, not bits

**Status**: Accepted
**Date**: 2027-01-01
**Version**: 1.6.1

## Context

Each `_cr` function rounds once, and right. A formula made of several of them rounds several times: a standard
normal number, √(−2 ln u) · cos 2πv, comes out up to 3 ulp off. Whoever holds every result to 1 ulp has to
work a formula out in more digits than an f64 has, and round at its end.

The correctly rounded tier does just that inside ([ADR 0006](0006-correctly-rounded-tier-is-opt-in.md)). joshua
asked for public names
([`2027-01-01-the-wide-steps-have-no-public-names`](../development/issues/archived/2027-01-01-the-wide-steps-have-no-public-names.md)),
because three libraries call the private ones, which a release may rename.

The kernels were written for the arguments that their own callers give them. Outside those some answer wrongly and
say nothing: `_gcr_ln_core` gives a number for the logarithm of 0, `_gcr_expm1_td` is wrong below −708.4, and
`_gcr_sc_eval` reads past its table for an angle beyond 0.787.

## Decision

**21 names in `src/crmath_wide.cyr`, over the vendored kernels, which do not change.**

| Group | Names |
|---|---|
| Without error | `ganita_f64_two_sum`, `ganita_f64_fast_two_sum`, `ganita_f64_two_prod`, `ganita_f64_sum3_cr`, `ganita_f64_sum2_odd` |
| Three f64s | `ganita_td_norm`, `_add`, `_add_f64`, `_mul`, `_mul_f64`, `_div`, `_sqrt` |
| Before the rounding, two parts | `ganita_f64_ln_dd`, `_exp_dd`, `_sin_dd`, `_cos_dd` |
| Before the rounding, three parts | `ganita_f64_ln_td`, `_log2_td`, `_exp_td`, `_expm1_td`, `_sincos_td` |

- **What is promised**: an error bound over a named range of arguments, the special values, and the same bits on
  every target, a NaN's sign and payload apart. Each stands in the function's comment.
- **What is not**: the bits from one release to the next. With them a better kernel could never come in. A release
  that moves them says so in its CHANGELOG. What `ganita_f64_sum3_cr` gives is correctly rounded and never moves.
- **A kernel that is right everywhere gets a thin name; one that is not gets a guard**: for a zero, an infinity and a
  NaN, for an argument past the kernel's range, and for a second part that is none. A guard that was missing would be
  a wrong number in silence, so each has a row in the suite.
- **`scripts/oracle/wide_verify.py` reads the bounds from the comments** and holds every function to them, against
  whole numbers of any length and MPFR. Text and test cannot part.
- **Numbers in parts are values**, two or three f64s from a call, as `ganita_f64_sincos_cr` gives two. Three is the
  most that the language returns, so the sine and the cosine in three parts go to six words of the caller's.
- **The argument of exp, sin and cos comes in parts too**, for a formula's argument seldom is one f64. ln takes
  one: ln(x0 + x1) is ln x0 + x1/x0.
- **Three parts that no longer are a number have a NaN among them**, not always in the first place. A test for that in
  each step would cost every caller; `ganita_f64_sum3_cr` of the three is a NaN in every case.
- **From |x0| = 2^42 on sin and cos take no second part.** It could hold whole turns there.
- **A bad argument of `ganita_f64_sincos_td` is a null `out`**, −2 ([ADR 0001](0001-failure-vocabulary.md)). Nothing
  allocates.

## Consequences

- **Positive.** A formula of logarithms, roots, exponentials and angles can be the nearest f64 with public names
  alone: of 1,000,000 normal numbers every one is. In two parts it takes a sixth more instructions than the same
  formula made of `_cr` functions, and about the same time. Three parts take about 50 to 80 times as long as two for a
  logarithm or an exponential, and 20 to 30 times for the sine and the cosine, which come from one call.
- **Positive.** The private names stay for now, so the three libraries move when they like.
- **Negative.** A caller has to know what a number in parts is. The module's head says it, and example 08 shows it.
- **Negative.** A sibling's new tag now has a public promise to keep: `wide_verify.py` has to pass on it
  (ADR 0006's 1.6.1 amendment).
- **Neutral.** tan, asin, acos, atan, atan2, log1p, log10 and tanh have the same kind of kernel inside. They get a
  name when somebody needs one.

## Alternatives considered

- **Naming the kernels as they are.** Nine of the 21 are that. For the others it would have made their traps public.
- **A struct for a number in parts.** A caller's formula would load and store each part; as values they stay in
  registers. A struct can be added over these names later, not the other way round.
- **A promise of the bits for all time.** See above.
- **The bound as a third value**, as the fast kernels give it. It serves a rounding test, which a caller has no use
  for: with three parts he rounds.
- **Arbitrary precision.** Out of scope (the roadmap). These are steps with a fixed number of f64s, not a number type.

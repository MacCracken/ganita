# `ganita_f64_hypot`, `ganita_f64_pow`, `ganita_f64_atan2` and the stdlib's exp, sin and cos are not correctly rounded: a correctly rounded tier for ganita, seeded from impetus's `crmath`

**Status:** ✅ **RESOLVED in 1.3.0** as an opt-in tier ([ADR 0006](../../../adr/0006-correctly-rounded-tier-is-opt-in.md)).
Repro 48 → 0, switched to the tier. The functions it names keep their bits and still miss all 48 rows; the repro
counts them on a line of their own.
- **Functions.** `ganita_f64_<f>_cr` and `ganita_f32_<f>_cr` for exp, expm1, ln, log1p, log2, log10, sin, cos,
  sincos, tan, acos, asin, atan2, hypot, pow and tanh: every function asked for below.
- **Sources.** Vendored by `scripts/vendor_crmath.py` from the siblings' git tags, never typed:
  - kimiya 2.0.1: exp, expm1, ln, log10, pow, sin, cos, sincos, atan2, acos;
  - pramana 2.0.1: log1p, tan, log2;
  - ushma 2.0.0: tanh;
  - impetus 2.0.0: hypot;
  - sharira 2.1.1 and jantu 2.0.1: the binary32 narrowing and tie-break.
- **Verification**, on top of the siblings' own sweeps:
  - `scripts/oracle/cr_verify.py` against MPFR 4.2.2: about 250,000 arguments per binary64 function plus about
    20,000 with the accurate path forced, and 112,000–121,000 per binary32 function. 0 mismatches, with bits and
    fast-path flags identical on x86_64 and aarch64.
  - An exhaustive 2^32 midpoint scan for the twelve one-argument binary32 functions (corrected at 1.3.1: this line
    said eleven, and 1.3.0's scan covered twelve): exp, expm1, log2 and tanh have no midpoint; the others' midpoints
    are tie-broken, and each is checked against MPFR.
  - 7,751 assertions in `tests/crmath.tcyr` (corrected at 1.3.1: this line said 7,471, and 1.3.0's suite ran 7,751).
- **Costs** (x86_64, pinned, binary64 / binary32 ns):
  - exp 49 / 59, expm1 52 / 52, ln 58 / 70, log1p 94 / 107, log2 117 / 113, log10 75 / 88;
  - sin 92 / 100, cos 94 / 105, sincos 127 / 143, tan 189 / 195, acos 149 / 164;
  - atan2 122 / 129, hypot 173 / 178, pow 140 / 146, tanh 120 / 118.
- **pravash's two slow paths are gone.** These are kimiya's sin and cos, with a triple-double accurate path in place
  of impetus's 364-bit fixed point: 90 ns at fl(k·π/2) for k = 1 … 64, the same as on generic arguments (it was
  18,400 ns). atan2 is kimiya's as well (122 ns; impetus's CORDIC slow path was 302 µs).
- **asin** (soorat's binary32 ask) is ganita's own, since no sibling had a verified one. It is built in
  `src/crmath_api.cyr` from the vendored pieces of kimiya's acos (1 − x², √, the atan core, numerator and denominator
  exchanged), so the core's proven bounds carry over. 249,996 binary64 and 120,194 binary32 arguments match
  MPFR on both targets, and its binary32 midpoints (two, at ±0.53213656) are tie-broken.
- **The placement question, answered:** the tier is opt-in, under new names. Routing stdlib `f64_exp` / `f64_sin`
  or ganita's own names through it is a separate decision.
**Originally:** 🔴 OPEN. A defect report (the misround rates below) and a stdlib-surface request, with a verified
implementation to seed it from.
**Placement:** unpinned.
**Discovered:** 2026-11-09, by impetus's Rust → Cyrius port. Its parity harness compares every exp, sin, cos, hypot
and pow result against a corrected oracle (glibc's results recomputed with MPFR's correctly rounded values; impetus
ADR 0011 and its hypot, pow and atan2 amendments). The ecosystem's stated aim is accuracy across the libraries, not parity
with glibc (user, 2026-11-09).
**Severity:** Medium. No result is more than 2 ulp off, but a consumer that needs bit-exact or cross-target-identical
results cannot get them from the shared libraries. That covers golden-row parity against an oracle and deterministic
simulation replays. The miss rate is 22–145 times glibc's. Two consumers have written private correctly
rounded copies instead (below).
**Affects:** `ganita_f64_hypot` and `ganita_f64_pow` in ganita 1.2.15 (the cyrius 6.7.18 bundle). Also
`_f64_exp_polyfill`, `_f64_sin_polyfill` and `_f64_cos_polyfill` in the cyrius 6.7.18 stdlib (`lib/math.cyr`). The
native `f64_exp` is not measured here: it is x87 on x86_64, so its bits differ by target, as `lib/math.cyr` says.

## Summary

Measured on 100,000 seeded arguments each against MPFR 4.2.2 (53 bits, binary64's exponent range, `subnormalize`).
The arguments are |x|, |y| < 10 for hypot and sin/cos, [−700, 700] for exp, and for pow x log-uniform in
[10⁻⁴, 10⁴] with y in [−10, 10].

| Function | Cyrius today | Misrounded | Max error | glibc 2.44, same arguments |
|---|---|---:|---:|---:|
| hypot | `ganita_f64_hypot` | 33.65 % | 2 ulp | 0.64 % |
| pow | `ganita_f64_pow` | 9.62 % | 1 ulp | 0.096 % |
| exp | `_f64_exp_polyfill` | 9.73 % | 1 ulp | 0.067 % |
| sin | `_f64_sin_polyfill` | 3.13 % | 1 ulp | 0.14 % |
| cos | `_f64_cos_polyfill` | 2.96 % | 1 ulp | 0.13 % |
| atan2 | `ganita_f64_atan2` (x86_64: the x87 `f64_atan`) | 24.82 % | 1 ulp | 0.093 % |
| atan2 | ganita's atan2 on `_f64_atan_polyfill` | 25.70 % | 1 ulp | 0.093 % |

impetus's `src/crmath.cyr` is correctly rounded on every one of these arguments. It is also correct on 180,062 probe
arguments for exp, sin and cos, on 404,234 pairs for hypot, which include 4,134 exact hypot midpoints, and on 1,290,769
pairs for pow, and on 1,355,242 pairs for atan2 (wide magnitudes, |y| ≈ |x|, ratios near 2^-60 and at the
table's boundaries, subnormal results with constructed exact ties, the specials). The pow pairs cover x near 1 with huge y, results at the overflow and subnormal edges, integer and dyadic
exponents, exact and midpoint cases, negative bases and random bit patterns. All the probes include subnormal results,
overflow and the IEEE specials. It produces identical bits on x86_64 and aarch64. glibc 2.44's own pow misrounds exact
subnormal ties (`pow(3·2^-215, 5)` and `pow(9·2^-430, 2.5)`: 121, not 122).

**Why it matters across the ecosystem.** These rates set how often a consumer's result is not the true one, and
where glibc's misrounding is the reference, how often it can't match that either. Consumers have been working
around it themselves:
- **impetus** owns correctly rounded exp, sin, cos, hypot, pow and atan2 (`src/crmath.cyr`, ADR 0011). Its spring step
  amplifies a 1-ulp exp/sin/cos error into up to 2.4·10⁷ ulp, its raycasts and joints go through hypot, and its
  particle force fields through pow; its 3D body states through atan2.
- **kimiya** owns correctly rounded `_km_cos`, `_km_acos`, `_km_ln` and its exp and pow cores (`src/mathx.cyr`;
  kimiya ADRs 0005 and 0006, "correct rounding is the accuracy target").

The same functions, written more than once, belong in the library once.

## Reproduction

[`repros/2026-11-09-correctly-rounded-exp-sin-cos-hypot.cyr`](../repros/2026-11-09-correctly-rounded-exp-sin-cos-hypot.cyr)
holds 48 arguments, 8 per function, each with MPFR's correctly rounded bits (the atan2 rows measured on x86_64). Every row comes back wrong today. The
same table run through impetus's `crmath` gives 0.

```sh
cyrius build --no-deps docs/development/issues/repros/2026-11-09-correctly-rounded-exp-sin-cos-hypot.cyr /tmp/crm
/tmp/crm; echo "exit=$?"      # -> 48 rows wrong, exit=48 on ganita 1.2.15 / cyrius 6.7.18, x86_64; 0 once fixed
```

## Root cause

- **`ganita_f64_hypot`** returns `mx · √((ax/mx)² + (ay/mx)²)`. That is five rounded operations: the division of the
  smaller leg, two squares, the sum, the root and the final product. Each rounding contributes up to half an ulp, so
  results land 1–2 ulp off on a third of ordinary arguments. The scaling is right, because it avoids overflow and
  underflow; the rounding errors are what remain.
- **`ganita_f64_pow`** forms exp(y·log x) without carrying log x beyond double precision or testing the rounding, so
  its last bit is undecided on about a tenth of ordinary arguments.
- **The polyfills** evaluate polynomials in double with no error compensation and no rounding test. They are
  accurate to about 1 ulp, which is all they aim for, but nothing decides the last bit.

Neither is a bug in what was asked of it. Correct rounding was simply never the target.

## Proposed fix

A correctly rounded tier in ganita, seeded from impetus's implementation. The license is the same (GPL-3.0-only), and
the code is plain Cyrius: + − × ÷, `f64_sqrt`, `f64_floor` and integer operations, with no x87 and no polyfill.
1. **Functions.** `ganita_f64_exp_cr`, `ganita_f64_sin_cr`, `ganita_f64_cos_cr`, `ganita_f64_sin_cos_cr`,
   `ganita_f64_hypot_cr`, `ganita_f64_pow_cr` and `ganita_f64_atan2_cr`. Or make `ganita_f64_hypot` itself correctly rounded: the cost is
   5×, and ganita owns it.
2. **Design.** Ziv's strategy, three phases, each result kept only when a rounding test proves every value within
   the error bound rounds to the same double:
   - **Phase 1, table-driven.** exp uses 2^(j/64); sin and cos use the sines and cosines of i/64, after reduction
     by π/2 split into three parts (Cody–Waite; the first two of 33 bits, so their products with k are exact).
     The bound is 2^-62 (measured worst 2^-66), and it decides about 99.7 % of arguments.
   - **Phase 2, double-double.** Dekker/Knuth `two_prod` and `two_sum`, with bounds of 2^-88 (exp) and 2^-74
     (sin/cos).
   - **Phase 3, the slow path, in 364-bit fixed point** (14 limbs of 28 bits). sin and cos use Payne–Hanek
     reduction against 1,568 bits of 2/π. The error is below 2^-290, beyond the hardest known cases (about 2^-120,
     Lefèvre–Muller). exp, sin and cos have no exact midpoints (Lindemann–Weierstrass).
   - **hypot.** Phase 1 scales exactly by a power of two, forms x² + y² in double-double from exact products, and
     corrects √ once by the residual, tested against 2^-96. The slow path forms x² + y² exactly and compares it with
     the exact squares of the candidate's midpoints. hypot *has* exact midpoints (a Pythagorean triple with a 54-bit
     odd hypotenuse); they round to even.
   - **pow.** log x in double-double, by the atanh series of s = (m − 1)/(1 + m) on 0.75 ≤ m < 1.5, so it stays
     relative near x = 1. Then y·log x by TwoProduct, then exp. Phase 1 carries log to 2^-73 (measured worst
     2^-73.2) and uses exp's table phase, tested against 2^-61 + |y·log x|·2^-71; it decides over 99 % of ordinary
     arguments. Phase 2 carries log to 2^-100 (measured 2^-103.4) and uses exp's phase 2, tested against 2^-80.
     The slow path first runs an exactness test in integer arithmetic. x^y is a dyadic rational only when y is a
     non-negative integer, or y = Y/2^s with x's odd part a perfect 2^s-th power. Every double and every midpoint
     among such results is computed exactly and rounded to even: 25^11.5 = 5^23 is a 54-bit tie. Otherwise it
     computes log, y·log x and exp in the 364-bit fixed point. Unlike exp, sin and cos, pow's worst cases are not
     known in general. The exactness test settles dyadic values below 2^63 outright, and the slow path's 2^-290 is
     far beyond every published hard case.
   - **atan2.** The C99 Annex F specials, then r = min/max of |y|, |x|. For r < 2^-60 with no quadrant move, the
     IEEE quotient is the answer, except at an exact midpoint of the subnormal grid (num = A·2^α, den = B·2^β,
     A, B odd, B | A, α − β = −1075), where atan(r) < r rounds toward zero. Phase 1 takes r exactly in
     double-double, c = i/64, t = (r − c)/(1 + rc) with |t| ≤ 2^-7, atan(c) from a generated table plus a short
     series in t, and π/2 and π in double-double for the quadrants, tested against 2^-63; it decides 99.9 %. The
     slow path is vectoring CORDIC in the 364-bit fixed point (no division), the atan(2^-k) constants by their
     series.
3. **Tables are generated, never typed.** impetus's `scripts/oracle/crtables.py` computes π and ln 2 in exact
   integer arithmetic, checks them against MPFR to 2,048 bits, and writes `src/crmath_data.cyr` (463 lines). Carrying
   the generator keeps the tables auditable.
4. **Verification.** impetus checks crmath with `scripts/oracle/mpfr_ref.py` (MPFR through ctypes, no Python package;
   from kimiya) on seeded probes, on both targets. The same harness would serve ganita's CI.
5. **Cost** (x86_64 ELF): exp 104 ns, sin_cos 201 ns, hypot 168 ns, pow 755 ns. That compares with 48–83 ns for
   the polyfills, 33 ns for ganita's hypot and 200 ns for ganita's pow. Phase 1's tables made exp/sin/cos about 2×
   the polyfills; the first double-double-only versions were 30–40× (exp, sin, cos) and 26× (pow). atan2 costs
   627 ns against `ganita_f64_atan2`'s 61 ns.
6. **Later.** ln and acos. kimiya's cos, acos and ln are candidates for the same tier, and pow's
   double-double log could seed ln.

Placement between ganita and the stdlib is yours to choose. Stdlib-floor `f64_exp` / `f64_sin` could route to the
tier once ganita has it, or stay fast and approximate, with the `_cr` names as the opt-in.

## Consumer-side workaround (shipped)

impetus ships `src/crmath.cyr` privately: `_im_cr_exp`, `_im_cr_sin`, `_im_cr_cos`, `_im_cr_sin_cos`,
`_im_cr_hypot` and `_im_cr_pow`. Its `tests/crmath.tcyr` has 61 assertions for the specials, fast and slow agreement,
ties and subnormals. kimiya ships its own `mathx.cyr` functions. Both would move to ganita's tier when it lands.

## A third consumer: pravash (2026-11-11)

pravash's Rust → Cyrius port needs the same tier (its decision D2 and conversion ledger L1,
`pravash/docs/development/pravash-port-plan.md`), which makes it the third consumer after impetus and kimiya.

- **Two more functions:** **ln** and **log10**. log10 has no counterpart in ganita or the stdlib today, and
  `ln / LN10` is 1–2 ulp off (pravash `port-parity.md` §1).
- **Its measurements against glibc 2.44** (not MPFR), on its own golden sweep (`pravash/tests/golden/math.tsv`,
  33,239 rows, with identical bits on x86_64 ELF, x86_64 PE and aarch64), count the rows 1 ulp from glibc:

  | Function | Rows 1 ulp from glibc |
  |---|---|
  | `_f64_exp_polyfill` | 163 of 2,125 |
  | `_f64_ln_polyfill` | 52 of 1,610 |
  | `f64_sin` / `f64_cos` | 66 / 71 of 2,876 |
  | ganita's atan2 on `_f64_atan_polyfill` | 343 of 1,600 |
  | `ganita_f64_hypot` | 400 of 1,715 (and 2 rows at 2 ulp) |
  | `ganita_f64_pow` | 125 of 1,790, plus this repo's open `pow(-1, huge)` defect |
- **Good news: `ganita_f64_cbrt` is already correctly rounded** on all 1,025 of pravash's cbrt rows. rustc links
  compiler_builtins' (correctly rounded) cbrt into the oracle, not glibc's, and ganita's equals it bit for bit
  (pravash `port-parity.md` §3). So cbrt is already the tier's.
- **The stand-in:** pravash vendors `src/crmath.cyr` from impetus's crmath and kimiya's ln and log10, marked
  `UPSTREAM(L1)`, and converts to this tier when it ships.

### pravash's stand-in, landed (2026-11-11)

pravash M1 part 2 shipped the stand-in (pravash ADR 0004, `port-parity.md` §6):
- `src/crmath.cyr`: impetus's exp, sin, cos, sin_cos, hypot, pow and atan2;
- `src/crlog.cyr`: kimiya's ln and log10, on crmath's TwoSum and TwoProduct;
- their generated tables.

Its corrected oracle holds the 43 rows of its sweep where **glibc 2.44 itself** misrounds:
- 21 of 801 log10 rows;
- 11 of 1,715 hypot rows;
- 3 sin results;
- 2 atan2, 1 exp, 1 ln and 1 pow.

Every class C row is now gated at 0 ulp against that oracle, with identical bits on x86_64 ELF, x86_64 PE and
aarch64. So the tier these two implementations would seed is exercised by a third consumer's 33,239 rows.

**The counterparts this tier would replace, against the correctly rounded value** (MPFR where glibc misrounds,
glibc elsewhere). These supersede the glibc-relative counts above:

| Function | Rows off the correctly rounded value |
|---|---|
| `_f64_exp_polyfill` | 164 of 2,125 (1 ulp) |
| `_f64_ln_polyfill` | 53 of 1,610 (1 ulp) |
| `f64_sin` / `f64_cos` | 67 / 71 of 2,876 (1 ulp) |
| ganita's atan2 on `_f64_atan_polyfill` / `ganita_f64_atan2` | 345 / 330 of 1,600 (1 ulp) |
| `ganita_f64_hypot` | 399 at 1 ulp and 2 at 2 ulp, of 1,715 |
| `ganita_f64_pow` | 126 of 1,790 (1 ulp), plus `pow(-1, huge)` |

**Speed.** These are pravash's `docs/benchmarks-rust-v-cyrius.md` numbers: pinned, 1,024 seeded arguments per
function, the same doubles as a Rust twin timing glibc.

| Function | Correctly rounded | ganita / stdlib today | glibc |
|---|---|---|---|
| ln | 58 ns | 62 ns (polyfill) | 4.64 ns |
| log10 | 94 ns | — | 8.54 ns |
| exp | 110 ns | 55 ns (polyfill) | 4.85 ns |
| sin_cos | 228 ns | 82 ns (`f64_sin` + `f64_cos`) | 12.3 ns |
| hypot | 173 ns | 33 ns | 6.23 ns |
| pow | 757 ns | 212 ns | 12.2 ns |
| atan2 | 1.41 µs | 63 ns | 13.6 ns |

atan2 is the one row with an obvious fix for the tier:
- **Phase 1** (double-double) takes 349 ns and decides 1,020 of the 1,024 arguments.
- **The slow path** (CORDIC in 364-bit fixed point) takes **302 µs** a call, on the other 4, which adds 1.1 µs to
  the mean.

A cheaper intermediate phase before the fixed point, as exp, sin, cos and pow have, would remove most of that.

## A fourth consumer: ushma (2026-11-11)

ushma's Rust → Cyrius port needs the same tier, by its ADR 0004 ("correct rounding is the accuracy target"). That
makes it the fourth consumer after impetus, kimiya and pravash.

- **Two more functions: tanh and expm1.**
  - **tanh.** `ganita_f64_tanh` is not correctly rounded.
  - **expm1.** ganita has no public expm1 (or log1p) at all; `_gn_expm1` is private. ushma's `partition_vibrational`
    and `debye_cv` need it, and so do kimiya's decay chains.
- **Its measurements** cover ushma's golden corpus (`ushma/tests/golden/math.tsv`, the 9,836 class-C rows), against
  the correctly rounded value (glibc's result, or MPFR's where glibc 2.44 misrounds, on 26 rows: exp_m1 23, ln 1,
  pow 2). They are x86_64 ELF numbers; on aarch64 the builtins are the polyfills.

  | Function (rows) | Counterpart | Rows off (all 1 ulp) |
  |---|---|---|
  | exp (1,140) | `f64_exp` builtin / `_f64_exp_polyfill` | 45 / 99 |
  | ln (1,587) | `f64_ln` builtin / `_f64_ln_polyfill` | 0 / 29 |
  | pow (3,615) | `ganita_f64_pow` | 375, plus `pow(-1, DBL_MAX)` = +∞ (this repo's open defect) |
  | atan (1,624) | `f64_atan` builtin / `_f64_atan_polyfill` / `ganita_f64_atan2(x, 1)` | 0 / 11 / 0 |
  | **tanh** (860) | `ganita_f64_tanh` | **52** |
  | **exp_m1** (1,010) | none in ganita or the stdlib | — |
- **The stand-in** (ushma `src/mathx.cyr`, M0 parts 2c-2b and 2c-3):
  - kimiya's correctly rounded exp, expm1, ln, pow and atan2, vendored mechanically at kimiya `5b14c85`;
  - **ushma's own `_us_cr_tanh`**: tanh a = E / (E + 2) with E = expm1(2a), a double-double fast path with a proven
    rounding test, and a triple-double accurate path. `TANH_ONE`, the threshold past which tanh rounds to ±1, is
    generated from MPFR.

  ushma's `scripts/oracle/cr_verify.py` (kimiya's, plus a tanh family) checks them against MPFR 4.2.2. Each has 0
  mismatches, with identical bits and flags on x86_64 ELF, x86_64 PE and aarch64:

  | Primitive | Arguments | Accurate path forced |
  |---|---|---|
  | exp | 1,096,454 | 100,045 |
  | expm1 | 1,099,052 | 100,045 |
  | ln | 1,001,201 | 100,039 |
  | pow | 1,306,099 | 100,537 |
  | atan2 | 1,014,417 | 100,411 |
  | tanh | 1,082,051 | 100,045 |

  So tanh and expm1 for the tier can be seeded from ushma's and kimiya's verified code, as exp, pow and atan2 are
  from impetus's.

## pravash: sin and cos at fl(k·π/2) take the slow path (2026-11-11, M3)

pravash's grid solves its pressure Poisson system by a direct DST-I, as hisab 1.4.0 computes it: X[k] = Σ x[i]·sin(π·(i+1)·(k+1)/(n+1)). With
the correctly rounded `sin` (impetus's crmath, pravash's stand-in), the DST arguments are sin's worst case.
Pinned measurements (pravash `docs/benchmarks-rust-v-cyrius.md`, M3 part a):

| Arguments | sin, ns a call | cos, ns a call |
|---|---|---|
| 1,024 generic arguments in [−10, 10] | 165 | — |
| fl(k·π/2), k = 1 … 64 | **18,400 mean, 23,300 worst** | **18,400 mean, 22,800 worst** |
| the DST's ((π·a)·b)/(n+1), a, b in 1 … n, n + 1 = 29 or 31 (prime) | 171–182 | — |
| the same, n + 1 = 64 | 1,604 | — |
| the same, n + 1 = 14 | 3,992 | — |

At fl(k·π/2) the result is within about 2⁻⁵³ of 0 or ±1. These arguments fail the fast path's rounding test, and the
accurate path costs about 110 times the fast one. A neighbour of such an argument costs 2–4 µs. Whenever n + 1 has
small factors, about one DST term in 7 lands there, as for n + 1 = 14. pravash's 15 × 15 grid step (the default
DST projection) then takes **29.7 ms against Rust's 127 µs**, and its 63 × 63 step **751 ms against 10.1 ms**.

pravash will build each transform length's sine table once, which gives the same bits. But any consumer that
evaluates sin or cos at rational multiples of π (FFTs, DSTs, DCTs, rotation tables) pays this. So the tier's sin
and cos should have an intermediate phase, as atan2 needs (above), or a cheap rounding decision for an argument
next to a multiple of π/2. The reduced argument is then tiny, and sin of it is near-exact.

### pravash M6 part c (2026-11-12): MPM's Drucker–Prager sand

pravash's MPM port calls the correctly rounded tier from its 2 × 2 SVD and Hencky strain. Drucker–Prager makes about 22
calls a particle per step: the stress's SVD (2 hypot, 2 atan2, 2 sin, 2 cos) and 2 ln, then the plastic projection's
SVD again, 2 ln, a hypot, a sin, and 2 exp when it projects. Neither argument class here is a hard case. These are
the fast paths' own costs, pinned to one core:

| Call | ns |
|---|---|
| `atan2(0.3, 0.7)`, `atan2(1e-5, 0.98)` | 305–306 |
| `hypot(0.3, 0.7)` | 174–176 |
| `sin`, `cos` near 0 and at 0.52 | 137–138 |
| `exp(0.3)`, `exp(−3e-6)` | 106–107 |
| `ln(0.97)` … `ln(1.7)` | 58–67 |
| the exact cases (`atan2(0, 1)`, `hypot(1, 0)`, `sin(0)`, `exp(0)`) | 11–23 |

One step of an 80-particle sand column takes **478–481 µs against Rust 1.3.0's 10.5–10.6 µs on glibc (45×)**. A
Neo-Hookean block of 81, with one ln a particle, takes 42–44 µs against 4.84–4.90 µs (8.7–9.1×), the port's usual
arithmetic gap. A fast-path atan2 and hypot near glibc's cost would bring sand to that gap too.

## A fifth consumer: soorat (2026-11-15), and the f32 view

soorat, the renderer (Rust 1.2.0 → Cyrius 2.0, `soorat/docs/development/soorat-port-plan.md`, ledger L1), computes
in **f32**. Its probe P3 (`soorat/scripts/probes/math/tests/p3_trans.tcyr`; write-up `soorat/docs/development/port-parity.md`
§1.3) ran ganita's f32 tier on the **226,050** arguments soorat 1.2.0 actually passes:
- `sin` and `cos` on tessellation lattices, rings and sprite rotations;
- slerp's `acos` and `sin`;
- sRGB `pow`;
- cascade-split `pow`;
- the coupled-decay `exp`, `ln` and `log10`.

| | Equal to the f64-rounded reference |
|---|---|
| ganita f32 tier (widen, compute, narrow) | **226,050 / 226,050** |
| Rust std, i.e. glibc 2.44 `sinf`/`cosf`/`powf`/`expf` | 99.271 %; misrounds 1.25–1.36 % of `sin`/`cos`, all by 1 ulp |

So for soorat, the tier's widen-and-narrow is already effectively correctly rounded. Two gaps remain:
- There is **no f32 `acos`** in the tier; soorat uses `f32_from(ganita_f64_acos(f32_to(x)))`.
- There is **no `log10` anywhere**. soorat's stand-in is `ln(x)/ln 10` in f64, narrowed. It matched the
  reference on all 20,000 of its rows, but is not correctly rounded by construction, so soorat will vendor
  kimiya's `crlog` until ganita ships one.

The request soorat adds: f32 `acos`/`asin` in the tier, and a correctly rounded `log10`.

### soorat, 2026-11-15 (M3 part b): the f64 tier itself, where a result is used before narrowing

soorat's slerp (D4 rule b: Rust's formula in f64, rounded once to f32) calls `acos` once and `sin` three times in f64,
and its weights can cancel: at `t = 1.5`, `cos θ = 0.5`, the w component is `−sin(π/6)/sin(π/3) + 0.5·sin(π/2)/sin(π/3)`,
exactly 0. With glibc's (correctly rounded here) `acos(0.5) = 0x3FF0C152382D7366` it is 0. With
`ganita_f64_acos(0.5) = 0x3FF0C152382D7365`, 1 ulp low (error 0.52 ulp), it is 1.1e-16, so the f32 result differs.

Measured on the 65,537 points k/65536 of [0, 1] (`acos`) and their doubles (`sin`), against glibc 2.44, x86_64:

| | differs from glibc | largest difference |
|---|---|---|
| `ganita_f64_acos` | 14,296 (21.81 %) | 2 ulp |
| `ganita_f64_sin` (on [0, 2]) | 1,688 (2.58 %) | 1 ulp |

glibc's own `acos` and `sin` are within 1 ulp but not always correctly rounded either: against an 80-digit decimal
reference, they differ on about 1 and 4 in 3,000 random arguments. So the request stands as filed: correctly rounded,
not "glibc's". soorat now vendors kimiya 2.0.1's `_km_cr_sin` and `_km_cr_acos` (29 functions, 26 tables;
`soorat/scripts/vendor_crmath.py`, `soorat/src/crmath.cyr`, ledger L1), which cost about 68 ns a call more than
ganita's in its slerp bench (`animation/sample_rotation_64x32`: 20.6 µs with ganita's, 38.1 µs correctly rounded).

## A sixth consumer: pramana (2026-11-15)

pramana, the statistics library (Rust 1.3.0 → Cyrius 2.0, `pramana/docs/development/pramana-port-plan.md`, ledger
L1), needs the tier by its ADR 009: correctly rounded elementary functions, with its special functions built on them
to fixed bounds (`2026-11-15-special-functions-scope-request.md`).

- **Three more functions: log1p, tan and log2.**
  - **log1p.** ganita's `_gn_log1p` is private. pramana calls ln_1p at 13 sites: the special functions' kernels
    (the Stirling and `bd0` terms, the incomplete beta's prefactor) and the binomial, beta, Student t and F
    densities.
  - **tan.** `ganita_f64_tan` is not correctly rounded (below). pramana calls it in the Cauchy sampler.
  - **log2.** pramana's Hick's-law fit calls it. Today's polyfill missed by 1 ulp on one of its rows; the ask is that
    the tier guarantee it, as soorat asks for log10.
- **Its measurements** cover pramana's golden corpus (`pramana/tests/golden/math.tsv`: Rust 1.3.0 on rustc 1.100.0,
  glibc 2.44). Each counterpart is compared with the correctly rounded value: glibc's result, or MPFR's on the 76 rows
  where glibc misrounds (`math.cr.tsv`). x86_64 ELF; PE and aarch64 give the same bits for every dispatched form
  (`pramana/docs/development/port-parity.md` §5).

  | Function (rows) | Counterpart | Rows 1 ulp off the correctly rounded value |
  |---|---|---|
  | exp (3,274) | `_f64_exp_polyfill` | 264 |
  | ln (3,112) | `_f64_ln_polyfill` | 64 |
  | ln_1p (1,013) | `_gn_log1p` (private) | 6 |
  | exp_m1 (1,010) | `_gn_expm1` (private) | 52 |
  | powf (4,400) | `ganita_f64_pow` | 348, plus `pow(-1, DBL_MAX)` = +∞ (this repo's open defect) |
  | sin / cos (2,510 each) | `f64_sin` / `f64_cos` | 89 / 78 |
  | **tan** (2,010) | `ganita_f64_tan` | **82** |
  | atan (1,510) | `_f64_atan_polyfill` | 22 |
  | **log2** (2,510) | `_f64_log2_polyfill` | **1** |
  | cbrt (810) | `ganita_f64_cbrt` | 0 (correctly rounded, as Rust's) |

- **The stand-in** (pramana `src/crmath.cyr`, from its M1): kimiya's correctly rounded two-phase exp, ln, pow, sin,
  cos, atan2 and expm1, vendored, plus new log1p, tan and log2 written to the same contract, and kimiya's double-double
  ln core, which pramana's special functions need beside the rounded ln. pramana's probes already use kimiya's
  functions: its `ln_gamma`, `gamma_inc`, `beta_inc` and `normal_cdf` prototypes run on them, the same on x86_64, PE
  and aarch64. It converts to ganita's tier with every class C row re-run at 0 ulp against the correctly rounded rows.

## A seventh consumer: rasayan (2026-11-16)

rasayan, the biochemistry library (Rust 1.2.0 → Cyrius 2.0, `rasayan/docs/development/rasayan-port-plan.md` P4, ADR
0003), needs four of the tier's functions, correctly rounded and the same on every target: **exp** (Arrhenius),
**ln** (Nernst, Goldman), **pow** (every Hill step and the four Henderson–Hasselbalch `10^x` terms of pI) and
**expm1** (the integrators' large-step branch, `1 − e^(−k·dt)` above 0.0625). expm1 is the one with no public
stdlib or ganita form: ganita's `_gn_expm1` is private.

Its measurements (`rasayan/docs/development/port-parity.md` §2b–§2e): glibc 2.44 misrounds 96 of the corpus's
11,094 class-C rows (exp_m1 94, exp 1, powf 1). Against the correctly rounded values, the best target-independent
stdlib counterparts are 1 ulp off on 206 exp rows (`_f64_exp_polyfill`), 58 ln (`_f64_ln_polyfill`), 471 pow + 1
non-finite (`ganita_f64_pow`, incl. `pow(−1, DBL_MAX)` = +∞) and 95 expm1 (`_gn_expm1`, which repeats glibc's 94).

**The stand-in** (rasayan `src/mathx.cyr`, M0 part 2c-2): kimiya's two-phase exp, expm1, ln and pow by way of ushma's
copy, 37 functions with their tables regenerated from MPFR, renamed `_ry_*`. Checked at 0 ulp on every class-C row,
and by the dense MPFR sweep (`scripts/oracle/cr_verify.py`): 5,314,811 arguments per target with the accurate path
forced on 411,760, 0 mismatches, the same bits on x86_64 ELF, aarch64 and PE. That is the fifth private copy of the
same functions. rasayan converts to ganita's tier with every class-C row re-run at 0 ulp.

## Also needed: sharira (2026-12-02): all eight functions at binary32 and binary64

sharira (Rust 1.2.0 → Cyrius 2.0.0, physiology; `sharira/docs/development/sharira-port-plan.md` §8.1, ledger L1)
computes in f32, with f64 islands, and 2.1.0 adds a generated f64 tier. Its call sites:
- `exp` 6 (muscle force-length, tendon), `ln` 1 (fatigue endurance), `cos` 1 (pennation);
- `acos` 2 (IK's `rotation_between`, the joint-violation angle);
- glam's `sin_cos` (`Quat::from_axis_angle`, `from_euler`) and `atan2` (`to_euler`, three per call);
- `powf` once at f32 (allometry's limb offset) and 5 times at f64 (the bridges, allometry's `scale`).

So it needs eight functions correctly rounded at both precisions: `exp`, `ln`, `sin`, `cos`, `sincos`, `acos`,
`atan2` and `pow`. Meanwhile it vendors kimiya 2.0.1's eight roots (72 functions and 50 tables,
`sharira/scripts/vendor_crmath.py`). It builds binary32 from them by soorat's and jantu's narrowing method
(`sharira/src/crf32.cyr`). Its `logf`, `acosf` and `atan2f` are new to the family: their tie-breaks read kimiya's
accurate-path triple-doubles (`_km_ln_acc_td`, `_km_acos_acc_td`, and `_km_atan_acc_td` after atan2's octant
reduction).

**The midpoints** (probe P3, `sharira/docs/development/port-parity.md` §6; all 2³² binary32 inputs per function):

| Function | Arguments whose correctly rounded binary64 is a binary32 midpoint | Plain narrowing misrounds | glibc 2.44 misrounds |
|---|---|---|---|
| `expf` | 0 | — | — |
| `logf` | 8: 3.08·10⁻²⁰, 0.01179, 9.473, 5.80·10⁷, 2.35·10⁸, 1.28·10²³, 3.99·10²³, 5.50·10²⁸ | 5 | 3 |
| `sinf` | 4: ±9,830.398, ±1.30·10³¹ | 2 | 2 |
| `cosf` | 8: ±3.45·10¹⁵, ±1.10·10¹⁹, ±1.73·10²⁰, ±2.64·10³⁵ | 4 | 4 |
| `acosf` | 2: 1.59·10⁻⁸, 2.49·10⁻⁴ | 2 | 0 |

- The `exp`, `sin` and `cos` lists match jantu's independent scan argument for argument
  (`jantu/scripts/oracle/f32_midpoints.tsv`, which also lists `log1p` and `powf`). The `ln` and `acos` lists are new.
- Four of the 22 fall inside the ranges sharira's call sites reach: `logf` at 0.01179 and 9.473, and `acosf` at
  1.6·10⁻⁸ and 2.5·10⁻⁴ (a dot product near 0 in `rotation_between`).
- Each is a golden row, plus a `sincos` row for each sin or cos argument: 34 rows, all at 0 ulp on x86_64 ELF, aarch64
  and PE. The list, with each binary64 value checked against MPFR, is `sharira/scripts/oracle/midpoints32.tsv`.

**`atan2f` has a tie case that no one-argument function has.** When y/x is exact and lands on a binary32 subnormal
midpoint (2K+1)·2⁻¹⁵⁰, the exact remainder is 0. A tie-break that reads that as a tie rounds to even, but atan(q) is
just below q, so the result must go toward zero. For example, `atan2f(3·2⁻¹⁴⁹, 2)` is `0x00000001`, not
`0x00000002`. sharira's dense MPFR sweep found it: 216,202 `atan2f` arguments, 3,338 tie-broken, and all 1,650 first-run
mismatches were this case, with |x| ≥ 2. kimiya's binary64 `_km_atan2_tiny` handles the same case by lowering an
exact quotient by q0·2⁻¹⁰⁰. It belongs in the tier's tests.

**What it costs** (probe P9, `taskset -c 3`, x86_64, 1,024 varied arguments a call; the loop floor of 2–3 ns is not
subtracted):

| | binary32 (narrowed, tie-broken) | binary64 | stdlib builtin (not correctly rounded) |
|---|---|---|---|
| exp | 72 ns | 45 ns | 20 ns |
| ln | 88 ns | 53 ns | 22 ns |
| sin / cos | 110 ns | 83 / 87 ns | 35 / 37 ns |
| sincos (both) | 158 ns | 116 ns | — |
| acos | 162 ns | 141 ns | — |
| atan2 | 140 ns | 119 ns | — |
| pow | 154 ns | 133 ns | — |

sharira's binary32 layer adds 21–35 ns to each binary64 call: the widening, the midpoint test and the narrowing.
jantu's adds about 6 ns (`jantu/docs/development/port-parity.md`), because a two-test fast path on the result's bits
rules out a midpoint first. These are two implementations of the same method with different costs, and every further
f32 port would add another. One tier would carry the fast one.

**Ask.** A binary32 tier beside the binary64 one, for all eight functions (soorat's section above asks for `acos` at
f32): narrowing, a fast path that rules out a midpoint from the result's bits, and the accurate-path tie-break. Its test
rows would be the 22 midpoint arguments above, jantu's list, and the `atan2f` tiny-quotient case. The binary64 tier
would add `acos`, `atan2` and `sincos`, seeded from kimiya's. sharira would then drop its private copy (72 functions,
50 tables) and `crf32.cyr`, with every class C row re-run at 0 ulp.

## Also needed: bodh (2026-12-02, cyrius 6.7.18)

bodh (the psychology engine, ported from Rust 1.1.0 to Cyrius as 2.0.0) holds every transcendental to its correctly
rounded value, the same on every target (bodh ADR 0003). Its library calls seven, at these Rust call sites (1.1.0, tests
excluded):

| Function | Call sites | bodh needs |
|---|---|---|
| exp | 14 | correctly rounded |
| ln | 12 | correctly rounded |
| pow (powf, and one powi with a run-time exponent) | 12 | correctly rounded |
| log2 | 3 (Fitts' and Hick's laws) | correctly rounded |
| atan2 | 1 (the circumplex angle) | correctly rounded |
| tanh | 1 (z-score to valence) | correctly rounded |
| log1p | 1 (the EWMA time constant) | correctly rounded |

**What the stdlib gives today** (bodh's golden corpus, 15,538 class-C rows, against MPFR; bodh
`docs/development/port-parity.md` §0.2). No function is correctly rounded on every row:
- `f64_exp`: 72 of 2,983 rows are 1 ulp off.
- `f64_ln`: 4 of 2,711.
- ganita's pow: 248 of 2,825 rows 1 ulp off, plus `pow(−1, f64::MAX)` = +∞ (the open
  `2026-11-08-pow-minus-one-huge-even-exponent` issue).
- ganita's tanh: 44 of 1,216.
- ganita's atan2: 148 of 1,044.
- `_gn_log1p`: 3 of 1,213, and it is private.

Only `f64_log2` was exact on every row. The builtins' bits also differ by target (x87 against the aarch64 polyfill).

**bodh's stand-in:** another private copy, assembled from three siblings by a script, `bodh/scripts/vendor_crmath.py`.
- exp, ln, pow and atan2 come from kimiya 2.0.1.
- log1p and log2 come from pramana 2.0.1.
- tanh comes from ushma 2.0.0.
- 65 functions and 47 tables in all, in `src/crmath.cyr` and `src/crmath_data.cyr`.
- The script asserts that every helper ushma's and pramana's code reaches through its own copy is kimiya's, text for
  text, and keeps one copy.
- Checked by `bodh/scripts/golden/cr_verify.py`, from ushma's: 7,748,227 arguments per target over the seven
  functions, with the accurate path forced on 700,256 more. There are 0 mismatches against MPFR, and the bits and
  fast-path flags are identical on x86_64 ELF, PE and aarch64.

So bodh asks for **tanh, log1p and log2** in the correctly rounded tier, beside exp, ln, pow and atan2 (pramana asked
for log1p, tan and log2; ushma for tanh). One shared module would retire the private copies: impetus, kimiya, pravash,
ushma, pramana, rasayan and now bodh.

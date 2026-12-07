# `ganita_f64_tanh` costs ~1.9× its 1.2.4 form, and a GELU consumer pays it on every activation

**Status:** ✅ **RESOLVED in 1.3.0 by ask 3**, an opt-in `ganita_f64_tanh_fast` and `ganita_f32_tanh_fast`
([ADR 0007](../../../adr/0007-tanh-fast-is-opt-in.md)). `ganita_f64_tanh` keeps its bits. The function:
- below 0.625, Cephes' rational x + x·z·P(z)/Q(z);
- from 0.625 to 20, 1 − 2/(e^{2|x|} + 1), with e^{2|x|} from the new correctly rounded `ganita_f64_exp_cr`, which is
  plain arithmetic and gives the same bits on every target;
- ±1 past 20.

Pinned on the filing's machine, net of the loop:

| band | ganita_f64_tanh | 1.2.4's quotient | tanh_fast |
|---|---:|---:|---:|
| [−3, 3] (GELU) | 96–99 ns | 49–51 ns | **52–54 ns** |
| [0.001, 1) | 91 ns | 50 ns | **37 ns** |
| [1, 3) and [3, 20) | 101–104 ns | 50 ns | 62 ns |

It is also **more accurate** than `ganita_f64_tanh`. Against MPFR over 2,000,000 arguments its worst is 0.83 ulp
below 0.625, 1.33 ulp on [0.625, 2) and 0.55 ulp above; `ganita_f64_tanh` reaches 2.09 ulp on the same points.
`ganita_f32_tanh_fast` equals the correctly rounded `ganita_f32_tanh_cr` on every binary32, checked exhaustively.
Asks 1 and 2 were not taken:
- **Ask 1, a cheaper `_gn_expm1` with its bits kept:** not possible. The same operations on typed locals measured
  about 10 % slower. The correctly rounded tanh costs about 1.6× the current one, so it is no route to speed either.
- **Ask 2:** it would change `ganita_f64_tanh`'s bits and make them differ by target, and it leaves the |x| < 1 band
  as slow as before.

attn11 and rupantara switch to `ganita_f64_tanh_fast` together, to keep their GELU parity. The repro gained a
tanh_fast column.
**Originally:** 🔴 OPEN.
**Placement:** unpinned.
**Discovered:** 2026-11-09, by attn11's 1.14.4 toolchain-realign A/B benchmark (cyrius 6.6.2 → 6.6.20,
which moved the folded ganita 1.2.4 → 1.2.14).
**Severity:** Low–Medium. Performance only, with no wrong answers: 1.2.11 made tanh more accurate, and
this filing does not dispute that. It is the largest measured contributor to a **~25 % generation
slowdown** in attn11 at its default scale.
**Affects:** ganita 1.2.11 onward. 1.2.11 introduced the `_gn_expm1` route. Verified on the 1.2.14
source as bundled in cyrius 6.6.20, and on ganita's own 6.7.5 tree, which carries the same source:
1.2.15 changed no source.

## Summary

1.2.11 routed `ganita_f64_tanh` through `_gn_expm1` for 2^-26 ≤ |x| ≤ 20 to end the cancellation in
the old quotient form. That cut the worst error from 3.36e7 ulp to 2.18 ulp. The 1.2.11 CHANGELOG
records the cost: "sinh / tanh roughly double at 1 ≤ |x| < 22 (55 → ~110 ns)". That trade is sound
for a math library. This filing reports what it costs a consumer whose hot loop **is** tanh.

GELU (`0.5·x·(1 + tanh(√(2/π)·(x + 0.044715·x³)))`) calls tanh once per hidden activation in the
forward pass and again in the backward. In a small model the per-element transcendental is a large
share of each token, because the matmuls are small.

Measured with the repro below: 2 M inputs per cell, net of loop overhead, AMD Cezanne (x86_64).
Ganita's tree is at cyrius 6.7.5; three runs, range shown:

| band | tanh 1.2.15 | tanh 1.2.4 (verbatim) | ratio | one `_gn_expm1` | one `f64_exp` builtin |
|---|---:|---:|---:|---:|---:|
| [−3, 3] (GELU) | 90–98 ns | 46–50 ns | **1.9×** | 70–75 ns | 15–17 ns |
| [0.001, 1) | 83–87 ns | 47–48 ns | 1.7× | 63–67 ns | 15–17 ns |
| [1, 3) | 94–99 ns | 46–49 ns | 2.0× | 73–76 ns | 15–16 ns |
| [3, 20) | 96–98 ns | 47–48 ns | 2.0× | 74–78 ns | 16–18 ns |

At cyrius 6.6.20 (attn11's pin) the [−3, 3] row measures the same: 91–95 vs 46–48 ns, 1.9×.

**Where the time goes:** one `_gn_expm1` call is ~70 ns, about 75 % of the new tanh and roughly
4.5× an `f64_exp` builtin. The rest of tanh (the division, the re-sign and the guards) costs
about what 1.2.4's whole body did.

## Consumer impact (attn11 1.14.4)

This is an A/B of the same attn11 source built at 6.6.2 and at 6.6.20, run interleaved. Full table
in attn11 `docs/benchmarks.md`, section "Toolchain 6.6.2 → 6.6.20".

- kv-cached generation, default config (d_model 32, 3 layers): 145.8 → 182.4 µs/token (**+25 %**).
  The 384 GELU tanh calls per token × ~44 ns extra ≈ **17 µs of the 36 µs** added.
- fwd+bwd training step: +4.4 %. At `--preset` (larger d_model, matmul-dominated) only +2–3 %.
- The matmul kernels (`linear_fwd`, the LM head, Adam) are flat or faster. The regression is per
  element, not in the matmul.

attn11 will not patch this locally. tanh is ganita's, and attn11's GELU must match rupantara's
bit for bit (both call `f64_tanh`), so a local fast path would break that contract.

## Reproduction

[`repros/2026-11-09-tanh-cost-on-gelu-consumers.cyr`](../repros/2026-11-09-tanh-cost-on-gelu-consumers.cyr)
prints the table above. It is a cost report, so it always exits 0. Its `bit-diff` column is the
share of inputs where 1.2.15 and the verbatim 1.2.4 body disagree in any bit (60–64 % in every
band). That shows the forms differ, not which is right.

```sh
cyrius build docs/development/issues/repros/2026-11-09-tanh-cost-on-gelu-consumers.cyr /tmp/tanhcost
/tmp/tanhcost
```

## Ask

Any one of these would help. The first keeps every property 1.2.11 bought.

1. **Make `_gn_expm1` cheaper.** It is the cost, and it also sits under `sinh`, so a faster expm1
   speeds up both. For unit-scale activations, most GELU inputs land in the |x| < 1 band, where
   expm1 is the only cancellation-free route. Calculated, not measured: for standard-normal
   pre-activations, |√(2/π)(x + 0.044715x³)| < 1 for |x| < ~1.18, which covers ~76 % of inputs.
2. **For 1 ≤ |x| ≤ 20 only, evaluate `1 − 2/(f64_exp(2|x|) + 1)`.** No cancellation is being
   avoided in this band. `E + 2 = e^{2|x|} + 1` is formed directly. Measured from a scratch
   probe on [1, 20), 4 M points, x86_64 at 6.7.5:
   - within **1 ulp** of 1.2.15 at every point, and bit-identical on 99.9 % of them;
   - **~23 ns vs ~97 ns** (4.2×).

   Because 1.2.15 is within 0.81 ulp of the true value in this band (1.2.11's measurement), the
   candidate is within about 1.81 ulp of it. That bound follows from the two numbers; it was not
   measured against the true value. ⚠ **The cost:** it returns to the `f64_exp` builtin, which is
   x87 on x86_64 and a polyfill on aarch64. So this band would lose the cross-architecture
   bit-identity the expm1 port gives today. tyche 1.1.0 left the `f64_ln` builtin for exactly
   that reason. It is a real trade, and it is yours to make. aarch64 accuracy was not measured.
3. **An opt-in `ganita_f64_tanh_fast`** with a documented error bound, for activation-function
   callers. attn11 and rupantara would switch together to keep their GELU parity.

What this does **not** ask for: going back to 1.2.4's quotient form. Its 3.36e7-ulp error in
2^-26 ≤ |x| < 1 is real, and GELU evaluates exactly that band (small activations).

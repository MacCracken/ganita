# The steps with two and three f64s below the correctly rounded tier have no public names

**Status:** 🟡 **OPEN** (feature request). Verified 2027-01-01 against ganita 1.6.0's `dist/ganita.cyr`, built with cyrius 6.7.24 on x86_64. The repro exits 1.
**Placement:** unplaced.
**Discovered:** 2027-01-01, by joshua's Rust → Cyrius port (phase 1.1), for random numbers with a normal distribution. kiran has the same row in its plan since its phase 5.2 (L17).
**Reporter:** joshua 1.0.0 port (`joshua/docs/development/joshua-port-plan.md` §7, K8).
**Severity:** Low. No result of ganita's is wrong. Three libraries call private names, and a release may rename those; their builds would then fail.
**Affects:** ganita 1.6.0 and before, `src/crmath.cyr`.

## Summary

The `_cr` functions are each rounded once, and right. A formula that is made of several of them is rounded several times. joshua and kiran hold every number to 1 ulp of the exact result, so such a formula has to be worked out in more digits than an f64 has, and rounded at the end.

ganita has all that is needed for it, and proven: the sums and products without error, the arithmetic with three f64s, and the kernels that give a logarithm or a sine in two or three parts. They are private (`_gcr_*`).

A standard normal number, √(−2 ln u) · cos 2πv, is the example. Of 4,000 random ones:

| Made of | More than 1 ulp off | Worst |
|---|---:|---:|
| `ganita_f64_ln_cr`, `f64_sqrt`, `ganita_f64_cos_cr`, `ganita_f64_sin_cr` | 396 | 2.46 ulp |
| `_gcr_ln_core`, `_gcr_sc_eval`, `_gcr_two_prod`, `_gcr_fast_two_sum` | 0 | 0.49995 ulp, over 16,000 that were chosen to be hard |

## Who calls what today

| Library | Where | Private names |
|---|---|---|
| kiran 2.0.3 | `src/wide.cyr`, `transform.cyr`, `motion_3d.cyr`, `cognition.cyr` | among them `_gcr_two_sum`, `_gcr_two_prod`, `_gcr_ro_sum`, `_gcr_rn3`, `_gcr_td_norm`, `_add`, `_mul`, `_div`, `_sqrt`, `_gcr_ln_acc_td`, `_gcr_log2_split`, `_gcr_sc_reduce_acc`, `_gcr_sc_acc_td`, `_gcr_exp_acc_core`, `_gcr_expm1_td` |
| badal 2.3.0 | `src/wide.cyr`, `td.cyr`, `radiation.cyr`, `adiabat.cyr` | from the same set |
| joshua | `src/rng.cyr` | `_gcr_two_sum`, `_gcr_fast_two_sum`, `_gcr_two_prod`, `_gcr_ln_core`, `_gcr_sc_eval` |

The five that joshua calls are the same text in 1.5.1 and 1.6.0.

## Reproduction

[`repros/2027-01-01-the-wide-steps-have-no-public-names.cyr`](repros/2027-01-01-the-wide-steps-have-no-public-names.cyr), from the ganita root:

```sh
cyrius build docs/development/issues/repros/2027-01-01-the-wide-steps-have-no-public-names.cyr build/wide-steps
./build/wide-steps; echo "exit=$?"
# each of four rows is 2 off in the last digit
# exit=1
```

## Ask

Public names, which are ganita's to choose, for three groups:

1. **Without error:** two_sum, fast_two_sum, two_prod, and the rounding of a sum of three to one f64.
2. **Arithmetic with three f64s:** norm, add, mul, div, sqrt.
3. **Functions before they are rounded:** logarithm, sine and cosine, and the exponential, in two or three parts, with the bound that their comments already have.

`src/crmath.cyr` is generated from the siblings' tags (ADR 0006), so they may fit better beside `src/crmath_api.cyr`, as thin names over the kernels.

## Not asked for

joshua also draws numbers from a range, low · (1 − u) + high · u, and calls `_gcr_two_prod` for it. 1.6.0's `ganita_sum64_add_times` can do that with public names. joshua can change to it once the cyrius that it is pinned to has 1.6.0.

## Consumer side

joshua calls the five private names until then. Its gates hold every result against an oracle, so a kernel that changed would be seen, and one that is renamed stops the build.

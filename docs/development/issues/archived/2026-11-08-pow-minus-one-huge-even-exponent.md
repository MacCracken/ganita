# `ganita_f64_pow(-1, y)` returns +inf for y > 2^64 and +0 for y < -2^64, where the exact answer is 1

**Status:** ✅ **RESOLVED in 1.3.0.** Repro 12 → 0. fdlibm's guard is restored in `_gn_pow_pos` (the first fix
proposed): `ax == 1` returns 1 before the |y| > 2^64 branch, which protects every caller of the core. Only base −1
with |y| > 2^64 changes; pow(1, y) never reached the core. `ganita_f32_pow`, which forwards, is fixed with it.
Regression group in `tests/ganita.tcyr` (1.3.0). The repro includes `dist/ganita.cyr` now (it included the stdlib
fold, 1.2.15 until cyrius refolds).
**Originally:** 🔴 OPEN.
**Placement:** unpinned.
**Discovered:** 2026-11-08, by tanmatra's Cyrius-port parity harness (`tests/parity.tcyr`). The golden row
`libm::pow(-1.0, 1.7976931348623157e308)` comes from Rust libm 0.2.16, which gives 1.0.
**Severity:** Low. The value is wrong, not just inaccurate (∞ or 0 for an exact 1), but only for base −1 with
|y| > 2^64, which callers rarely reach. tanmatra's own `pow` calls all have positive bases.
**Affects:** ganita 1.2.15, as bundled in cyrius 6.7.18, the version verified. The finite path has gone
through `_gn_pow_pos` since 1.2.8, by its own comment, so earlier releases from 1.2.8 are probably affected
too. That is not verified.

## Summary

Every finite y with |y| > 2^64 is an even integer: above 2^53 consecutive doubles are at least 2 apart. So
(−1)^y = 1 exactly, which is what C99 Annex F and fdlibm return. ganita gives:

| y | ganita 1.2.15 | correct |
|---|---|---|
| 2^65, 1.5·2^64, 1e20, 2^100, 2^1023, DBL_MAX | +inf | 1 |
| −2^65, −1.5·2^64, −1e20, −2^100, −2^1023, −DBL_MAX | +0 | 1 |
| 2^64, 2^63, 2^53, ±inf | 1 | 1 |
| 2^52 + 1 (odd) | −1 | −1 |

`pow(+1, y)` is right everywhere.

## Root cause

`ganita_f64_pow` answers `pow(+1, y) = 1` up front. Its negative-base branch, which handles integral
exponents, then calls `_gn_pow_pos(base & 0x7FFF_FFFF_FFFF_FFFF, exp)`, so for base −1 it calls
`_gn_pow_pos(1.0, y)`.

`_gn_pow_pos` (`src/math_advanced.cyr`) is fdlibm's `e_pow` core, but it lacks fdlibm's special-value block
for |x| == 1:

```c
if (lx == 0 && ix == 0x3ff00000) { z = ax; ... return z; }
```

So |x| == 1 reaches the |y| > 2^64 branch:

```
if (iy > 0x43F00000) {
    if (ix <= 0x3FEFFFFF) { if (hy < 0) { return _GP_INF; } return 0; }
    if (ix >= 0x3FF00000) { if (hy > 0) { return _GP_INF; } return 0; }   # |x| == 1 lands here
}
```

At or below 2^64 the |1 − x| tiny path computes log2(1) = 0, so the result is exactly 1. That is why the
boundary sits precisely at 2^64.

## Reproduction

[`repros/2026-11-08-pow-minus-one-huge-even-exponent.cyr`](../repros/2026-11-08-pow-minus-one-huge-even-exponent.cyr)
is self-proving: its exit code is the number of wrong rows.

```sh
cyrius build docs/development/issues/repros/2026-11-08-pow-minus-one-huge-even-exponent.cyr /tmp/powm1
/tmp/powm1; echo "exit=$?"      # -> 12 on 1.2.15 (cyrius 6.7.18); 0 once fixed
```

## Proposed fix

Restore fdlibm's guard in `_gn_pow_pos`: when `ax == 0x3FF0000000000000`, return 1.0. Alternatively, return
1.0 for magnitude 1 in the negative-base branch before calling the core, then apply the parity sign. The
first is closer to fdlibm, and it protects any future caller of `_gn_pow_pos`.

## Consumer-side workaround

None is needed in tanmatra. The parity harness reports the row as a class-C outlier (measured, not gated)
until this is fixed. If it is still open when tanmatra's step 8 sets the pow bound, the row gets an ADR or
the upstream fix.

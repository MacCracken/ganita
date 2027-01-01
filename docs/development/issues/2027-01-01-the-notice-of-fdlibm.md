# The notice of fdlibm is missing

**Status:** 🟡 **OPEN** — a condition of a license, no wrong value. Read in 1.6.1's `src/`, 2027-01-01.
**Filed:** 2027-01-01, from nidhi 2.3.2, which holds ganita through its libraries.
**Severity:** Low
**Affects:** 1.2.8 to 1.6.1, and `lib/ganita.cyr` of cyrius

## Summary

`src/math_advanced.cyr` says that these are ports of fdlibm 5.3 (Sun), in FreeBSD msun's copies:

| Here | From |
|---|---|
| `_gn_expm1`, `_gn_log1p`, and the forms of sinh, cosh, tanh, asinh, acosh, atanh on them | `s_expm1.c`, `s_log1p.c`, `e_sinh.c`, `e_cosh.c`, `s_tanh.c`, `s_asinh.c`, `e_acosh.c`, `e_atanh.c` |
| the core of pow | `e_pow.c` |
| `_gn_k_tan`, `ganita_f64_tan` | `s_tan.c`, `k_tan.c` |
| fmod, by way of hisab | `e_fmod.c`'s shape |

Its license asks for one thing: "provided that this notice is preserved". The notice is nowhere in the repository or in `dist/`.

`src/crmath_api.cyr` takes tanh's rational below 0.625 from Cephes (Moshier). Whether its coefficients ask for anything was not
looked at.

## Ask

The notice as a comment in `src/math_advanced.cyr`, above the first of these kernels, so that it is in `dist/ganita.cyr` and in
cyrius's `lib/ganita.cyr`, and a file `LICENSE-THIRD-PARTY` beside `LICENSE`, which the release lists. shravan 2.12.11 does it
that way, with a check in CI. `lib/math.cyr` of cyrius needs the same notice, for sin, cos, atan, ln and log2: filed there today.

## The text

From FreeBSD's msun, `main`, 2027-01-01:

```
Copyright (C) 1993 by Sun Microsystems, Inc. All rights reserved.

Developed at SunSoft, a Sun Microsystems, Inc. business.
Permission to use, copy, modify, and distribute this
software is freely granted, provided that this notice
is preserved.
```

`s_tan.c`, `s_expm1.c` and others say "SunPro" in place of "SunSoft". `e_pow.c` and `k_tan.c` have a newer one:

```
Copyright (C) 2004 by Sun Microsystems, Inc. All rights reserved.

Permission to use, copy, modify, and distribute this
software is freely granted, provided that this notice
is preserved.
```

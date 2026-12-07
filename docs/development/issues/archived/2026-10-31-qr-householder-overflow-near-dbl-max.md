# `ganita_mat_qr` and `ganita_mat_least_squares` return status 0 with wrong answers once a column's norm passes about DBL_MAX/2 — Q = I and R = A in one band, non-finite factors in another

**Status:** ✅ **RESOLVED in 1.3.0.** Repro 6 → 0. The prototype above, made the fix: once the largest entry passes
2^1000, `ganita_mat_qr` factors R·2^-64 (an exact scaling) and multiplies R by 2^64 at the end, with the reflector
threshold taken from the scaled copy. 2^1000 is from the growth bound: ‖v‖ ≤ 2√m·max|x| and every column keeps its
norm, and √m < 2^13 under the element cap. `ganita_mat_least_squares` scales A and b independently, as A·2^-s and
b·2^-t, and applies x = 2^(t−s)·x′ once at the end, since reflecting b forms 2·(v·b) too. Every witness now comes back
as its control times 2^s, bit for bit. Below 2^1000 the code path and the bits are unchanged. An R entry whose exact
value is above DBL_MAX is ±∞, as IEEE rounds it, matching `pseudo_inv`'s 1.2.13 answer to the same ADR 0004 question
(3·2^1022·ones gives R₀₀ = −∞ and the exact Q). ADR 0004's "known gap" note is closed. Regression group in
`tests/ganita.tcyr` (1.3.0).
**Originally:** 🔴 OPEN.
**Placement:** unpinned.
**Discovered:** 2026-10-31, by hisab 3.3.7 (`lyapunov_max` feeds QR a product matrix near DBL_MAX).
**Severity:** Medium. Finite input with representable factors, status 0, and in one band every
output entry finite and wrong: Q = I and R = A, not triangular.
**Affects:** ganita 1.2.5 – 1.2.15. The repro prints byte-identical output on the folds in cyrius
6.6.3 (1.2.5), 6.6.9 (1.2.7), 6.6.14 (1.2.11) and 6.6.20 (1.2.14), and on 1.2.15's `src/` under
cyrius 6.7.5.

## Summary

Both functions build the Householder vector of column x unscaled: v = x + sign(x₀)·‖x‖·e₁, then
‖v‖ through `_linalg_norm2`, then v/‖v‖, then H·r_j = r_j − 2(v·r_j)·v (`src/linalg.cyr`,
`ganita_mat_qr` and its own copy in `ganita_mat_least_squares`). ‖v‖ = √(2‖x‖(‖x‖ + |x₀|)) lies
between √2·‖x‖ and 2‖x‖, so it overflows for columns whose norm, and every exact factor, is still
representable:

| mechanism | what comes back (status 0) | all-equal 2×2 band, c/2^1022 |
|---|---|---|
| ‖v‖ overflows, v₀ ± ‖x‖ does not | v/+∞ = 0, H = I: **Q = I, R = A, every entry finite** | 1.531 – 1.657 |
| v₀ ± ‖x‖ overflows | v₀ = ±∞, v₀/‖v‖ NaN: Q and R non-finite | 1.657 – 2.828 (exact R₀₀ fits up to 2.828) |
| 2·(v·r_j) overflows for a later column | R non-finite, Q right | — (witness 5) |

`least_squares` returns x = (+∞, −∞) for G·2^1023 below, a well-conditioned system whose solution
is about (1, −1); the same system at scale 1 gives (1 + u, −1 − u).

ADR 0004's Consequences say "finite input can still produce non-finite output where an
intermediate overflows (qr near DBL_MAX); that is visible and stays a known gap". The first band is
not visible: every entry is finite.

## Reproduction

`repros/2026-10-31-qr-householder-overflow-near-dbl-max.cyr` runs six witnesses, each a control
times 2^s, so the exact Q and x are the control's and the exact R is the control's times 2^s. Every
column norm is at most 0.70·2^1024. The exit code is the number of wrong rows. A row is right when
the call refuses, or when Q and R are finite, |Q_ij| ≤ 1 and R₁₀ is at least 2^40 below |R₀₀| (for
least_squares, x is within a factor 2 of (1, −1)).

```
cyrius build docs/development/issues/repros/2026-10-31-qr-householder-overflow-near-dbl-max.cyr /tmp/qrovf
/tmp/qrovf; echo "exit=$?"      # -> 6 on 1.2.5 through 1.2.15; the six controls are ok
```

| witness | Q₀₀ | R₀₀ | R₁₀ |
|---|---|---|---|
| 1.54·2^1022·[[1, 1], [1, 1]] | 1.0 | +1.54·2^1022 (= A₀₀) | +1.54·2^1022 (= A₁₀) |
| G·2^1023 | 1.0 | = A₀₀ | = A₁₀ |
| 1.8·2^1022·[[1, 1], [1, 1]] | −∞ | −∞ | −∞ |
| [[1.1, 0.3], [0.5, 0.9]]·2^1023 | −∞ | −∞ | −∞ |
| [[e, 1.6], [e, 1.6]]·2^1022, e = 1.234567·2^-22 | right | right | R₀₁/R₁₁ non-finite |

## Proposed fix (prototyped)

Factor a power-of-two scaled copy, as `ganita_mat_svd` already does. A prototype that multiplies
the working R (and, in least_squares, b) by 2^-64 when the largest entry passes 2^1000, scales
`qr_tol` / `ls_tol` with it, and multiplies R by 2^64 at the end makes the repro exit 0. The six
controls are bit-identical, and every witness comes back as its control times 2^s, bit for bit (Q
and x identical, R's exponent shifted by s). A real fix would choose the scale from the √m growth
bound, and has to decide what an R entry above DBL_MAX becomes when it is unscaled: ±∞ as IEEE
rounds it, or a refusal (the same ADR 0004 question `pseudo_inv` settled as ±∞ in 1.2.13).

## Note

The repro's triangularity check tolerates rounding residue because qr leaves it below the diagonal
rather than storing zeros: R₁₀ = 2^-52 for G at scale 1. The doc's "upper triangular" holds to
working accuracy.

## Consumer-side workaround

Scale A (and b) by a power of two so the largest entry is near 1, factor, and scale R back. Q and x
are unchanged by the scaling.

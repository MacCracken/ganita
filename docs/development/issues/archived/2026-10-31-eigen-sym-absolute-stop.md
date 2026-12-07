# `ganita_mat_eigen_sym` is accurate only to about 1e-12·max|a| — its Jacobi stop is absolute, so a matrix whose off-diagonal coupling is below that line comes back as its own diagonal

**Status:** ✅ **RESOLVED in 1.3.0.** Repro 2 → 0, both witnesses to the correctly rounded bits. As proposed:
after the classical phase (rotate the largest |a_pq| down to 1e-12·max|a|), `ganita_mat_eigen_sym` runs row-cyclic
sweeps that rotate every pair with |a_pq| > 2^-52·√|a_pp|·√|a_qq|, the Demmel–Veselić relative criterion, until a
sweep rotates nothing (`_linalg_eig_relative`). A pair with a zero diagonal entry is judged against 2^-52·max|a| so the
iteration still ends; the 100·n² rotation budget covers both phases. The doc comment now states the rule the code
applies. Measured on 3,000 random symmetric matrices (2×2 to 11×11, a third graded): every eigenvalue bit unchanged,
the worst residual max|A·v − λ·v|/max|a| 5.3e-13 → 4.5e-16, 0–14 extra rotations. Regression group in
`tests/ganita.tcyr` (1.3.0); both witnesses fail it with the second phase removed.
**Originally:** 🔴 OPEN.
**Placement:** unpinned.
**Discovered:** 2026-10-31, by hisab 3.4.0's audit (`eigen_symmetric` wraps this function).
**Severity:** Medium. Finite symmetric input, success status, eigenvalues off by up to
1e-12·max|a| and eigenvectors arbitrary within the unresolved block; no error is reported.
**Affects:** ganita 1.2.15 (`src/`, and the fold in cyrius 6.7.9). The stopping rule is older.

## Summary

The sweep stops when the largest off-diagonal entry is below
`eig_tol = LINALG_EPS · _linalg_mat_scale(m)` = 1e-12 times the largest |a_ij| of the input
(`src/linalg.cyr`, `ganita_mat_eigen_sym`). That is an absolute threshold on every pair, so a pair
(p, q) whose coupling a_pq is small against max|a| but large against its own diagonal is never
rotated: the eigenvalues it shifts keep an error of order a_pq, and the vectors stay e_p, e_q
instead of mixing.

| input | exact eigenvalues | returned (status = rotations) |
|---|---|---|
| [[1, e], [e, 1]], e = 1e-13 | 1 − e, 1 + e (450 ulp from 1); vectors (1, ±1)/√2 | (1, 1), 0 rotations; identity vectors |
| diag(1e6) ⊕ [[1, 1e-7], [1e-7, 1]] | 1e6, 1 ± 1e-7 | (1e6, 1, 1), 0 rotations |

The doc comment says "Converges when the largest off-diagonal < LINALG_EPS"; the code compares
against LINALG_EPS times the largest |a_ij|, so the doc and the code disagree as well.

## Reproduction

`repros/2026-10-31-eigen-sym-absolute-stop.cyr` checks both witnesses and a control
([[2, 1], [1, 2]] → 1, 3). The exit code is the number of rows whose sorted eigenvalues are not
within 4 ulp of the exact ones (rational here, computed with python3 Fraction and rounded once).

```
cyrius build docs/development/issues/repros/2026-10-31-eigen-sym-absolute-stop.cyr /tmp/eigabs
/tmp/eigabs; echo "exit=$?"      # -> 2 on 1.2.15 (src/ and the cyrius 6.7.9 fold); the control is ok
```

## Proposed fix (not prototyped)

Rotate a pair whenever |a_pq| > u·√(|a_pp|·|a_qq|) (the Demmel–Veselić relative criterion, as
LAPACK's one-sided Jacobi uses), not against max|a|. Jacobi with that stop computes the eigenvalues
of a symmetric matrix to high relative accuracy whenever it is well conditioned after diagonal
scaling, and it costs at most a few more sweeps: both witnesses converge in one rotation each. A
pair with a zero diagonal entry needs the absolute fallback (|a_pq| > u·max|a|) so the iteration
still ends. And fix the doc comment to state the criterion the code applies.

## Consumer-side workaround

hisab can answer the same matrices with its own `eigen_qr` (tridiagonalisation and implicit QR),
which the audit found bit-exact on both witnesses.

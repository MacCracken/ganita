# `ganita_f64_pow_cr` gives 1 for pow(sNaN, ±0) and pow(+1, sNaN) — open

**Status:** ✅ **RESOLVED in 1.5.1.** Repro 5 → 0. `ganita_f64_pow_cr` and `ganita_f32_pow_cr` return a signalling
operand quieted, sign and payload kept, for pow(sNaN, ±0) and pow(+1, sNaN); a quiet NaN still gives 1. The test is in
ganita's own `src/crmath_api.cyr`, the binary32 one on the binary32 bits before the widening, and the vendored tier is
not re-vendored. Every other result keeps 1.5.0's bits, and plain `ganita_f64_pow` keeps C99 Annex F's 1. Regression
group in `tests/ganita.tcyr` (1.5.1). The repro gained its verdict (the exit code); its calls and output are as filed.
**Originally:** 🟡 OPEN — reproduced on ganita 1.5.0, cyrius 6.7.18, 2026-12-09.
**Placement:** Unplaced — filed by bhava for triage.
**Discovered:** 2026-12-09, bhava's re-pin to kimiya 2.0.2 (bhava ADR 010 Decision 6).
**Severity:** Low.

## Summary

`_gcr_pow_cases` returns 1 for pow(x, ±0) and pow(+1, y) before any NaN test (`src/crmath.cyr:1521–1523`), so a
signaling NaN there gives 1, where IEEE 754-2019 §9.2.1, glibc 2.44 and kimiya 2.0.2 give a quiet NaN.
`_gcr_api_quiet` (since 1.3.2) quiets every other signaling result; these two never reach it as a NaN. The binary32
form does the same even after a re-vendor, since widening quiets the signaling NaN before pow sees it.

## Reproduction

[`repros/2026-12-09-pow-cr-gives-1-for-a-signaling-nan.cyr`](../repros/2026-12-09-pow-cr-gives-1-for-a-signaling-nan.cyr) (run from the repository root): `ganita_f64_pow_cr` at
(0x7FF0000000000001, +0), (0xFFF4000000000ABC, −0) and (+1, sNaN) gives 0x3FF0000000000000; `ganita_f32_pow_cr` at
(0x7F800001, +0) and (+1, 0x7F800001) gives 0x3F800000. Quiet-NaN controls give 1, as §9.2.1 says.

## Proposed fix

A request to revisit G-17 in light of kimiya 2.0.2: re-vendor the `_cr` tier from kimiya 2.0.2, which tests for a
signaling operand before those two rules, and add a bit test before the binary32 widening (bhava's is `_bhv_cr_powf`,
`src/crf32.cyr`). Plain `ganita_f64_pow` follows C99 Annex F by design; that is ganita's call.

## Consumer-side workaround

bhava vendors kimiya 2.0.2 and keeps its binary32 test; a later swap to ganita's tier (bhava's ledger L1) needs this fixed
or the test back in bhava's f64 pow.

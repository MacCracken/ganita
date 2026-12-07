# Scope request: the special functions (lgamma, erf / erfc, the incomplete gamma and beta) are in neither ganita's scope nor its out-of-scope list — open

**Status:** ✅ **DECIDED in 1.3.0: in scope, later.** The roadmap lists the special functions (lgamma, erf / erfc,
the incomplete gamma and beta, beta) as in scope for ganita. They arrive as a module seeded from pramana's
`src/special.cyr`, with its ADR 009 bounds and MPFR rows, when a second consumer needs them; that is pramana's own
suggestion. Until then pramana owns them (ledger L8). The correctly rounded tier they stand on ships in 1.3.0
(`2026-11-09-correctly-rounded-exp-sin-cos-hypot.md`, ADR 0006), so a later move needs no new primitives.
**Originally:** 🟡 OPEN (a scope question, not a defect), 2026-11-15, against ganita 1.2.15.
**Raised:** 2026-11-15, by pramana's Rust → Cyrius port (its port plan §1.3, the review of ganita in this repo).
**Reporter:** pramana 2.0.0 port (conversion ledger L8; `pramana/docs/development/pramana-port-plan.md` §10).
**Severity:** **Low.** Nothing is missing that pramana can't carry itself. The question is where these functions
live once a second consumer needs them.

## Summary

ganita has no erf, erfc, gamma, lgamma, beta or incomplete gamma or beta functions (`src/math_advanced.cyr`). They are
named neither in `docs/development/roadmap.md`'s scope nor in its "Out of scope" list. pramana, the statistics
library, needs all of them: every distribution's cdf, every p-value and every Bayesian update goes through them. It
writes them in its own `src/special.cyr`, to accuracy bounds that its ADR 009 fixes. Its probe P9 prototyped each one
against MPFR 4.2.2 (`pramana/docs/development/port-parity.md` §6.4–§6.8):

| Function | Bound (ADR 009) | P9 prototype, measured | Rust 1.3.0, worst on pramana's baseline sets |
|---|---|---|---|
| erf, erfc | correctly rounded | correctly rounded on 2,768,518 rows, CORE-MATH's worst cases included | 0.82 / 2.49 ulp |
| `normal_cdf` | ≤ 1 ulp | ≤ 0.5 ulp on 1,246,809 rows | 1,590 ulp |
| `ln_gamma`, x > 0 | ≤ 2 ulp | ≤ 1.31 ulp on 1,675,000 rows | 4.3×10¹³ ulp beside 1 and 2 |
| `gamma_inc` P, Q | ≤ 4 ulp | ≤ 1.0 ulp on 360,400 rows | 485 ulp |
| `beta_inc` I, 1 − I | ≤ 8 ulp | ≤ 0.51 ulp on 214,744 rows | 583 ulp |

They stand on correctly rounded primitives (the tier this repo's
`2026-11-09-correctly-rounded-exp-sin-cos-hypot.md` asks for) and a double-double toolkit.

## Ask

**Decide the scope:** either list special functions as in scope, as a module seeded from pramana's `src/special.cyr`
when a second consumer needs them, or list them as out of scope, so that they stay in pramana and consumers depend on
pramana. pramana's suggestion is the first, with the second consumer as the cue: a physics or signal library needing
erfc or lgamma would be one.

## Meanwhile

pramana owns them in `src/special.cyr` (ledger L8, `UPSTREAM(L8)`). If ganita takes them, pramana converts and re-runs
its MPFR reference rows (`*.ref.tsv`) against ganita's functions; the ADR 009 bounds come with them.

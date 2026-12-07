# ganita — Roadmap

> Milestone plan through v1.0. State lives in [`state.md`](state.md);
> this file is the sequencing — what ships, in what order, against
> what dependency gates.

ganita is past 1.0 as a *version number* (1.0.0 was the carve out of cyrius
stdlib on 2026-06-10) but has never had a **frozen API**. That is what the
milestones below are for: the deprecated `_compat` surface has to go, and the
canonical surface has to be worth freezing before the ecosystem re-pins onto it.

## v1.0-freeze criteria

The point at which `ganita_*` becomes load-bearing and cannot change.

- [x] Public API documented — every exported fn has a doc comment (`cyrius audit` exits 0)
- [x] Security audit pass filed in [`docs/audit/`](../audit/)
- [x] Runnable examples for the public surface, gated by CI ([`docs/examples/`](../examples/))
- [x] At least one downstream consumer green (cyrius, via the `dist/ganita.cyr` fold)
- [x] CHANGELOG complete from 1.0.0 onward
- [x] Benchmark baseline captured (`scripts/bench-history.sh` → `bench-history.csv`)
- [ ] **Test coverage adequate for the surface area** — `cyrius coverage` reports
      100 % (142/142 at 1.2.12, 180/180 at 1.3.0; it counts references since cyrius 6.6.8), and every
      public fn and every `_compat` alias is now called by name. Counted on word
      boundaries with private helpers included the repo is at 93 % (229/246 at 1.3.0, the vendored
      crmath kernels reported but not counted). The
      floor is a floor, not the target: what is still dark is private helpers
      (`_f64_is_*`, the pow core's pieces, four older linalg helpers) reached only
      through their callers.
- [ ] **`_compat.cyr` removed** — 55 aliases still ship (53 legacy names plus
      `f64_cbrt` and `f64_tan`, which arrived with their functions), and they are
      exported into cyrius's stdlib namespace by the fold. Needs the consumers to
      re-pin first.
- [ ] **The fuzz harness does something** — `tests/ganita.fcyr` is a `cyrius init`
      scaffold that fuzzes nothing, so the CI gate that runs it is vacuous.
- [ ] **`ganita_mat_get`/`_set` bounds policy decided and recorded as an ADR** —
      they are unchecked by design (they sit in every inner loop), which is a
      defensible choice, but freezing the API means freezing that choice.

## Milestones

### M0 — Carve (1.0.0) — ✅ shipped 2026-06-10

`matrix` + `linalg` moved whole out of cyrius stdlib; the advanced half of
`lib/math.cyr` split out as `math_advanced`. `mat_*` → `ganita_mat_*`, with
`_compat.cyr` bridging the legacy names. cyrius v6.1.26.

### M1 — The f32 tier (1.1.0 – 1.2.0) — ✅ shipped 2026-09-01

27 `ganita_f32_*` helpers so f32 consumers (the *ranga* image-processing port)
stop paying a widen-op-narrow round trip, ending with native single-precision
`add`/`sub`/`mul`/`div` at 1.2.0. Along the way: test suites for the f32 and
linalg tiers (0/23 and 2/26 referenced, respectively, before), and the
`ganita_f64_pow` domain fix.

### M2 — Hardening (1.2.1 – 1.2.3) — ✅ shipped 2026-09-07

Toolchain 6.6.0; the `mat_least_squares` null write closed and every internal
allocation checked (1.2.2); then the full P(-1) sweep — audit, refactor,
optimization, security policy, runnable examples, benchmark baseline. Both open
filings in `docs/development/issues/` closed. See
[`docs/audit/`](../audit/) for the findings.

### M3 — Coverage to the surface area (1.3.x)

_Gate: nothing external._

> 1.3.0 itself became the consumer-filings release (below): the cyrius 6.7.18 pin, every open
> filing closed, and the correctly rounded tier. The fuzz harness this milestone names (G-1) is
> still open and moves to a 1.3.x patch.

Close the real coverage gaps rather than the reported percentage. When this
milestone was written `math_advanced.cyr` was 4/13, the largest untested public
surface in the repo, and exactly the module whose defects have historically been
*silent* — `f64_pow` returned NaN for every non-positive base for four releases.
Releases 1.2.4–1.2.11 have since covered all 15 of its public functions by name,
with accuracy sweeps against an mpmath oracle behind the rows. What remains here
is the fuzz harness: replace `tests/ganita.fcyr` with one that drives the real input surface:
ganita takes no external input, so the thing to fuzz is the argument space —
dimensions, indices, and bit patterns.

### 1.3.0 — The consumer filings and the correctly rounded tier — ✅ shipped 2026-12-07

Toolchain 6.7.5 → **6.7.18**. All eleven filings of 2026-10-31 – 2026-11-16 closed:
eigen_sym's relative stop, qr / least_squares near DBL_MAX, pow(−1, huge), gaussian_elim's
tolerance over A alone, allocation-free `lu_solve` / `cholesky_solve` and the new
`ganita_mat_inv_into`, exact `ganita_f64_fmod` / `ganita_f32_fmod`, the opt-in
`ganita_f64_tanh_fast` ([ADR 0007](../adr/0007-tanh-fast-is-opt-in.md)), the correctly rounded
`_cr` tier in f64 and f32 with ganita's own asin ([ADR 0006](../adr/0006-correctly-rounded-tier-is-opt-in.md)), and the
special-functions scope decision (in scope, later: see *Scope* below).

### M4 — Freeze the surface (1.4.0 → v1.0-freeze)

_Gate: consumers re-pinned off the legacy names._

Delete `_compat.cyr`. Record the `mat_get`/`mat_set` bounds policy as an ADR.
Re-fold into cyrius and confirm the stdlib namespace carries only `ganita_*`.

## Scope decisions

- **Special functions — in scope, later** (decided at 1.3.0 on pramana's request,
  [`2026-11-15-special-functions-scope-request`](issues/archived/2026-11-15-special-functions-scope-request.md)).
  lgamma, erf / erfc, the incomplete gamma and beta functions and beta belong in ganita. They arrive
  as a module seeded from pramana's `src/special.cyr`, with its ADR 009 accuracy bounds and MPFR
  rows, when a **second** consumer needs them (a physics or signal library needing erfc or lgamma
  would be one). Until then pramana owns them. The correctly rounded primitives they stand on
  ship in 1.3.0.

## Out of scope

Deliberately not in ganita, so that nobody adds them by accident:

- **Sparse matrices.** ganita is dense, row-major, one heap block. A sparse tier
  is a different data structure with a different API and belongs in its own carve.
- **Complex numbers.** Every value here is an f64 or f32 bit pattern. Complex
  eigenvalues are the reason `ganita_mat_eigen_sym` is *symmetric*-only.
- **Iterative solvers** (CG, GMRES) and **preconditioners**. Direct methods only.
- **Threading or SIMD.** stdlib has `simd.cyr` and `thread.cyr`; a consumer that
  needs them can build on ganita rather than ganita depending on them.
- **Complete pivoting.** Partial pivoting only — the O(n³) column search per step
  buys nothing for the use cases in the ecosystem.
- **Arbitrary precision.** f64 and f32, nothing else.

---

## Later — recorded at the 6.7.5 pin (W2, 2026-10-08)

1.2.15 is the pin and `dist/` only (the W2 stdlib wave: every fold moves to 6.7.5, carrying its
high items — ganita had none open). Placed here for later:

- **G-1 — a real fuzz harness** (M3, now 1.3.x). `tests/ganita.fcyr` is still the scaffold.
- **G-2 — delete `_compat.cyr`** (M4). 55 aliases, exported into cyrius's stdlib by the fold;
  the consumers re-pin first.
- **G-3 — the `ganita_mat_get` / `_set` bounds policy as an ADR** (M4).
- **G-4 — coverage to the surface area.** The tool says 180/180 (1.3.0); on word boundaries with
  private helpers it is 229/246 (93 %), and the dark ones are private helpers reached only through
  callers.
- **G-6 — the correctly rounded tier's gaps** (1.3.0). No correctly rounded acosh or atan yet (asin, which
  no sibling had either, is ganita's own in 1.3.0, from kimiya's acos pieces). When a sibling tags a fix to a vendored
  function, re-run `scripts/vendor_crmath.py` against the new tag.
- **G-7 — route `ganita_f64_tanh` through `ganita_f64_tanh_fast`?** The opt-in form measured more
  accurate (1.33 ulp worst against 2.09) as well as faster, but adopting it changes every tanh bit for
  every consumer ([ADR 0007](../adr/0007-tanh-fast-is-opt-in.md)). A decision, not a defect.
- **G-5 — `_f64_rem_pio2` is a stdlib-private dependency** ([ADR 0003](../adr/0003-tan-uses-stdlib-rem-pio2.md)).
  It is still a plain `fn` in 6.7.5's `lib/math.cyr`, and cyrius's W2 notes say it must not become
  `private` in 6.7.6. If cyrius ever restricts it, ganita needs a public reducer from cyrius or
  its own copy.
- **Optional 6.7.x adoption, each only where it makes the code clearer.** A patch: the 62 private
  bit-pattern knobs (61 in `math_advanced.cyr` — `_F64_TINY`, the `_GK_*` / `_GP_*` coefficients,
  … — and `_LINALG_MACH_EPS`) as `const` (none is written or address-taken; it raises the
  toolchain floor to 6.7.2), `: bool` on the six private `_is_` predicates, and if-expressions in
  the select-a-value branches. A minor: `GANITA_MAT_MAX_ELEMS` as a `const` and `: bool` on
  `ganita_mat_is_symmetric` and its `mat_is_symmetric` alias (public names change kind).

## Moving the cyrius pin (done at 1.2.7: 6.6.4 → 6.6.7; at 1.2.8: → 6.6.9; at 1.2.9: → 6.6.10; at 1.2.10: → 6.6.11; at 1.2.11: → 6.6.12; at 1.2.12: → 6.6.15; at 1.2.14: → 6.6.18; at 1.2.15: → 6.7.5; at 1.3.0: → 6.7.18)

**1.3.0 moved it to `cyrius = "6.7.18"`** by the same sequence, before any source change: the pin,
`cyrius deps`, `cyrius lib sync --full --relock` (113 files, 86 changed against 6.7.5, none added
or removed, byte-identical to the 6.7.18 snapshot), and the full gate green on 1.2.15's own source,
1,248 assertions. The local `~/.cyrius/versions/6.7.18` matched the published tarball (`lib/` and
`cycc` identical; only helper scripts in `bin/` differ). `_f64_rem_pio2` is still a plain `fn` in
6.7.18's `lib/math.cyr` (G-5).

**1.2.15 moved it to `cyrius = "6.7.5"`** by the same sequence, before any other change: the pin,
`cyrius deps`, `cyrius lib sync --full --relock` (113 files, byte-identical to the 6.7.5 snapshot,
which was written from the 6.7.5 tag), and the full gate green on 1.2.14's own source. No new
error or warning. `dist/ganita.cyr` changes only its version header.

**1.2.12 moved it to `cyrius = "6.6.15"`** by the same sequence, before any `src/` change. The
gate was green on 1.2.11's own source, 844/844. `lib/` is the 112-file 6.6.15 snapshot: 16 files
changed and `tls_hostid.cyr` is new. Two things to know for the next bump:
- **Vendor from the release tarball.** The local `~/.cyrius/versions/6.6.15` was an in-flight
  build reporting the same version string, with a different `cycc` and 6 different `lib/` files.
  Vendoring from it would have failed CI's lib-parity step.
- **`f64_le` / `f64_ge` / `f64_trunc` became compiler builtins at 6.6.13.** ganita's calls are
  unchanged, but a future pin that drops the builtins would need them back from `math.cyr`.

**1.2.11 moved it to `cyrius = "6.6.12"`** by the same sequence, before any `src/`
change: the pin, `cyrius lib sync --full` (111 files, 22 changed, `lib/math.cyr` not
among them), `cyrius deps` to re-lock, and the full gate green on 1.2.10's own source.
Verified against the published release tarball in an isolated `CYRIUS_HOME`. From
1.2.11 ganita's tangent calls stdlib math's private `_f64_rem_pio2`, so a future pin
bump that renames it fails to compile: see
[ADR 0003](../adr/0003-tan-uses-stdlib-rem-pio2.md).

**1.2.10 moved it to `cyrius = "6.6.11"`** by the same sequence (`lib/` re-vendored to the
111-file 6.6.11 snapshot, `dist/` regenerated), and raised `cyrius coverage --min` 98 → 100
in the same commit: the 6.6.11 tool excludes the entry point `main`, and older pins still
count it (139/141), so the floor and the pin move together.

**1.2.9 moved it to `cyrius = "6.6.10"`** by the same sequence (`lib/` re-vendored to the
111-file 6.6.10 snapshot, `dist/` regenerated).

**1.2.8 moved it again, to `cyrius = "6.6.9"`**, by the same sequence (`lib/` re-vendored
to the 111-file 6.6.9 snapshot, `dist/` regenerated). ⚠ From cyrius 6.6.10 a float
builtin's result is a FLOAT operand of `+ - * /` (it was an integer one), so ganita's
source keeps every builtin result out of those operators — see `_gn_pow_pos`.

**Done at 1.2.7 — the pin moved straight to `cyrius = "6.6.7"`** (the sequence below,
followed as written: `lib/` re-vendored to the 111-file 6.6.7 snapshot, `dist/`
regenerated). The notes are kept for the next bump. Nothing had to change first in
ganita's own source — but the bump is **not** a one-line edit here, see *Verify* below.

**What was checked** (7 `.cyr` under `src/`; vendored `lib/` excluded):

- **Windows write corruption: not a ganita exposure.** `O_APPEND` / `O_TRUNC` appear **47
  times, every one inside the vendored `lib/` fold, zero in `src/`**. ganita opens no files
  at all — no `file_open` / `sys_open` / `file_read_all` / `file_exists` call site in
  `src/`. It is pure computation over caller-supplied buffers.
- **No shape the new refusals catch.** Zero `struct` declarations in `src/`, so no
  struct/vector copy, no by-value struct parameter, no struct-valued return or top-level
  struct call. No `async fn`, no `operator` fn, no SIMD-returning fn (ganita's vector work
  is all memory-form: `f64v_*(dst, a, b, n)` over pointers, never a vector-typed value
  crossing a fn boundary), no fn mixing pair and scalar returns.
- **Also clean:** no `var` inside a top-level block (zero top-level `{` / `if (` / `while (`
  at column 0), no raw `SYS_STATFS`, no `lib/regression.cyr` consumer, no `vec_*` of
  ganita's own, no symlink in `lib/`. The only duplicate top-level global is `var r = main();`
  in `src/main.cyr` and `src/test.cyr` — two separate entry files that are never co-linked,
  so the new "a global declared in two co-linked files wins everywhere" rule does not reach it.
- **Platform:** CI is `ubuntu-latest` only, no `CYRIUS_TARGET_*` branch in `src/`.

**What it gains:** 6.6.5's aggregate-layout fix (the fn-local slot layout has been silently
wrong since 5.8.17 — for a repo whose whole job is dense numeric layout this is the one to
want), the three corrected ENTRY stack bases, and 6.6.6's nine new refusals.

**Verify after bumping — the lib-parity gate makes this a two-step change.**
`.github/workflows/ci.yml` runs `diff -rq lib "$HOME/.cyrius/versions/${CYRIUS_VERSION}/lib"`
and fails on any difference. ganita vendors the **whole 104-file stdlib snapshot**, so
bumping the pin without re-vendoring turns CI red immediately. Sequence: bump the pin →
`cyrius deps` → `cyrius lib sync --full` → commit the refreshed `lib/` → `cyrius build` →
`cyrius test` → `cyrius distlib --all` to regenerate `dist/ganita.cyr` (the version-consistency
gate checks the `# Version:` header in every bundle).

⚠ The refreshed `lib/` will carry the 6.6.6 `sigil.cyr` and `mabda.cyr`, whose shipped dist
does **not** pass `cyrfmt --check`. That is harmless here — ganita's format gate loops over
`src/*.cyr tests/* docs/examples/*.cyr` and never touches `lib/`. Do **not** "fix" it in the
fold; per the ecosystem rule the repair belongs in the sigil and mabda source repos.

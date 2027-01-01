# Contributing to ganita

## Development

1. Install the Cyrius toolchain. The pin in `cyrius.cyml` (`[package].cyrius`) is the
   single source of truth — CI reads it from there and no version is hardcoded in YAML.
   `bash scripts/install-cyrius.sh` (from the repo root) is how CI installs it (1.3.1): it
   checks the release's Ed25519-signed `SHA256SUMS` against a pinned key and the x86_64
   Linux tarball against `SHA256SUMS`, then runs the installer from inside that tarball,
   into `$CYRIUS_HOME` (default `~/.cyrius`).
2. `cyrius deps` — resolve dependencies (ganita declares stdlib leaves only).
3. `cyrius build src/main.cyr build/ganita` — the smoke entry point; it exits **42**.
4. `cyrius test` — runs `[build].test` plus every `tests/*.tcyr`.

## What the gate checks

`.github/workflows/ci.yml` is the contract; where this list and ci.yml disagree, ci.yml
wins. Before opening a PR, run its steps locally:

```sh
git ls-files -- '*.pyc' '*.pyo' '*__pycache__*'   # none that still exists on disk
cyrius version                # "manifest-pin: <pin>", with no drift note
cyrius version --project      # = VERSION, as are the CHANGELOG heading and every dist/ header
cyrius deps
# the warning gate's self-test: a probe with one unreachable call to an undefined
# function must build with a warning that '(^|[[:space:]])warning:' matches
diff -rq lib ~/.cyrius/versions/<pin>/lib     # lib/ is the pinned snapshot, file for file
for f in src/*.cyr tests/*.tcyr tests/*.bcyr tests/*.fcyr docs/examples/*.cyr; do
    cyrius fmt "$f" --check   # one file per call: cyrfmt reads only argv[1]
done
cyrius lint src/*.cyr         # always exits 0; gate on its counts: 0 warnings, 0 untracked deferrals
cyrius vet src/main.cyr       # "N deps, 0 untrusted, 0 missing"
cyrius build src/main.cyr build/ganita && ./build/ganita   # zero warnings; exits 42
cyrius test                   # zero warnings, here and in the next four
CYRIUS_RELEASE=1 cyrius test && CYRIUS_RELEASE=1 cyrius fuzz   # the same rows in the optimized build
cyrius test -D CYRIUS_POISON  # every alloc() redzoned: a write past a block exits 86
cyrius test --bounds          # a[i] subscripts bounds-checked (not raw load64/store64)
cyrius fuzz --poison          # the seeded harness, redzones swept after every call
cyrius bench
cyrius coverage --min 100     # the floors of ci.yml's two coverage steps,
./scripts/coverage-honest.sh 100  # which only ever ratchet up
cyrius distlib --all --check && cyrius distlib --all && git diff --exit-code -- dist/
python3 -I -B scripts/notice_check.py   # Sun's notices, in src/ and dist/ as in LICENSE-THIRD-PARTY
./scripts/consumer-check.sh /tmp/consumer-check
cyrius build --no-deps tests/ganita_raw_include.tcyr /tmp/raw && /tmp/raw   # zero warnings
cyrius build --no-deps tests/crmath.tcyr /tmp/crmath && /tmp/crmath > /dev/null   # zero warnings
cyrius build --no-deps tests/crmath_wide.tcyr /tmp/wide && /tmp/wide > /dev/null   # zero warnings
for f in docs/examples/*.cyr; do  # each builds with zero warnings and exits 0
    cyrius build --no-deps "$f" /tmp/example && /tmp/example > /dev/null || echo "FAIL $f"
done
for f in docs/development/issues/repros/*.cyr; do  # the same, built without --no-deps
    cyrius build "$f" /tmp/repro && /tmp/repro > /dev/null || echo "FAIL $f"
done
python3 -I -B scripts/oracle/sum_verify.py --calls 200000 --targets elf   # the exact sums
python3 -I -B scripts/oracle/mpfr_ref.py   # the MPFR oracle's self-checks (needs libmpfr)
python3 -I -B scripts/oracle/gen_crmath_tests.py . --check   # tests/crmath.tcyr is current
# src/crmath*.cyr against their sha256 record, and with the sibling repos checked out
# beside this one, against what their tags give
python3 -I -B scripts/vendor_crmath.py . --check
# the steps with two and three f64s: the suite's reference rows, and every bound in src/crmath_wide.cyr's comments
python3 -I -B scripts/oracle/wide_verify.py --rows --check
python3 -I -B scripts/oracle/wide_verify.py --calls 200000 --targets elf,release
cyrius audit                  # must exit 0
```

"Zero warnings" means no line matching ci.yml's `WARN_RE`, `(^|[[:space:]])warning:`.
`cyrius build` prints its `compile <src> -> <out>` progress line without a newline, so the
first diagnostic lands on that line, where a `^warning:` pattern never sees it.

ci.yml runs `cyrius audit` (1.3.1), which checks the doc-comment rule below (`cyrius lint`
does not) and reads `tests/` as well as `src/`.

`dist/ganita.cyr` is a build artifact that is nonetheless committed: it is what cyrius
folds into its stdlib as `lib/ganita.cyr` (the sandhi pattern). Regenerate it with
`cyrius distlib --all` and commit the result, or CI fails on the tree diff.

## House rules

- **One change at a time.** Do not bundle unrelated fixes into one commit.
- **Every buffer declaration is a contract**: `var buf[N]` is N *bytes*, not N entries.
- **Test after every change**, not after the feature is done.
- **Do not modify `lib/`** — it is a vendored copy of the pinned stdlib snapshot, and CI
  compares it tree-for-tree against `~/.cyrius/versions/<pin>/lib`. Change the pin and
  re-run `cyrius lib sync --full` instead.
- **Do not hand-edit the generated files.** `src/crmath.cyr` and `src/crmath_data.cyr` come
  from `scripts/vendor_crmath.py` (sibling code at its git tags), and `tests/crmath.tcyr`
  from `scripts/oracle/gen_crmath_tests.py` (MPFR). Change the generator and regenerate;
  each file's header gives the command. The rows of `tests/crmath_wide.tcyr` between its two
  marks are `scripts/oracle/wide_verify.py --rows`'s.
- **New public functions need a doc comment on the line immediately above `fn`.** A
  section banner documents only the first function beneath it; `cyrius audit` counts the
  rest as undocumented, and it audits `tests/` as well as `src/`.
- Assertions should pin **properties** (`A·A⁻¹ = I`, `Qᵀ·Q = I`, `Σλ = trace`) rather than
  transcribed output, so they survive a reimplementation. Where practical, verify a new
  assertion discriminates by mutating the code it covers and watching it fail.

## Versioning

`VERSION` at the repo root is the source of truth. `cyrius.cyml` interpolates it, the
CHANGELOG heading must match it, and every `dist/*.cyr` header must match it — CI checks
all four agree.

## License

GPL-3.0-only. `LICENSE-THIRD-PARTY` names the code that is not ganita's own, with each notice word for word; the
same notices stand in `src/`, above that code.

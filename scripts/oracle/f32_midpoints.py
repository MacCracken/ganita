"""Enumerates the binary32 midpoints of ganita's thirteen one-argument correctly rounded functions over all 2^32
inputs, checks each against MPFR, and writes scripts/oracle/f32_midpoints.tsv.

    python3 -I -B scripts/oracle/f32_midpoints.py                     # every function, all 2^32 patterns each
    python3 -I -B scripts/oracle/f32_midpoints.py --only tan,tanh     # a subset (printed, the TSV untouched)
    python3 -I -B scripts/oracle/f32_midpoints.py --only atan --merge # a subset, its rows replaced in the TSV
    python3 -I -B scripts/oracle/f32_midpoints.py --jobs 12 --work DIR

The binary32 tier (src/crmath_api.cyr) narrows the correctly rounded binary64 value y = RN64(f(x)) to binary32. That
is the correctly rounded binary32 unless y is itself a binary32 midpoint (then f(x) lies on one side of it, or is it,
and only the accurate path can say which). So the midpoint arguments of a one-argument function are a finite list,
and this scan finds all of it: scripts/oracle/f32_midpoints.cyr, built once per function (-D F_<NAME>), walks every
finite pattern in chunks run in parallel processes and prints each argument whose y is a midpoint. Each listed y is
then checked against MPFR's RN64(f(x)) and to be a midpoint, and its correctly rounded binary32 (MPFR at 24 bits) is
recorded: tests/crmath.tcyr asserts the tier gives it at every row. A function whose scan finds none narrows correctly
at every binary32 argument without a tie-break (given its binary64 correct rounding).

The TSV: `count <fn> <n>` per function, then `<fn> <argument bits> <binary64 bits> <binary32 bits>` per midpoint.
sharira (exp, ln, sin, cos, acos; scripts/oracle/midpoints32.tsv) and jantu (exp, log1p, sin, cos;
scripts/oracle/f32_midpoints.tsv) scanned their functions the same way; for those this re-run agrees with their
lists, and expm1, log2, log10, tan, asin, atan and tanh are new here. --merge rescans the --only functions and
replaces just their rows (the others, and the header's lines for the earlier scans, are kept; a header line records
the new scan): how atan joined the 1.3.0 scan at 1.3.1. Stdlib only, besides libmpfr through mpfr_ref.py.
"""
import importlib.util
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
_here = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("mpfr_ref", _here / "mpfr_ref.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

FUNCS = ["exp", "expm1", "ln", "log1p", "log2", "log10", "sin", "cos", "tan", "acos", "asin", "atan", "tanh"]
# Relative cost per pattern (sin, cos and tan take the Payne–Hanek reduction past 2^20): sets the chunk counts.
CHUNKS = {"sin": 96, "cos": 96, "tan": 128}
OUT = _here / "f32_midpoints.tsv"


def f32_mid(b):
    """1 if the binary64 bits b are a binary32 midpoint (src/crmath.cyr's `_gcr_f32_is_mid`, sharira's)."""
    eb = (b >> 52) & 0x7FF
    e = eb - 1023
    if eb == 0 or eb == 0x7FF or e >= 128 or e < -150:
        return 0
    m = (b & 0xFFFFFFFFFFFFF) | (1 << 52)
    s = 28 if e >= -126 else -e - 98
    return int(m & ((2 << s) - 1) == 1 << s)


def main():
    argv = sys.argv[1:]
    root = _here.parents[1]
    work = Path(argv[argv.index("--work") + 1]).resolve() if "--work" in argv else root / "build" / "f32-midpoints"
    jobs = int(argv[argv.index("--jobs") + 1]) if "--jobs" in argv else max(1, (os.cpu_count() or 2) - 2)
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else FUNCS
    merge = "--merge" in argv
    if any(f not in FUNCS for f in only):
        sys.exit(f"f32_midpoints: functions are {', '.join(FUNCS)}")
    work.mkdir(parents=True, exist_ok=True)
    for f in only:
        r = subprocess.run(["cyrius", "build", "-D", "F_" + f.upper(), "scripts/oracle/f32_midpoints.cyr",
                            str(work / f"mid-{f}")], cwd=root, capture_output=True, text=True)
        if r.returncode != 0 or "warning" in (r.stdout + r.stderr):
            print(r.stdout + r.stderr)
            sys.exit(2)
    tasks = []
    for f in only:
        n = CHUNKS.get(f, 32)
        tasks += [(f, (i << 32) // n, ((i + 1) << 32) // n) for i in range(n)]

    def run(t):
        f, lo, hi = t
        r = subprocess.run([str(work / f"mid-{f}"), str(lo), str(hi)], capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"f32_midpoints: {f} [{lo}, {hi}) exited {r.returncode}")
        lines = r.stdout.split("\n")
        hits = [tuple(int(w, 16) for w in ln.split()) for ln in lines if ln.startswith("0x")]
        count = next(int(ln.split()[1]) for ln in lines if ln.startswith("count "))
        assert count == len(hits)
        return f, hits

    t0 = time.time()
    found = {f: [] for f in only}
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        for f, hits in ex.map(run, tasks):
            found[f] += hits
    elapsed = time.time() - t0
    rows = []
    rows_by = {}
    for f in only:
        found[f].sort()
        block = [f"count\t{f}\t{len(found[f])}"]
        for xb, yb in found[f]:
            x = M.from_bits32(xb)
            want64 = M.bits(M.F64[f](x))
            assert want64 == yb, f"{f}(0x{xb:08x}): scan's binary64 {yb:016x}, MPFR's {want64:016x}"
            assert f32_mid(yb), f"{f}(0x{xb:08x}): {yb:016x} is not a midpoint"
            r32 = M.f32_bits(M.F32[f](x))
            block.append(f"{f}\t0x{xb:08x}\t0x{yb:016x}\t0x{r32:08x}")
        rows += block
        rows_by[f] = block
        print(f"{f:6} {len(found[f])} midpoints")
    head = [
        "# GENERATED by scripts/oracle/f32_midpoints.py: do not edit. Every binary32 argument x of a one-argument",
        "# function at which RN64(f(x)) is an exact binary32 midpoint, over all 2^32 patterns (NaN and ±inf skipped);",
        "# each binary64 value checked against MPFR and to be a midpoint, and the correctly rounded binary32 is MPFR's",
        f"# at 24 bits. MPFR {M.VERSION}; scan {elapsed:.0f} s on {jobs} processes, x86_64.",
        "# columns: fn  argument (binary32 bits)  RN64(f(x)) (the midpoint)  RN32(f(x))",
    ]
    if set(only) == set(FUNCS):
        OUT.write_text("\n".join(head + rows) + "\n")
        print(f"wrote {OUT.relative_to(root)} ({elapsed:.0f} s)")
    elif merge:
        old = OUT.read_text().split("\n")
        blocks = {}
        for ln in old:
            if ln and not ln.startswith("#"):
                w = ln.split("\t")
                blocks.setdefault(w[1] if w[0] == "count" else w[0], []).append(ln)
        missing = [f for f in FUNCS if f not in only and f not in blocks]
        if missing:
            sys.exit(f"f32_midpoints: {OUT.name} has no rows for {', '.join(missing)}: scan them too")
        head = [ln for ln in old if ln.startswith("#")]
        head.insert(len(head) - 1, f"# {', '.join(only)}: scanned on its own and merged in, {elapsed:.0f} s on {jobs} "
                    f"processes, MPFR {M.VERSION}, x86_64.")
        body = [ln for f in FUNCS for ln in (rows_by[f] if f in only else blocks[f])]
        OUT.write_text("\n".join(head + body) + "\n")
        print(f"merged {', '.join(only)} into {OUT.relative_to(root)} ({elapsed:.0f} s)")
    else:
        print("\n".join(rows))
        print(f"({elapsed:.0f} s; a subset: {OUT.name} not written)")


if __name__ == "__main__":
    main()

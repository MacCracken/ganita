"""Verify ganita's exact running sums (src/exact_sum.cyr) against Python's whole numbers, bit for bit, on x86_64 and
aarch64.

    python3 -I -B scripts/oracle/sum_verify.py                    # ELF and aarch64 (qemu), about 1,000,000 calls each
    python3 -I -B scripts/oracle/sum_verify.py --targets elf,aarch64,riscv64,pe      # riscv64 by qemu, PE by wine
    python3 -I -B scripts/oracle/sum_verify.py --calls N --seed S --work DIR         # DIR: default build/sum-verify
    python3 -I -B scripts/oracle/sum_verify.py --tamper                              # self-test: must exit 1

A sum is one whole number here, of any length, in units of 2^-149 (GanitaSum32), 2^-298 (GanitaSumProducts) or 2^-1074
(GanitaSum64). Each call's answer comes from it alone: the statuses, the comparisons as the sign of a difference, and
the values read by a rounding written here (`nearest`), which for binary64 must also equal Python's own division of
whole numbers. Nothing is shared with the code under test. Exit status 1 on any wrong answer, 2 on a build or run failure.

The calls come in runs, each on one sum:
- walks: numbers added, taken away, compared and read, with exponents from the whole range or from a narrow band,
  signed zeros, subnormals, the largest numbers, infinities and NaNs; then all of it taken away again in another order,
  which must leave 0;
- frames: one step added many times, as a clock does, read and compared along the way;
- ties: a sum put on, just above or just below the midpoint of two neighbours of the format it is read in, and compared
  with both;
- counts: n at once with n over all of i64, against the product;
- words: 6, 10 or 35 words written into the sum directly, zeros and ones in long runs among them, then read and
  compared: what no program reaches by adding, up to the last bit of the room.
"""
import array
import random
import struct
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# name, words, the exponent of its unit
KINDS = (("sum32", 6, -149), ("sum_products", 10, -298), ("sum64", 35, -1074))
CLEAR, ADD, SUB, CMP, F32, F64, TIMES, LOAD = range(8)
OPS = ("clear", "add", "sub", "cmp", "f32", "f64", "add_times", "words")
M64 = (1 << 64) - 1

DRIVER = r'''
include "lib/syscalls.cyr"
include "lib/string.cyr"
include "lib/alloc.cyr"
include "lib/fmt.cyr"
include "lib/io.cyr"
include "src/exact_sum.cyr"

var A: i64[6];
var B: i64[10];
var C: i64[35];

# One call: op on sum kind with the words x and y; extra holds the words that LOAD writes.
fn sv_call(op, kind, x, y, extra): i64 {
    if (kind == 0) {
        if (op == 0) { return ganita_sum32_clear(&A); }
        if (op == 1) { return ganita_sum32_add(&A, x); }
        if (op == 2) { return ganita_sum32_sub(&A, x); }
        if (op == 3) { return ganita_sum32_cmp(&A, x); }
        if (op == 4) { return ganita_sum32_f32(&A); }
        if (op == 5) { var ra: f64 = ganita_sum32_f64(&A); return load64(&ra); }
        for (var i = 0; i < 6; i += 1) { store64(&A + i * 8, load64(extra + (x + i) * 8)); }
        return 0;
    }
    if (kind == 1) {
        if (op == 0) { return ganita_sum_products_clear(&B); }
        if (op == 1) { return ganita_sum_products_add(&B, x, y); }
        if (op == 2) { return ganita_sum_products_sub(&B, x, y); }
        if (op == 3) { return ganita_sum_products_cmp(&B, x); }
        if (op == 4) { return ganita_sum_products_f32(&B); }
        if (op == 5) { var rb: f64 = ganita_sum_products_f64(&B); return load64(&rb); }
        for (var j = 0; j < 10; j += 1) { store64(&B + j * 8, load64(extra + (x + j) * 8)); }
        return 0;
    }
    if (op == 0) { return ganita_sum64_clear(&C); }
    if (op == 1) { return ganita_sum64_add(&C, x); }
    if (op == 2) { return ganita_sum64_sub(&C, x); }
    if (op == 3) { return ganita_sum64_cmp(&C, x); }
    if (op == 4) { return ganita_sum64_f32(&C); }
    if (op == 5) { var rc: f64 = ganita_sum64_f64(&C); return load64(&rc); }
    if (op == 6) { return ganita_sum64_add_times(&C, x, y); }
    for (var k = 0; k < 35; k += 1) { store64(&C + k * 8, load64(extra + (x + k) * 8)); }
    return 0;
}

fn main(): i64 {
    alloc_init();
    var head: i64[2];
    if (file_read_all("job.bin", &head, 16) < 16) { return 3; }
    var n = head[0];
    var size = 16 + (n * 4 + head[1]) * 8;
    var job = alloc(size + 8);
    if (job == 0 || file_read_all("job.bin", job, size + 8) != size) { return 4; }
    var out = alloc(n * 8);
    if (out == 0) { return 5; }
    for (var i = 0; i < n; i += 1) {
        var p = job + 16 + i * 32;
        store64(out + i * 8, sv_call(load64(p), load64(p + 8), load64(p + 16), load64(p + 24), job + 16 + n * 32));
    }
    if (TAMPER == 1) { store64(out + (n / 2) * 8, load64(out + (n / 2) * 8) ^ 1); }
    if (file_write_all("res.bin", out, n * 8) != n * 8) { return 6; }
    return 0;
}

var sv_status = main();
sys_exit_group(sv_status);
'''

TARGETS = {"elf": ([], "", []), "aarch64": (["--aarch64"], "-aarch64", ["qemu-aarch64"]),
           "riscv64": (["--riscv64"], "-riscv64", ["qemu-riscv64"]), "pe": (["--win"], ".exe", ["wine"])}


def parts(pat, wide):
    """(digits with the sign, exponent) of a pattern: its value is digits · 2^exponent. None for an infinity or a NaN."""
    frac, ebits, emin = (52, 11, -1074) if wide else (23, 8, -149)
    e = pat >> frac & ((1 << ebits) - 1)
    m = pat & ((1 << frac) - 1)
    if e == (1 << ebits) - 1:
        return None
    if e:
        m, e = m | 1 << frac, e - 1
    return (-m if pat >> (frac + ebits) & 1 else m), emin + e


def nearest(total, unit, wide):
    """The pattern of the binary64 (or binary32) number nearest to total · 2^unit, ties to even."""
    digits, emin, emax, ebits = (53, -1074, 1024, 11) if wide else (24, -149, 128, 8)
    sign = 1 << (digits - 1 + ebits) if total < 0 else 0
    a = abs(total)
    if a == 0:
        return 0
    e = max(a.bit_length() + unit - digits, emin)          # the weight of the last bit that is kept
    up = e - unit
    if up <= 0:
        q = a << -up
    else:
        q, rest = divmod(a, 1 << up)
        q += rest > 1 << (up - 1) or (rest == 1 << (up - 1) and q & 1)
    if q == 1 << digits:
        q, e = q >> 1, e + 1
    if q.bit_length() + e > emax:
        return sign | ((1 << ebits) - 1) << (digits - 1)
    if q.bit_length() < digits:
        assert e == emin or up <= 0
        return sign | q
    return sign | ((e - emin + 1) << (digits - 1)) + (q - (1 << (digits - 1)))


def python_f64(total, unit):
    """The same for binary64 by Python's division of whole numbers, which rounds once, to even."""
    try:
        v = total / (1 << -unit)
    except OverflowError:
        v = float("inf") if total > 0 else float("-inf")
    return struct.unpack("<Q", struct.pack("<d", v))[0]


class Job:
    """The calls, and what each must answer, worked out as they are written."""

    def __init__(self):
        self.ops, self.extra, self.want = array.array("Q"), array.array("Q"), array.array("Q")
        self.total = [0, 0, 0]

    def put(self, op, kind, x, y, want):
        self.ops.extend((op, kind, x & M64, y & M64))
        self.want.append(want & M64)

    def clear(self, kind):
        self.total[kind] = 0
        self.put(CLEAR, kind, 0, 0, 0)

    def term(self, kind, x, y=1):
        """x (or x · y for products and counts) in the kind's units, or None."""
        p = parts(x, kind == 2)
        if kind == 1:
            q = parts(y, False)
            if p is None or q is None:
                return None
            return p[0] * q[0] << (p[1] + q[1] + 298)
        return None if p is None else p[0] * y << (p[1] - KINDS[kind][2])

    def add(self, kind, x, y=0, sub=False):
        t = self.term(kind, x, y if kind == 1 else 1)
        if t is not None:
            self.total[kind] += -t if sub else t
        self.put(SUB if sub else ADD, kind, x, y, -2 if t is None else 0)

    def times(self, x, n):
        t = self.term(2, x, n)
        if t is not None:
            self.total[2] += t
        self.put(TIMES, 2, x, n, -2 if t is None else 0)

    def cmp(self, kind, x):
        wide = kind == 2
        p = parts(x, wide)
        if p is None:
            frac, sign = (52, 63) if wide else (23, 31)
            want = -2 if x & ((1 << frac) - 1) else (1 if x >> sign & 1 else -1)
        else:
            d = self.total[kind] - (p[0] << (p[1] - KINDS[kind][2]))
            want = (d > 0) - (d < 0)
        self.put(CMP, kind, x, 0, want)

    def read(self, kind):
        """Both reads, and the comparisons with what was read and its two neighbours."""
        t, unit = self.total[kind], KINDS[kind][2]
        r32, r64 = nearest(t, unit, False), nearest(t, unit, True)
        assert r64 == python_f64(t, unit) or t == 0, (t, unit)
        self.put(F32, kind, 0, 0, r32)
        self.put(F64, kind, 0, 0, r64)
        r = r64 if kind == 2 else r32
        self.cmp(kind, r)
        self.cmp(kind, r + 1)
        if r & (M64 >> 1 if kind == 2 else 0x7FFFFFFF):
            self.cmp(kind, r - 1)

    def load(self, kind, words):
        n = len(words)
        v = sum(w << (64 * i) for i, w in enumerate(words))
        self.total[kind] = v - (1 << 64 * n) if words[-1] >> 63 else v
        self.put(LOAD, kind, len(self.extra), 0, 0)
        self.extra.extend(words)


def pattern(rng, wide, band=None):
    """A pattern of the format: an exponent of the whole range or of band = (from, count), or a special one."""
    frac, top, sign = (52, 2047, 63) if wide else (23, 255, 31)
    r = rng.random()
    s = rng.getrandbits(1) << sign
    if band is None and r < 0.12:
        e = top if r < 0.04 else (0 if r < 0.09 else top - 1)
        return s | e << frac | rng.choice((0, 1, (1 << frac) - 1, rng.getrandbits(frac)))
    e = band[0] + rng.randrange(band[1]) if band else rng.randrange(top)
    m = rng.getrandbits(frac)
    return s | e << frac | rng.choice((m, m, m, m >> frac // 2 << frac // 2, 0))


def walk(job, rng, kind):
    wide = kind == 2
    top = 2046 if wide else 254
    band = None if rng.random() < 0.5 else (rng.randrange(top - 12), 12)
    terms = []
    job.clear(kind)
    for _ in range(rng.randrange(4, 40)):
        x, y = pattern(rng, wide, band), pattern(rng, wide, band) if kind == 1 else 0
        sub = rng.random() < 0.3
        job.add(kind, x, y, sub)
        if parts(x, wide) and (kind != 1 or parts(y, False)):
            terms.append((x, y, sub))
        if rng.random() < 0.5:
            job.read(kind)
        if rng.random() < 0.3:
            job.cmp(kind, pattern(rng, wide, band))
    rng.shuffle(terms)
    for x, y, sub in terms:
        job.add(kind, x, y, not sub)
    assert job.total[kind] == 0
    job.read(kind)


def frames(job, rng, kind):
    wide = kind == 2
    frac, bias = (52, 1023) if wide else (23, 127)
    x = (bias - rng.randrange(3, 12)) << frac | rng.getrandbits(frac)
    y = (bias + rng.randrange(-3, 6)) << 23 | rng.getrandbits(23)
    job.clear(kind)
    for i in range(rng.randrange(50, 600)):
        job.add(kind, x, y if kind == 1 else 0)
        if i % 37 == 0:
            job.read(kind)
    job.read(kind)


def ties(job, rng, kind):
    """The sum at the midpoint of v and the number after it, then off it by one of the smallest units there are."""
    wide = kind == 2 and rng.random() < 0.6                # the format it is read in
    lim = 0x7FEFFFFFFFFFFFFF if wide else 0x7F7FFFFF
    v = rng.choice((rng.randrange(lim), rng.randrange(1 << (52 if wide else 23)), lim, lim - 1, 0, 1))
    m, e = parts(v, wide)
    unit, n = KINDS[kind][2], KINDS[kind][1]
    if 2 * m + 1 << 60 >> 60 != 2 * m + 1 or e - 1 < unit:
        return
    mid = (2 * m + 1) << (e - 1 - unit)
    s = rng.choice((1, -1))
    for d in (0, 1, -1, rng.getrandbits(40), 0):
        words = [(s * mid + d) >> 64 * i & M64 for i in range(n)]
        job.load(kind, words)
        job.read(kind)
        job.cmp(kind, v | (0 if s > 0 else 1 << (63 if kind == 2 else 31)) if wide == (kind == 2) else 0)


def counts(job, rng, kind):
    job.clear(2)
    for _ in range(rng.randrange(1, 9)):
        n = rng.choice((0, 1, -1, 1 << 63, (1 << 63) - 1, rng.getrandbits(64), rng.getrandbits(rng.randrange(1, 64)),
                        -rng.getrandbits(31)))
        n = (n & M64) - (1 << 64) if n >> 63 & 1 else n
        job.times(pattern(rng, True), n)
        job.read(2)


def words(job, rng, kind):
    n = KINDS[kind][1]
    fill = rng.choice((0, M64))
    lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
    w = [rng.choice((0, M64)) if rng.random() < 0.1 else rng.getrandbits(64) for _ in range(n)]
    w = [w[i] if lo <= i <= hi else (fill if i > hi else rng.choice((0, 0, 0, 1 << 63, 1))) for i in range(n)]
    if rng.random() < 0.1:
        w = [0] * (n - 1) + [rng.choice((1 << 63, (1 << 63) - 1, M64, 1))]
    job.load(kind, w)
    job.read(kind)
    x = pattern(rng, kind == 2)
    t = job.term(kind, x) if kind != 1 else job.term(1, x, 127 << 23)
    if t is not None and abs(job.total[kind]) < 1 << (64 * n - 2):     # inside the room
        job.cmp(kind, x)
        job.add(kind, x, 127 << 23 if kind == 1 else 0)
        job.read(kind)


def run(work, target, data, n):
    flags, suffix, runner = TARGETS[target]
    d = work / target
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"driver{suffix}"
    r = subprocess.run(["cyrius", "build", *flags, str(work / "driver.cyr"), str(out)], cwd=ROOT, capture_output=True, text=True)
    log = r.stdout + r.stderr
    if r.returncode or "warning:" in log or not out.exists():
        return f"driver build failed (exit {r.returncode})\n{log}"
    (d / "job.bin").write_bytes(data)
    (d / "res.bin").unlink(missing_ok=True)
    r = subprocess.run([*runner, str(out)], cwd=d, capture_output=True, timeout=600)
    res = (d / "res.bin").read_bytes() if (d / "res.bin").exists() else b""
    (d / "job.bin").unlink()
    if r.returncode or len(res) != 8 * n:
        return f"driver failed (exit {r.returncode}, {len(res)} bytes, want {8 * n})"
    a = array.array("Q")
    a.frombytes(res)
    return a


def main():
    argv = sys.argv[1:]
    val = lambda name, default: argv[argv.index(name) + 1] if name in argv else default
    if any(a.startswith("--") and a not in ("--targets", "--calls", "--seed", "--work", "--tamper") for a in argv):
        sys.exit(__doc__)
    t0 = time.time()
    targets, calls, seed = val("--targets", "elf,aarch64").split(","), int(val("--calls", "1000000")), int(val("--seed", "1"))
    work = Path(val("--work", ROOT / "build/sum-verify")).resolve()
    work.mkdir(parents=True, exist_ok=True)
    (work / "driver.cyr").write_text(DRIVER.replace("TAMPER", "1" if "--tamper" in argv else "0"))
    rng, job, runs = random.Random(seed), Job(), 0
    while len(job.want) < calls:
        family = rng.choice((walk, walk, frames, ties, ties, counts, words, words))
        family(job, rng, rng.randrange(3))
        runs += 1
    n = len(job.want)
    data = array.array("Q", (n, len(job.extra))).tobytes() + job.ops.tobytes() + job.extra.tobytes()
    print(f"sum_verify: {n:,} calls in {runs:,} runs, seed {seed}; {time.time() - t0:.0f} s to write them", flush=True)
    bad = 0
    with ThreadPoolExecutor() as ex:
        for target, got in zip(targets, ex.map(lambda t: run(work, t, data, n), targets)):
            if isinstance(got, str):
                print(f"{target}: {got}")
                sys.exit(2)
            wrong = [i for i in range(n) if got[i] != job.want[i]] if got != job.want else []
            print(f"  {target:8} {n:,} calls, {len(wrong)} wrong")
            for i in wrong[:8]:
                op, kind, x, y = job.ops[4 * i:4 * i + 4]
                print(f"    call {i}: {KINDS[kind][0]}_{OPS[op]}(0x{x:x}, 0x{y:x}) = 0x{got[i]:x}, want 0x{job.want[i]:x}")
            bad += len(wrong)
    print(f"sum_verify: {'FAILED' if bad else 'every answer exact'}; {time.time() - t0:.0f} s")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

"""Hold ganita's steps with two and three f64s (src/crmath_wide.cyr) to what their comments promise, on every target.

    python3 -I -B scripts/oracle/wide_verify.py                     # x86_64, plain and optimized, and aarch64 (qemu)
    python3 -I -B scripts/oracle/wide_verify.py --targets elf,release,aarch64,riscv64,pe     # PE by wine
    python3 -I -B scripts/oracle/wide_verify.py --calls N --seed S --work DIR    # DIR: default build/wide-verify
    python3 -I -B scripts/oracle/wide_verify.py --only mul,sin_dd                # some of the functions
    python3 -I -B scripts/oracle/wide_verify.py --tamper                         # self-test: must exit 1
    python3 -I -B scripts/oracle/wide_verify.py --rows [--check]    # the reference rows of tests/crmath_wide.tcyr

The bounds are read from the doc comments (`promises`), so the text and this test cannot part. What a call must answer
is worked out apart from the code under test:
- sums, products, quotients and roots from whole numbers of any length: every f64 is a whole number of 2^-1074;
- ln, log2, exp, expm1, sin and cos from MPFR at 420 bits, for the exact sum of the parts of the argument.
What loses nothing must be exact, what is rounded once must be the nearest, and the rest must be inside its bound, with
parts as the module's head describes them: each at most half a unit in the last place of the one before it, to one part
in 2^50. Every target must give the same bits, a NaN's sign and payload apart. The arguments are drawn from the whole
range that a comment names and from its two ends, with significands that make carries, ties and cancellation; the angles
come from beside multiples of π/2 too, the nearest f64s to one among them.

`normal` is the formula the module was asked for, a standard normal number from two draws of 32 bits (docs/examples/08):
each must be the f64 nearest to √(−2 ln u)·cos 2πv.

Exit status 1 on any wrong answer, 2 on a build or run failure. Needs libmpfr (MPFR 4.x) through ctypes, and else
Python alone.
"""
import array
import ctypes
import ctypes.util
import math
import os
import random
import re
import struct
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "src/crmath_wide.cyr"
SUITE = ROOT / "tests/crmath_wide.tcyr"
M64 = (1 << 64) - 1
INF, NAN = math.inf, math.nan
MAX = struct.unpack("<d", struct.pack("<Q", 0x7FEFFFFFFFFFFFFF))[0]

DRIVER = r'''
include "lib/syscalls.cyr"
include "lib/string.cyr"
include "lib/alloc.cyr"
include "lib/fmt.cyr"
include "lib/io.cyr"
include "src/exact_sum.cyr"
include "src/crmath_data.cyr"
include "src/crmath.cyr"
include "src/crmath_api.cyr"
include "src/crmath_wide.cyr"

# The normal number of two draws (docs/examples/08-a-formula-rounded-once.cyr).
fn normal(first, second): f64 {
    var part: f64 = 0x3DF0000000000000;
    var half: f64 = 0x3E00000000000000;
    var pi: f64 = 0x400921FB54442D18;
    var pi_rest: f64 = 0x3CA1A62633145C07;
    var h, l = ganita_f64_ln_dd(f64_from(first) * part);
    h = -2.0 * h;
    l = -2.0 * l;
    var long: f64 = f64_sqrt(h);
    var p, q = ganita_f64_two_prod(long, long);
    var long_rest: f64 = ((h - p) - q + l) / (2.0 * long);
    var quarter = (second + 0x20000000) >> 30;
    var turn: f64 = f64_from(second - (quarter << 30)) * half;
    var x, y = ganita_f64_two_prod(turn, pi);
    y = y + turn * pi_rest;
    var c: f64 = 0.0;
    var d: f64 = 0.0;
    if ((quarter & 1) == 0) { c, d = ganita_f64_cos_dd(x, y); } else { c, d = ganita_f64_sin_dd(-x, -y); }
    if ((quarter & 3) >= 2) { c = -c; d = -d; }
    var r, s = ganita_f64_two_prod(long, c);
    return r + (s + (long * d + long_rest * c));
}

fn wv_1(o, a: f64) { store64(o, load64(&a)); }
fn wv_2(o, a: f64, b: f64) { wv_1(o, a); wv_1(o + 8, b); }
fn wv_3(o, a: f64, b: f64, c: f64) { wv_2(o, a, b); wv_1(o + 16, c); }

# One call: its number and six words at p, up to six words of results at o.
fn wv_call(p, o) {
    var op = load64(p);
    var a: f64 = load64(p + 8);
    var b: f64 = load64(p + 16);
    var c: f64 = load64(p + 24);
    var d: f64 = load64(p + 32);
    var e: f64 = load64(p + 40);
    var f: f64 = load64(p + 48);
    if (op == 0) { var s0, e0 = ganita_f64_two_sum(a, b); wv_2(o, s0, e0); return; }
    if (op == 1) { var s1, e1 = ganita_f64_fast_two_sum(a, b); wv_2(o, s1, e1); return; }
    if (op == 2) { var s2, e2 = ganita_f64_two_prod(a, b); wv_2(o, s2, e2); return; }
    if (op == 3) { wv_1(o, ganita_f64_sum3_cr(a, b, c)); return; }
    if (op == 4) { wv_1(o, ganita_f64_sum2_odd(a, b)); return; }
    if (op == 5) { var h5, m5, l5 = ganita_td_norm(a, b, c); wv_3(o, h5, m5, l5); return; }
    if (op == 6) { var h6, m6, l6 = ganita_td_add(a, b, c, d, e, f); wv_3(o, h6, m6, l6); return; }
    if (op == 7) { var h7, m7, l7 = ganita_td_add_f64(a, b, c, d); wv_3(o, h7, m7, l7); return; }
    if (op == 8) { var h8, m8, l8 = ganita_td_mul(a, b, c, d, e, f); wv_3(o, h8, m8, l8); return; }
    if (op == 9) { var h9, m9, l9 = ganita_td_mul_f64(a, b, c, d); wv_3(o, h9, m9, l9); return; }
    if (op == 10) { var hA, mA, lA = ganita_td_div(a, b, c, d, e, f); wv_3(o, hA, mA, lA); return; }
    if (op == 11) { var hB, mB, lB = ganita_td_sqrt(a, b, c); wv_3(o, hB, mB, lB); return; }
    if (op == 12) { var hC, lC = ganita_f64_ln_dd(a); wv_2(o, hC, lC); return; }
    if (op == 13) { var hD, mD, lD = ganita_f64_ln_td(a); wv_3(o, hD, mD, lD); return; }
    if (op == 14) { var hE, mE, lE = ganita_f64_log2_td(a); wv_3(o, hE, mE, lE); return; }
    if (op == 15) { var hF, lF = ganita_f64_exp_dd(a, b); wv_2(o, hF, lF); return; }
    if (op == 16) { var hG, mG, lG = ganita_f64_exp_td(a, b, c); wv_3(o, hG, mG, lG); return; }
    if (op == 17) { var hH, mH, lH = ganita_f64_expm1_td(a); wv_3(o, hH, mH, lH); return; }
    if (op == 18) { var hI, lI = ganita_f64_sin_dd(a, b); wv_2(o, hI, lI); return; }
    if (op == 19) { var hJ, lJ = ganita_f64_cos_dd(a, b); wv_2(o, hJ, lJ); return; }
    if (op == 20) { ganita_f64_sincos_td(a, b, c, o); return; }
    wv_1(o, normal(load64(p + 8), load64(p + 16)));
}

fn main(): i64 {
    alloc_init();
    var head: i64[1];
    if (file_read_all("job.bin", &head, 8) < 8) { return 3; }
    var n = head[0];
    var size = 8 + n * 56;
    var job = alloc(size + 8);
    if (job == 0 || file_read_all("job.bin", job, size + 8) != size) { return 4; }
    var out = alloc(n * 48);
    if (out == 0) { return 5; }
    for (var j = 0; j < n * 6; j += 1) { store64(out + j * 8, 0); }
    for (var i = 0; i < n; i += 1) { wv_call(job + 8 + i * 56, out + i * 48); }
    if (TAMPER == 1) { store64(out + (n - 1) * 48, load64(out + (n - 1) * 48) ^ 1); }
    if (file_write_all("res.bin", out, n * 48) != n * 48) { return 6; }
    return 0;
}

var wv_status = main();
sys_exit_group(wv_status);
'''

TARGETS = {"elf": ([], {"CYRIUS_RELEASE": "0"}, "", []), "release": ([], {"CYRIUS_RELEASE": "1"}, "-release", []),
           "aarch64": (["--aarch64"], {}, "-aarch64", ["qemu-aarch64"]),
           "riscv64": (["--riscv64"], {}, "-riscv64", ["qemu-riscv64"]), "pe": (["--win"], {}, ".exe", ["wine"])}


# ---- f64s as whole numbers ----

def fb(b):
    return struct.unpack("<d", struct.pack("<Q", b & M64))[0]


def bits(x):
    return struct.unpack("<Q", struct.pack("<d", x))[0]


def units(x):
    """A finite f64 as a whole number of 2^-1074."""
    b = bits(x)
    e, m = b >> 52 & 0x7FF, b & 0xFFFFFFFFFFFFF
    v = m if e == 0 else (m | 1 << 52) << (e - 1)
    return -v if b >> 63 else v


def nearest(total, unit=1074):
    """The f64 nearest to total · 2^-unit, ties to even (Python divides whole numbers with one rounding). 0 is +0."""
    try:
        return total / (1 << unit)
    except OverflowError:
        return INF if total > 0 else -INF


def ulp(x):
    """A unit in the last place of x, in units of 2^-1074."""
    return 1 << max((bits(x) >> 52 & 0x7FF) - 1, 0)


# ---- MPFR ----

_m = ctypes.CDLL(ctypes.util.find_library("mpfr") or "libmpfr.so.6")
_P, _L, _I = ctypes.c_void_p, ctypes.c_long, ctypes.c_int
_m.mpfr_init2.argtypes = [_P, _L]
_m.mpfr_set_d.argtypes = [_P, ctypes.c_double, _I]
_m.mpfr_const_pi.argtypes = [_P, _I]
for _f in "log log2 exp expm1 sin cos sqrt".split():
    getattr(_m, "mpfr_" + _f).argtypes = [_P, _P, _I]
for _f in "add mul".split():
    getattr(_m, "mpfr_" + _f).argtypes = [_P, _P, _P, _I]
_m.mpfr_mul_2si.argtypes = [_P, _P, _L, _I]
_m.mpfr_zero_p.argtypes = [_P]
UNIT = 1700                 # what MPFR gives, as a whole number of 2^-1700


def _new(prec):
    v = (ctypes.c_byte * 32)()          # mpfr_t on LP64: _mpfr_prec (long), _mpfr_sign (int), _mpfr_exp, _mpfr_d
    _m.mpfr_init2(ctypes.byref(v), prec)
    return v


def _int(v, unit=UNIT):
    """An mpfr_t as a whole number of 2^-unit, what lies below cut off."""
    if _m.mpfr_zero_p(ctypes.byref(v)):
        return 0
    prec, sign, exp, limbs = struct.unpack("<qi4xqQ", bytes(v))
    n = (prec + 63) // 64
    k = exp - 64 * n + unit
    a = int.from_bytes(ctypes.string_at(limbs, 8 * n), "little")
    a = a << k if k >= 0 else a >> -k
    return -a if sign < 0 else a


_x, _t, _y, _z, _pi = _new(2400), _new(2400), _new(420), _new(420), _new(1500)
_m.mpfr_const_pi(ctypes.byref(_pi), 0)
HALF_PI = _int(_pi, 1400) >> 1      # π/2 in units of 2^-1400


def mpfr(name, *parts):
    """f of the exact sum of the parts, in units of 2^-1700."""
    _m.mpfr_set_d(ctypes.byref(_x), parts[0], 0)
    for p in parts[1:]:
        if p:
            _m.mpfr_set_d(ctypes.byref(_t), p, 0)
            _m.mpfr_add(ctypes.byref(_x), ctypes.byref(_x), ctypes.byref(_t), 0)
    getattr(_m, "mpfr_" + name)(ctypes.byref(_y), ctypes.byref(_x), 0)
    return _int(_y)


def mpfr_normal(first, second):
    _m.mpfr_set_d(ctypes.byref(_x), first * 2.0 ** -32, 0)
    _m.mpfr_log(ctypes.byref(_y), ctypes.byref(_x), 0)
    _m.mpfr_set_d(ctypes.byref(_t), -2.0, 0)
    _m.mpfr_mul(ctypes.byref(_y), ctypes.byref(_y), ctypes.byref(_t), 0)
    _m.mpfr_sqrt(ctypes.byref(_y), ctypes.byref(_y), 0)
    _m.mpfr_set_d(ctypes.byref(_t), second * 2.0 ** -31, 0)
    _m.mpfr_mul(ctypes.byref(_x), ctypes.byref(_t), ctypes.byref(_pi), 0)
    _m.mpfr_cos(ctypes.byref(_z), ctypes.byref(_x), 0)
    _m.mpfr_mul(ctypes.byref(_y), ctypes.byref(_y), ctypes.byref(_z), 0)
    return _int(_y)


# ---- what the comments promise ----

def promises():
    """{name: (relative, beside the angle)}: the exponents of the bounds in src/crmath_wide.cyr's comments."""
    text = SOURCE.read_text(encoding="utf-8")
    out = {}
    for name in "add add_f64 mul mul_f64 div sqrt".split():
        m = re.search(rf"^#   {name} +within 2\^-(\d+) of ", text, re.M)
        assert m, f"{SOURCE.name}: no bound for {name} in the table of the three-part steps"
        out[name] = (int(m.group(1)), None)
    for name in "ln_dd ln_td log2_td exp_dd exp_td expm1_td sin_dd sincos_td".split():
        m = re.search(rf"((?:^#.*\n)+)fn ganita_f64_{name}\(", text, re.M)
        doc = re.sub(r"\n# ?", " ", m.group(1)) if m else ""
        rel = re.search(r"within 2\^-(\d+) of", doc)
        ang = re.search(r"2\^-(\d+)·\|x0\| more", doc)
        assert rel and (ang is not None) == (name[:3] == "sin"), f"{SOURCE.name}: no bound in the comment of {name}"
        out[name] = (int(rel.group(1)), int(ang.group(1)) if ang else None)
    assert "# cos(x0 + x1) in two parts, as ganita_f64_sin_dd." in text
    out["cos_dd"] = out["sin_dd"]
    return out


BOUND = promises()


# ---- arguments ----

def man(r):
    """A significand's 52 bits: any, short, or with long runs."""
    k = r.randrange(10)
    if k < 3:
        return r.getrandbits(52)
    return (r.getrandbits(26) << 26, 0, 1, (1 << 52) - 1, 1 << 51, (1 << 52) - (1 << r.randrange(1, 40)),
            1 << r.randrange(52))[k - 3]


def num(r, lo, hi):
    """±1.m · 2^e, e from lo to hi."""
    return fb(r.getrandbits(1) << 63 | (1023 + r.randint(lo, hi)) << 52 | man(r))


def at(r, lo, hi):
    """A number whose exponent is one that `ends` gives."""
    e = ends(r, lo, hi)
    return num(r, e, e)


def exp_of(x):
    return math.frexp(x)[1] - 1


def near(r, x, lo, hi):
    """A number lo to hi binades from x."""
    return num(r, *(max(-1022, min(1023, exp_of(x) + d)) for d in (lo, hi)))


def half(x, short=0.0):
    """Half a unit in the last place of x, or less by a small share."""
    e = exp_of(x) - 53
    return 0.0 if e < -1074 else math.ldexp(1.0 - short, e)


def two_sum(a, b):
    s = a + b
    bb = s - a
    return s, (a - (s - bb)) + (b - bb)


def in_parts(r, h, n):
    """h with a second (and a third) part as the module's head describes them, at their limit often."""
    out = [h]
    while len(out) < n:
        x = out[-1]
        if x == 0.0 or exp_of(x) < -1000 or r.random() < 0.05:
            out.append(0.0)
        elif r.random() < 0.4:
            d = half(x, short=r.choice((0.0, 2.0 ** -53, 2.0 ** -r.randrange(1, 40))))
            out.append(r.choice((d, -d)))
        else:
            out.append(near(r, x, -54 - r.choice((0, 0, 0, 1, 2, 9, 30)), -54))
    while len(out) < 3:
        out.append(0.0)
    h, m = two_sum(out[0], out[1])
    if n == 2:
        return h, m
    m, t = two_sum(m, out[2])
    return h, m, t


def ends(r, lo, hi):
    """An exponent between lo and hi, at an end often."""
    k = r.random()
    return r.randint(lo, min(hi, lo + 6)) if k < 0.2 else r.randint(max(lo, hi - 6), hi) if k < 0.4 else \
        r.randint(lo, hi) if k < 0.7 else max(lo, min(hi, r.randint(-60, 60)))


def nearest_to_quarters():
    """The f64s m·2^e that lie nearest to a multiple of π/2, for every e: the last convergents of 2^e / (π/2)."""
    out = []
    for e in range(-52, 972):
        n, d = (1 << (1400 + e)) if e >= 0 else 1 << (1400 + e), HALF_PI
        q0, q1 = 0, 1
        while d and q1 < 1 << 53:
            a, rest = divmod(n, d)
            n, d = d, rest
            q0, q1 = q1, a * q1 + q0
            if q1 < 1 << 53 and math.ldexp(q1, e) < INF and q1 > 1 << 44:
                out.append(math.ldexp(q1, e))
    return out


QUARTERS = nearest_to_quarters()


def sums(r, n):
    a = at(r, -1022, 1023)
    k = r.random()
    out = [a]
    while len(out) < n:
        b = near(r, r.choice(out), *((-110, 5) if k < 0.4 else (-56, -52) if k < 0.6 else (-3, 3)))
        if r.random() < 0.15:
            b = -r.choice(out)
        elif r.random() < 0.3:
            s = nearest(sum(map(units, out)))
            if s and math.isfinite(s) and exp_of(s) > -1020:
                b = r.choice((1, -1)) * half(s)
        elif r.random() < 0.05:
            b = r.choice((0.0, -0.0, 5e-324, MAX, -MAX, fb(r.getrandbits(52))))
        out.append(b)
    r.shuffle(out)
    return tuple(out)


def wild(r, n):
    """Like sums, an infinity, a NaN or the largest number among them now and then."""
    out = list(sums(r, n))
    if r.random() < 0.1:
        out[r.randrange(n)] = r.choice((INF, -INF, NAN, fb(0xFFF8000000000ABC), MAX, -MAX, -0.0))
    return tuple(out)


def products(r, _n):
    a = at(r, -1022, 1022)
    t = r.choice((1024, 1023, 1022, 1021, -968, -969, -970, -971, -1000, -1074, r.randint(-1074, 1023),
                  r.randint(-900, 900)))
    e = max(-1022, min(1023, t - exp_of(a)))
    b = num(r, e, e)
    return (a, b) if r.random() < 0.98 else (a, r.choice((0.0, -0.0)))


def td(r, e):
    return in_parts(r, num(r, e, e), 3)


# One in 25 numbers of the three-part steps goes past the sizes that their table names: there a NaN has to say so, or
# the bound still holds.

def add_args(r, n):
    top = 1018 if r.random() < 0.96 else 1023
    a = td(r, ends(r, -1000, top))
    if r.random() < 0.15:
        b = (-a[0], -a[1], near(r, a[2], -5, -1) if abs(a[2]) > 2.0 ** -1000 else 0.0)
    else:
        b = td(r, max(-1000, min(top, exp_of(a[0]) + r.choice((0, 0, 1, -1, -53, -54, -106, r.randint(-120, 3))))))
    return a + b if n == 6 else a + (b[0],)


def mul_args(r, n):
    if r.random() < 0.04:
        a, b = td(r, r.randint(960, 1023)), td(r, r.randint(-20, 70))
        return a + b[:n - 3]
    while True:
        t, a = ends(r, -900, 1019), td(r, ends(r, -1000, 995))
        b = td(r, max(-1000, min(995, t - exp_of(a[0]))))
        if 1 << 2148 - 900 <= abs(units(a[0]) * units(b[0])) <= 1 << 2148 + 1020 - 1:
            return a + b if n == 6 else a + (b[0],)


def div_args(r, _n):
    if r.random() < 0.04:
        return td(r, r.randint(960, 1023)) + td(r, r.choice((r.randint(-20, 40), r.randint(960, 1023))))
    while True:
        t, a = ends(r, -900, 995), td(r, ends(r, -900, 1019))
        b = td(r, max(-1000, min(995, exp_of(a[0]) - t)))
        q = exp_of(a[0]) - exp_of(b[0])
        if -899 <= q <= 995 and abs(a[0]) > 2.0 ** -900:
            return a + b


def sqrt_args(r, _n):
    a = td(r, ends(r, -899, 1019) if r.random() < 0.96 else r.randint(1018, 1023))
    return tuple(-x for x in a) if a[0] < 0 else a


def ln_args(r, _n):
    k = r.random()
    if k < 0.3:
        return (1.0 + (r.random() - 0.5) * 2.0 ** -r.randrange(0, 52),)
    if k < 0.4:
        return (fb(r.getrandbits(r.randrange(1, 53)) or 1),)                       # subnormal
    if k < 0.6:                                                                    # beside an edge of the table
        return (2.0 ** -9 * (r.randrange(380, 770) + (r.random() - 0.5) * 2.0 ** -r.randrange(0, 20)),)
    return (abs(at(r, -1022, 1023)),)


def exp_args(r, n):
    k = r.random()
    x = (r.uniform(-745.1, 709.7827) if k < 0.5 else num(r, -60, 9) if k < 0.7 else num(r, -1000, -60) if k < 0.75 else
         r.randint(-1075 * 512, 1023 * 512) / 512 * 0.6931471805599453 if k < 0.9 else r.choice((-1, 1)) * r.random())
    x = max(-745.13, min(709.7827, x))
    return in_parts(r, x, n) if n > 1 else (x,)


def expm1_args(r, _n):
    k = r.random()
    if k < 0.25:
        return (num(r, -1022, -50),)
    if k < 0.5:
        return (num(r, -53, -4),)
    if k < 0.6:
        return (r.choice((-1, 1)) * (100.0 + (r.random() - 0.5) * 2.0 ** -r.randrange(0, 40)),)
    return exp_args(r, 1)


def angles(r, n):
    k = r.random()
    if k < 0.3:
        x = num(r, -1000, -1) if k < 0.1 else r.uniform(-0.7853981633974483, 0.7853981633974483)
    elif k < 0.55:
        x = r.choice((-1, 1)) * 2.0 ** r.uniform(-0.3485, 42)
    elif k < 0.75:
        x = r.choice((-1, 1)) * nearest(r.randrange(1, 1 << r.randrange(1, 41)) * HALF_PI, 1400)
    elif k < 0.85:
        x = r.choice((-1, 1)) * r.choice(QUARTERS)
    else:
        x = at(r, 20, 1023)
    if n == 1 or abs(x) >= 2.0 ** 42 or r.random() < 0.2:
        return (x,) + (0.0,) * (n - 1)
    left = HALF_PI * ((2 * abs(units(x)) << 326) // HALF_PI + 1 >> 1) - (abs(units(x)) << 326)
    second = nearest(left if x > 0 else -left, 1400)
    if abs(second) <= half(x) and r.random() < 0.6:   # the parts go as near to the multiple of π/2 as they can
        if n == 2:
            return x, second if r.random() < 0.7 else second * (1.0 + (r.random() - 0.5) * 2.0 ** -r.randrange(1, 50))
        left = (left if x > 0 else -left) - (units(second) << 326)
        third = nearest(left, 1400)
        return x, second, third if r.random() < 0.7 else third * (1.0 - r.random() * 2.0 ** -r.randrange(1, 50))
    return in_parts(r, x, n)


def draws(r, _n):
    k, a, b = r.random(), r.randrange(1, 1 << 32), r.getrandbits(32)
    if k < 0.15:
        a = (1 << 32) - r.randrange(1, 1 << r.randrange(1, 20))
    elif k < 0.25:
        a = r.randrange(1, 1 << r.randrange(1, 20))
    if r.random() < 0.25:
        b = ((r.randrange(4) << 30) + r.randrange(-(1 << r.randrange(1, 24)), 1 << 20)) & 0xFFFFFFFF
    return a, b


# ---- verdicts: the error as a share of what is promised, or words for what is wrong ----

def exactly(ok, words):
    return 0.0 if ok else words


def share(err, allowed):
    if allowed == 0:
        return 0.0 if err == 0 else "must be exact"
    q = (abs(err) << 30) // allowed
    return q / (1 << 30) if q >> 1000 == 0 else INF


def parted(p, k=50):
    """What is wrong with the parts of a result, or None: each at most half a unit of the one before, to one part in
    2^k."""
    for a, b in zip(p, p[1:]):
        if b and abs(a) > 2.0 ** -900 and 2 * abs(units(b)) << k > ulp(a) * ((1 << k) + 1):
            return f"the part {b.hex()} is more than half a unit of {a.hex()}"
        if b and a == 0.0:
            return f"the part {b.hex()} stands behind a 0"
    return None


def v_two_sum(x, p):
    a, b = x
    s = a + b
    if math.isinf(s):
        return exactly(p[0] == s and not math.isfinite(p[1]), "past the largest f64 the error must not be a number")
    return exactly(p[0] == s and math.isfinite(p[1]) and units(p[0]) + units(p[1]) == units(a) + units(b), "not exact")


def v_two_prod(x, p):
    a, b = x
    t, s = units(a) * units(b), a * b
    if p[0] != s:
        return "the first part is not the product rounded"
    if abs(a) < 2.0 ** 996 and abs(b) < 2.0 ** 996 and abs(t) < 1 << 2148 + 1023:
        if not math.isfinite(p[1]):
            return "no number inside the range"
        d = (units(p[0]) + units(p[1]) << 1074) - t
        return exactly(d == 0 if t == 0 or abs(t) >= 1 << 2148 - 969 else abs(d) <= 1 << 2148 - 1073, f"off by {d}")
    return exactly(not math.isfinite(p[1]) or not math.isfinite(s) or (units(s) + units(p[1]) << 1074) == t,
                   "a wrong error above the range")


def v_sum3(x, p):
    if all(map(math.isfinite, x)):
        return exactly(bits(p[0]) == bits(nearest(sum(map(units, x))) + 0.0), "not the nearest")
    nans = [v for v in x if v != v]
    if nans:
        return exactly(bits(p[0]) == bits(nans[0]) | 1 << 51, "not the first NaN, quieted")
    infs = {v for v in x if math.isinf(v)}
    return exactly(p[0] != p[0] if len(infs) == 2 else p[0] in infs, "not what the infinities give")


def v_odd(x, p):
    s = x[0] + x[1]
    if not math.isfinite(s):
        return exactly(p[0] == s or (p[0] != p[0] and s != s), "not a + b")
    t = units(x[0]) + units(x[1])
    b = bits(s)
    if t != units(s) and not b & 1:
        b += 1 if (abs(t) > abs(units(s))) else -1
    return exactly(p[0] == s if t == 0 else bits(p[0]) == b, "not rounded to odd")


def whole(p):
    return sum(map(units, p))


def v_norm(x, p):
    return exactly(whole(p) == whole(x), "not the same sum") or parted(p) or 0.0


def scaled(err, size, rel):
    return share(abs(err) << rel, size)


def v_add(x, p):
    n, size = "add" if len(x) == 6 else "add_f64", max(abs(whole(x[:3])), abs(whole(x[3:])))
    lost = size.bit_length() - abs(whole(x)).bit_length()
    return (parted(p, 50 - max(lost, 0)) if lost <= 50 else None) or scaled(whole(p) - whole(x), size, BOUND[n][0])


def v_mul(x, p):
    n = "mul" if len(x) == 6 else "mul_f64"
    t = whole(x[:3]) * whole(x[3:])
    return parted(p) or scaled((whole(p) << 1074) - t, abs(t), BOUND[n][0])


def v_div(x, p):
    a, b = whole(x[:3]), whole(x[3:])
    return parted(p) or scaled(whole(p) * b - (a << 1074), abs(a) << 1074, BOUND["div"][0])


def v_sqrt(x, p):
    a = whole(x) << 1074
    return parted(p) or scaled(whole(p) ** 2 - a, 2 * a, BOUND["sqrt"][0])


def v_fn(name, f):
    rel, ang = BOUND[name]
    tail = 1 << UNIT - 1073 if name[:4] == "exp_" else 0

    def verdict(x, p):
        t = mpfr(f, *x)
        allowed = abs(t) >> rel
        if tail and abs(t) < 1 << UNIT - 900:
            allowed += tail
        if ang and abs(x[0]) > 0.7853981633974483:
            if any(x[1:]) or (ang < 150 and abs(x[0]) < 2.0 ** 20):
                allowed += abs(units(x[0])) << UNIT - 1074 >> ang
        return parted(p) or share((whole(p) << UNIT - 1074) - t, allowed)
    return verdict


def v_sincos(x, p):
    a, b = v_sin(x, p[:3]), v_cos(x, p[3:])
    return a if isinstance(a, str) else b if isinstance(b, str) else max(a, b)


def v_normal(x, p):
    t = mpfr_normal(*x)
    if x[1] in (1 << 30, 3 << 30):
        return exactly(p[0] == 0.0, "must be 0")
    return exactly(p[0] == nearest(t, UNIT), "not the nearest")


v_sin, v_cos = v_fn("sincos_td", "sin"), v_fn("sincos_td", "cos")


def ordered(r, n):
    a, b = sums(r, n)
    return (a, b) if abs(a) >= abs(b) else (b, a)


def not_second_max(r, n):
    a, b = sums(r, n)
    return (b, a) if abs(b) == MAX else (a, b)


# name, words of argument, words of result, arguments, verdict, share of the calls. The place is the driver's number.
FUNCTIONS = [
    ("two_sum", 2, 2, not_second_max, v_two_sum, 2), ("fast_two_sum", 2, 2, ordered, v_two_sum, 1),
    ("two_prod", 2, 2, products, v_two_prod, 2), ("sum3_cr", 3, 1, wild, v_sum3, 4), ("sum2_odd", 2, 1, sums, v_odd, 3),
    ("norm", 3, 3, sums, v_norm, 1), ("add", 6, 3, add_args, v_add, 3), ("add_f64", 4, 3, add_args, v_add, 2),
    ("mul", 6, 3, mul_args, v_mul, 3), ("mul_f64", 4, 3, mul_args, v_mul, 2), ("div", 6, 3, div_args, v_div, 3),
    ("sqrt", 3, 3, sqrt_args, v_sqrt, 3), ("ln_dd", 1, 2, ln_args, v_fn("ln_dd", "log"), 4),
    ("ln_td", 1, 3, ln_args, v_fn("ln_td", "log"), 2), ("log2_td", 1, 3, ln_args, v_fn("log2_td", "log2"), 2),
    ("exp_dd", 2, 2, exp_args, v_fn("exp_dd", "exp"), 4), ("exp_td", 3, 3, exp_args, v_fn("exp_td", "exp"), 2),
    ("expm1_td", 1, 3, expm1_args, v_fn("expm1_td", "expm1"), 3), ("sin_dd", 2, 2, angles, v_fn("sin_dd", "sin"), 5),
    ("cos_dd", 2, 2, angles, v_fn("cos_dd", "cos"), 5), ("sincos_td", 3, 6, angles, v_sincos, 3),
    ("normal", 2, 1, draws, v_normal, 6),
]


def make(names, calls, seed):
    """[(function's number, arguments)]: each function's from a stream of its own, so --only draws the same."""
    chosen = [i for i, f in enumerate(FUNCTIONS) if not names or f[0] in names]
    total = sum(FUNCTIONS[i][5] for i in chosen)
    rows = []
    for i in chosen:
        name, n, _, gen, _, weight = FUNCTIONS[i]
        r = random.Random(f"{seed} {name}")
        for _ in range(max(1, calls * weight // total)):
            rows.append((i, gen(r, n)))
    return rows


def pack(rows):
    a = array.array("Q", (len(rows),))
    for i, x in rows:
        w = [v if isinstance(v, int) else bits(v) for v in x]
        a.append(i)
        a.extend(w + [0] * (6 - len(w)))
    return a.tobytes()


def run(work, target, data, n):
    flags, env, suffix, runner = TARGETS[target]
    d = work / target
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"driver{suffix}"
    r = subprocess.run(["cyrius", "build", *flags, str(work / "driver.cyr"), str(out)], cwd=ROOT, capture_output=True,
                       text=True, env={**os.environ, **env})
    log = r.stdout + r.stderr
    if r.returncode or "warning:" in log or not out.exists():
        return f"driver build failed (exit {r.returncode})\n{log}"
    (d / "job.bin").write_bytes(data)
    (d / "res.bin").unlink(missing_ok=True)
    r = subprocess.run([*runner, str(out)], cwd=d, capture_output=True, timeout=900)
    res = (d / "res.bin").read_bytes() if (d / "res.bin").exists() else b""
    (d / "job.bin").unlink()
    if r.returncode or len(res) != 48 * n:
        return f"driver failed (exit {r.returncode}, {len(res)} bytes, want {48 * n})"
    a = array.array("Q")
    a.frombytes(res)
    return a


def same(a, b):
    nan = lambda w: w & M64 >> 1 > 0x7FF0000000000000
    return a == b or (nan(a) and nan(b))


def said(x):
    return ", ".join(str(v) if isinstance(v, int) else v.hex() for v in x)


def beyond(name, x):
    """The numbers of a three-part step are past the sizes that its table names."""
    a, b = abs(nearest(whole(x[:3]))), abs(nearest(whole(x[3:])))
    if name in ("norm", "add", "add_f64"):
        return max(map(abs, x)) >= 2.0 ** 1020
    if name == "sqrt":
        return a > 2.0 ** 1020
    if name == "div":
        return a > 2.0 ** 1020 or b >= 2.0 ** 996 or a / b >= 2.0 ** 996
    return a >= 2.0 ** 996 or b >= 2.0 ** 996 or a * b > 2.0 ** 1020


def judge(rows, got):
    """{name: [calls, wrong, the worst share of the bound, its arguments, the first wrong ones]}."""
    out = {}
    for k, (i, x) in enumerate(rows):
        name, _, n, _, verdict, _ = FUNCTIONS[i]
        p = [fb(w) for w in got[6 * k:6 * k + n]]
        rec = out.setdefault(name, [0, 0, 0.0, None, []])
        rec[0] += 1
        if 5 <= i and not all(map(math.isfinite, p)):           # no number: only past the sizes, and with a NaN
            v = 0.0 if i <= 11 and beyond(name, x) and any(y != y for y in p) else "no number where one is promised"
        else:
            v = verdict(x, p)
        if isinstance(v, str) or v > 1:
            rec[1] += 1
            if len(rec[4]) < 4:
                rec[4].append(f"({said(x)}) = ({said(p)}): "
                              + (v if isinstance(v, str) else f"2^{math.log2(v):.2f} of the bound"))
        elif v > rec[2]:
            rec[2], rec[3] = v, x
    return out


# ---- the reference rows of tests/crmath_wide.tcyr ----

ROW_BEGIN = "# ROWS: GENERATED by scripts/oracle/wide_verify.py --rows (MPFR, whole numbers): do not edit.\n"
ROW_END = "# END OF ROWS\n"
ROW_ARGS = {
    "ln": ["0x1p-1074", "0x1.fffffffffffffp-1023", "0x1.fffffffffffffp+1023", "0x1.0000000000001p+0",
           "0x1.fffffffffffffp-1", "0x1.00001p+0", "0x1.8p-1", "0x1.7fcp-1", "0x1.5p+0", "0x1.921fb54442d18p+1",
           "0x1.ea71d85cee020p-509", "0x1.62a88613629b6p+678", "0x1p-32"],
    "exp": [("0x0p+0", "0x0p+0", "0x0p+0"), ("0x1p-1074", "0x0p+0", "0x0p+0"), ("0x1p-54", "-0x1p-108", "0x1p-162"),
            ("0x1p+0", "-0x1p-54", "0x1p-108"), ("-0x1.4p+3", "0x1.5p-51", "-0x1.1p-105"),
            ("0x1.62e42fefa39efp+9", "-0x1p-45", "0x0p+0"), ("-0x1.388p+9", "0x1.9p-45", "0x1p-100"),
            ("0x1.62e42fefa39efp-1", "0x1.abc9e3b39803fp-56", "0x1.7b57a079a1934p-111"),
            ("-0x1.6232bdd7abcd2p+9", "0x1.8p-45", "0x0p+0"), ("-0x1.74385446d71c3p+9", "-0x1p-44", "0x0p+0")],
    "expm1": ["0x1p-1074", "-0x1.8p-53", "0x1.fp-7", "0x1.01p-6", "-0x1.01p-6", "0x1p+0", "-0x1.8p+0", "0x1.8fp+6",
              "0x1.91p+6", "-0x1.91p+6", "0x1.62e42fefa39eep+9", "-0x1.62p+9", "-0x1.74p+9"],
    "angle": [("0x1p-1000", "-0x1p-1054", "0x0p+0"), ("0x1p-3", "0x1p-57", "-0x1p-111"),
              ("0x1.921fb54442d18p-1", "0x1.1a62633145c07p-55", "0x0p+0"), ("0x1.921fb54442d19p-1", "0x0p+0", "0x0p+0"),
              ("-0x1.8p+0", "-0x1p-54", "0x1p-108"), ("0x1.921fb54442d18p+0", "0x1.1a62633145c07p-54", "0x0p+0"),
              ("0x1.921fb54442d18p+1", "0x1.1a62633145c07p-53", "-0x1.f1976b7ed8fbcp-109"),
              ("-0x1.921fb54442d18p+1", "0x0p+0", "0x0p+0"), ("0x1.fffffp+19", "0x1p-35", "0x1p-90"),
              ("0x1p+20", "-0x1p-34", "0x0p+0"),
              ("0x1.23456789abcdep+33", "0x1.3579bdf02468ap-21", "-0x1.1p-75"),
              ("-0x1.fffffffffffffp+41", "0x1.8p-13", "-0x1p-67"),
              ("0x1p+42", "0x0p+0", "0x0p+0"), ("0x1.6ac5b262ca1ffp+849", "0x0p+0", "0x0p+0"),
              ("0x1.fffffffffffffp+1023", "0x0p+0", "0x0p+0"), ("0x1.f6a7a2955385ep+1023", "0x0p+0", "0x0p+0")],
}

# Draws for normal: the four of the repro, then the 20 of 4,000,000 whose exact value lies nearest to the middle of two
# f64s, at 7·10^-8 to 6·10^-6 of their distance.
ROW_DRAWS = [
    (3305234114, 3106388303), (3116472233, 1277954833), (3185564027, 2748039862), (4212414301, 863703364),
    (3206690202, 285212615), (3444882498, 2320143642), (2229567827, 3062141547), (4017972263, 1351243956),
    (3244916466, 1972250329), (2746832250, 1359263818), (1469479684, 2521214677), (3355279255, 396918395),
    (2665369870, 1433189182), (3970542614, 1819905913), (2093053834, 371779839), (323768517, 778045350),
    (2362757579, 1553991249), (2598633949, 797540337), (288543528, 549298798), (2149520362, 1623952706),
    (806141174, 874159775), (203506523, 3382426271), (1461518007, 2343416112), (2678416351, 3784504886),
]


def four(t):
    """t (units of 2^-1700) in four f64s, each the nearest to what is left."""
    out = []
    for _ in range(4):
        v = nearest(t, UNIT)
        out.append(v)
        t -= units(v) << UNIT - 1074
    return out


def below(t):
    """The largest f64 that is at most t ≥ 0 (units of 2^-1700)."""
    v = nearest(t, UNIT)
    return fb(bits(v) - 1) if v and units(v) << UNIT - 1074 > t else v


def rows_text():
    """CW_ROWS: function, three words of argument, the exact value in four f64s, and the error its comment allows."""
    jobs = [(n, f, "ln") for n, f in (("ln_dd", "log"), ("ln_td", "log"), ("log2_td", "log2"))] + \
           [("exp_dd", "exp", "exp"), ("exp_td", "exp", "exp"), ("expm1_td", "expm1", "expm1")] + \
           [("sin_dd", "sin", "angle"), ("cos_dd", "cos", "angle"), ("sincos_td", "sin", "angle"),
            ("sincos_td", "cos", "angle")]
    lines, n = [], 0
    for k, (name, f, args) in enumerate(jobs):
        rel, ang = BOUND[name]
        which = ", its sine" if f == "sin" else ", its cosine"
        lines.append(f"    # {k}: {name}{which if name == 'sincos_td' else ''}")
        for a in ROW_ARGS[args]:
            a = tuple(map(float.fromhex, (a,) if isinstance(a, str) else a))
            a = (a[:2] if name.endswith("_dd") else a) + (0.0,) * (3 - len(a[:2] if name.endswith("_dd") else a))
            t = mpfr(f, *a)
            allowed = (abs(t) >> rel) + (1 << UNIT - 1073 if name[:4] == "exp_" and abs(t) < 1 << UNIT - 900 else 0)
            if ang and abs(a[0]) > 0.7853981633974483 and (any(a[1:]) or (ang < 150 and abs(a[0]) < 2.0 ** 20)):
                allowed += abs(units(a[0])) << UNIT - 1074 >> ang
            w = [k] + [bits(v) for v in (*a, *four(t), below(allowed))]
            for j in range(0, 9, 5):
                part = [f"0x{v:016X}" if i or j else str(v) for i, v in enumerate(w[j:j + 5])]
                lines.append("    " + ", ".join(part) + ",")
            n += 1
    table = f"const CW_ROW_COUNT = {n};\nvar CW_ROWS: i64[{9 * n}] = {{\n" + "\n".join(lines) + "\n};\n"
    lines = [f"    {a}, {b}, 0x{bits(nearest(mpfr_normal(a, b), UNIT)):016X}," for a, b in ROW_DRAWS]
    n = len(lines)
    draws_table = f"const CW_DRAW_COUNT = {n};\nvar CW_DRAWS: i64[{3 * n}] = {{\n" + "\n".join(lines) + "\n};\n"
    return f"{ROW_BEGIN}{table}\n# Two draws, and the f64 nearest to their normal number.\n{draws_table}{ROW_END}"


def rows(check):
    text = SUITE.read_text(encoding="utf-8")
    i, j = text.find(ROW_BEGIN), text.find(ROW_END)
    if i < 0 or j < 0:
        print(f"wide_verify: {SUITE.name} has no place for the rows")
        return 2
    new = text[:i] + rows_text() + text[j + len(ROW_END):]
    if check:
        print(f"wide_verify: the rows of {SUITE.name} are " + ("current" if new == text else
              "stale (regenerate: python3 -I -B scripts/oracle/wide_verify.py --rows)"))
        return int(new != text)
    SUITE.write_text(new, encoding="utf-8")
    print(f"wide_verify: wrote the rows of {SUITE.name}")
    return 0


def main():
    argv = sys.argv[1:]
    val = lambda name, default: argv[argv.index(name) + 1] if name in argv else default
    known = ("--targets", "--calls", "--seed", "--work", "--only", "--tamper", "--rows", "--check")
    if any(a.startswith("--") and a not in known for a in argv):
        sys.exit(__doc__)
    if "--rows" in argv:
        sys.exit(rows("--check" in argv))
    t0 = time.time()
    targets = val("--targets", "elf,release,aarch64").split(",")
    calls, seed = int(val("--calls", "1000000")), val("--seed", "1")
    work = Path(val("--work", ROOT / "build/wide-verify")).resolve()
    work.mkdir(parents=True, exist_ok=True)
    (work / "driver.cyr").write_text(DRIVER.replace("TAMPER", "1" if "--tamper" in argv else "0"), encoding="utf-8")
    jobs = make(val("--only", "").split(",") if "--only" in argv else [], calls, seed)
    data = pack(jobs)
    print(f"wide_verify: {len(jobs):,} calls, seed {seed}; {time.time() - t0:.0f} s to write them", flush=True)
    bad, first = 0, None
    with ThreadPoolExecutor() as ex:
        for target, got in zip(targets, ex.map(lambda t: run(work, t, data, len(jobs)), targets)):
            if isinstance(got, str):
                print(f"{target}: {got}")
                sys.exit(2)
            if first is None:
                first = got
                for name, (n, wrong, worst, x, words) in judge(jobs, got).items():
                    tail = f"; worst 2^{math.log2(worst):.2f} of its bound at ({said(x)})" if worst else ""
                    print(f"  {target:8} {name:12} {n:8,} calls, {wrong} wrong{tail}")
                    for w in words:
                        print(f"    {w}")
                    bad += wrong
            else:
                diff = [] if got == first else [k for k in range(len(got)) if not same(got[k], first[k])]
                print(f"  {target:8} {len(jobs):,} calls, {len(diff)} words that are not {targets[0]}'s")
                for k in diff[:4]:
                    i, x = jobs[k // 6]
                    print(f"    {FUNCTIONS[i][0]}({said(x)}), word {k % 6}: 0x{got[k]:x}, {targets[0]} 0x{first[k]:x}")
                bad += len(diff)
    print(f"wide_verify: {'FAILED' if bad else 'every promise holds'}; {time.time() - t0:.0f} s")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

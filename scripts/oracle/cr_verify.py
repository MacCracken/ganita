"""Verify ganita's correctly rounded tier (src/crmath_api.cyr on src/crmath.cyr) against MPFR, bit for bit, on x86_64
and aarch64.

    python3 -I -B scripts/oracle/cr_verify.py                       # every function, ELF then aarch64 (qemu)
    python3 -I -B scripts/oracle/cr_verify.py --only exp,hypotf     # a subset of the thirty-four functions
    python3 -I -B scripts/oracle/cr_verify.py --targets elf         # one target
    python3 -I -B scripts/oracle/cr_verify.py --work DIR            # driver source, binaries and job files in DIR
                                                                    # (default build/cr-verify)
    python3 -I -B scripts/oracle/cr_verify.py --only ln --tamper ln # self-test: must report mismatches and exit 1

The functions: `ganita_f64_<f>_cr` for f = exp, expm1, ln, log1p, log2, log10, sin, cos, sincos, tan, acos, asin,
atan, atan2, hypot, pow and tanh (names here as is), and `ganita_f32_<f>_cr` (names with an `f`: expf … tanhf). Exit
status 1 on any mismatch, fast/full disagreement, midpoint-test disagreement or cross-target difference, or a binary64
function that never fell back to its accurate path; 2 on a build or run failure.

sharira 2.1.1's scripts/oracle/cr_verify.py (mastishk's, rasayan's, ushma's and kimiya's before it), adapted to
ganita's seventeen functions in both formats (sixteen at 1.3.0; atan joined at 1.3.1). This is a faithfulness check
of the vendored copy, sized to that job: the siblings already ran 10^6 arguments per function per target. Its
argument families are the siblings' own, copied (seeded with random.Random, deterministic), and then cut to about
TARGET64 arguments per binary64 function and TARGET32 per binary32 function, every special and hard case kept:
- sharira's (kimiya 2.0.1's): exp, ln and log10 (`args_log`, powers of 10 included), sin, cos, sincos and tan
  (`args_sc`: near k·π/2, the closest doubles to k·π/2 per binade, Payne–Hanek's huge arguments, the published hard
  cases), acos, atan2 (every exponent difference, subnormal and exact quotients), pow (Hubrecht–Jeannerod–
  Zimmermann's hard cases, exact and midpoint families), and its binary32 families for expf, logf, sinf, cosf,
  sincosf, acosf, atan2f and powf;
- kimiya 2.0.1's `args_expm1`; bodh 2.0.1's `args_tanh` (ushma's), `args_log1p` and `args_log2` (its own);
- ganita's own: asin and asinf (1.3.0: acos's families, with the 2^-26 edge of asin's x-itself range and the
  ±1/√2 branch point), atan and atanf (1.3.1: atan2's families at (x, 1): Lefèvre–Muller's arctan worst cases, every
  binade, atan2's tiny-quotient and π/2 ends, the atan table's j/256 points), hypot (exact results and exact
  midpoints from Pythagorean triples, every exponent difference,
  subnormal and first-binade results, the overflow end), and the binary32 families of the functions new to the
  binary32 tier (expm1f, log1pf, log2f, log10f, tanf, tanhf, hypotf), a near-midpoint screen of pairs for powf,
  atan2f and hypotf, and every midpoint argument of scripts/oracle/f32_midpoints.tsv (all 2^32 inputs of the
  one-argument functions) and of jantu's powf list.
Each binary64 function gets the full result (the public name) compared with MPFR (pow's reference gives a NaN for
a signalling operand, IEEE 754-2019 §9.2.1); the accurate path forced on
N_ACC of the arguments plus the special+hard section (`_gcr_cr_<f>_acc`; hypot: impetus's fixed-point slow path
`_gcr_im_hypot_slow` called on the scaled operands as `_gcr_im_hypot` would); the fast path checked against the full
result wherever its rounding test passes (hypot: phase 1, read off `_gcr_im_hypot_slow_calls`); and the same bits and
flags on every target. Every binary64 function's special section carries scripts/oracle/gen_crmath_tests.py's DISPATCH
arguments, where the fast path's test fails, and a run in which the public name never fell back to its accurate path
fails (1.3.1: log2's and log10's random families had not reached it). Each binary32 function gets its bits against
MPFR at 24 bits, the binary64 result it narrows against MPFR at 53, and the driver's midpoint test
(`_gcr_f32_is_mid`) against this script's. The two-argument specials include signalling NaNs and NaN payloads, so the
cross-target comparison sees which NaN each target returns (1.3.1: hypot's NaN pair). At a signalling operand only the
public name is checked: it quiets that NaN (1.3.2) and settles pow's two rules that answer 1 (1.5.1), and the kernels
under it do neither.

The driver is generated into --work and built with `cyrius build` (any compiler warning fails it). Targets run one
at a time (one qemu at a time), and every target must give the same bits and flags as the first. Stdlib only,
besides libmpfr through scripts/oracle/mpfr_ref.py.
"""
import array
import importlib.util
import math
import os
import random
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True   # no __pycache__ in scripts/oracle/
_here = Path(__file__).resolve().parent


def _load(name):
    """A sibling script by path (`-I` keeps the script's directory off sys.path)."""
    spec = importlib.util.spec_from_file_location(name, _here / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mpfr_ref = _load("mpfr_ref")
M = mpfr_ref
GEN = _load("gen_crmath_tests")   # its DISPATCH arguments (the fast path's test fails at each)

# (id, name, public entry, accurate entry (None for binary32), MPFR references (one per output), glibc
# names). Ids are kimiya's for binary64 where it has one (10: its probe-only sincos), ganita's for tan (11) and
# hypot (12), bodh's for tanh, log1p and log2 (40, 41, 42); a binary32 function is its binary64 id + 100.
FUNCS64 = [
    (0, "exp", (M.exp,), ("exp",)),
    (2, "expm1", (M.expm1,), ("expm1",)),
    (3, "ln", (M.log,), ("log",)),
    (41, "log1p", (M.log1p,), ("log1p",)),
    (42, "log2", (M.log2,), ("log2",)),
    (4, "log10", (M.log10,), ("log10",)),
    (6, "sin", (M.sin,), ("sin",)),
    (7, "cos", (M.cos,), ("cos",)),
    (10, "sincos", (M.sin, M.cos), ("sin", "cos")),
    (11, "tan", (M.tan,), ("tan",)),
    (9, "acos", (M.acos,), ("acos",)),
    (13, "asin", (M.asin,), ("asin",)),
    (14, "atan", (M.atan,), ("atan",)),
    (8, "atan2", (M.atan2,), ("atan2",)),
    (12, "hypot", (M.hypot,), ("hypot",)),
    (5, "pow", (M.pow,), ("pow",)),
    (40, "tanh", (M.tanh,), ("tanh",)),
]
REF32 = {"exp": (M.expf,), "expm1": (M.expm1f,), "ln": (M.logf,), "log1p": (M.log1pf,), "log2": (M.log2f,),
         "log10": (M.log10f,), "sin": (M.sinf,), "cos": (M.cosf,), "sincos": (M.sinf, M.cosf), "tan": (M.tanf,),
         "acos": (M.acosf,), "asin": (M.asinf,), "atan": (M.atanf,), "atan2": (M.atan2f,), "hypot": (M.hypotf,),
         "pow": (M.powf,), "tanh": (M.tanhf,)}
FUNCS = []
for _fid, _n, _refs, _gl in FUNCS64:
    _pub = "sincos" if _n == "sincos" else _n
    _core = {"hypot": "_gcr_im_hypot", "atan": "_gcr_cr_atan2"}.get(_n, f"_gcr_cr_{_n}")   # atan: atan2 at (x, 1)
    FUNCS.append((_fid, _n, f"ganita_f64_{_pub}_cr", "crv_hypot_slow" if _n == "hypot" else _core + "_acc", _refs,
                  _gl))
for _fid, _n, _refs, _gl in FUNCS64:
    FUNCS.append((_fid + 100, ("log" if _n == "ln" else _n) + "f", f"ganita_f32_{_n}_cr", None, REF32[_n],
                  tuple(g + "f" for g in _gl)))
REF64 = {f[0] + 100: f[2] for f in FUNCS64}   # the binary64 result each binary32 function narrows
NAME64 = {f[0] + 100: f[1] for f in FUNCS64}
ARITY = {5: 2, 8: 2, 12: 2, 105: 2, 108: 2, 112: 2}   # argument words; 1 elsewhere
NOUT = {10: 2, 110: 2}         # outputs per argument (sin, cos); 1 elsewhere
N_UNIFORM = 700_000            # the siblings' section sizes, before the cut to TARGET64
N_ACC = 20_000
TARGET64 = 250_000             # arguments per binary64 function after the cut (special+hard sections whole)
TARGET32 = 120_000             # the same for binary32, before the screens and the midpoint rows
QUICK_DIV = 10                 # near_mid32's pool divisor in --quick runs (ganita runs it full)
POOL = 2_000_000               # the one-argument screen's pool of binary32 arguments
POOL2 = 1_500_000              # the pair screen's pool
MID_W = 1 << 16                # the screens' window, in binary64 ulps either side of a binary32 midpoint
RUN_TIMEOUT = 1800             # seconds for one driver run on any target: a backstop for a hung runner
FORCED = ("special+hard", "special", "binary32 midpoints (all 2^32 inputs)", "binary32 midpoints (jantu's powf)")

fb = mpfr_ref.from_bits
bits = mpfr_ref.bits
f32 = mpfr_ref.f32
f32_bits = mpfr_ref.f32_bits
fb32 = mpfr_ref.from_bits32
INF = float("inf")
NAN = float("nan")


def load_midpoints():
    """{fn: [argument bits]} from scripts/oracle/f32_midpoints.tsv, and jantu 2.0.1's powf midpoint pairs (its
    scripts/oracle/f32_midpoints.tsv, copied: base and exponent bits)."""
    out = {}
    for ln in (_here / "f32_midpoints.tsv").read_text().split("\n"):
        if ln and not ln.startswith(("#", "count")):
            f, xb = ln.split("\t")[:2]
            out.setdefault(f, []).append(int(xb, 16))
    return out


MIDS = load_midpoints()
JANTU_POWF_MIDS = [(0x0423AA4A, 0x3F2AC083), (0x08BBF46A, 0xBE99999A), (0x0AE5A3EE, 0x3F2AC083),
                   (0x1535A234, 0x3F2AC083), (0x1DC9193A, 0xBE99999A), (0x28C43CD3, 0x3F2AC083),
                   (0x57A629A1, 0xBE99999A), (0x68390912, 0x3F2AC083), (0x6F051C21, 0xBE99999A)]
SIN_MID32 = MIDS.get("sin", [])
COS_MID32 = MIDS.get("cos", [])


# ════ the siblings' argument families, copied (see the header) ════

# ── from sharira 2.1.1's scripts/oracle/cr_verify.py (kimiya 2.0.1's families, and sharira's binary32 ones) ──


def ulps(x, k):
    """x moved k ulps along the ordered bit line (k may be negative), staying finite."""
    b = bits(x)
    o = b if b < (1 << 63) else -(b & ((1 << 63) - 1))
    o += k
    nb = o if o >= 0 else ((-o) | (1 << 63))
    y = fb(nb)
    return y if math.isfinite(y) else x


def binade_uniform(rng, n, emin, emax, signs=(1, -1)):
    """n doubles with a uniformly random binade 2^e (emin <= e <= emax; the subnormal binades too) and a
    uniformly random significand in it."""
    out = []
    for _ in range(n):
        e = rng.randint(emin, emax)
        if e < -1022:   # a subnormal binade: the leading bit at 2^e
            k = e + 1074
            x = fb((1 << k) | rng.randrange(0, 1 << k))
        else:
            x = fb(((e + 1023) << 52) | rng.randrange(0, 1 << 52))
        out.append(rng.choice(signs) * x)
    return out


def around(x, k, rng=None, n=None):
    """x and k ulps either side (all of them), or n random offsets within +-k."""
    if n is None:
        return [ulps(x, d) for d in range(-k, k + 1)]
    return [ulps(x, rng.randint(-k, k)) for _ in range(n)]


SPECIALS = [0.0, -0.0, INF, -INF, NAN, fb(1), -fb(1), fb(0x0010000000000000), -fb(0x0010000000000000),
            fb(0x7FEFFFFFFFFFFFFF), -fb(0x7FEFFFFFFFFFFFFF), 1.0, -1.0, 2.0, 0.5, 10.0, 0.1, -0.1,
            fb(0x000FFFFFFFFFFFFF), 2.0 ** -54, -2.0 ** -54, 2.0 ** -53, -2.0 ** -53, 2.0 ** -30, -2.0 ** -30,
            2.0 ** -6, -2.0 ** -6, 708.0, -708.0, 307.0, -307.0]


def _b2f(mant, e, neg=False):
    ip, fp = mant.split(".")
    from fractions import Fraction
    v = Fraction(int(ip + fp, 2), 2 ** len(fp)) * Fraction(2) ** e
    x = float(v)
    return -x if neg else x


# Lefèvre–Muller 2003 worst-case database (Tables 4 and 5): exp and ln hardest-to-round arguments.
HARD_EXP = [
    _b2f("1.1110110100110001100011101111101101100010011111101010", -27, True),
    _b2f("1.0100000000000000000000000000000000000000000000110010", -46, True),
    _b2f("1.0000000000000000000000000000000000000000000000000001", -51, True),
    _b2f("1.1111111111111111111111111111111111111111111111111111", -53),
    _b2f("1.1111111111111111111111111111111111111111111110000000", -46),
    _b2f("1.0001111111111111111111111111111111111111111110101111", -45),
    _b2f("110.00001111010100101111001101111010111011001111110100", 0),
]


HARD_LN = [
    _b2f("1.1110101001110001110110000101110011101110000000100000", -509),
    _b2f("1.1001010001110110111000110000010011001101011111000111", -384),
    _b2f("1.0010011011101001110001001101001100100111100101100000", -232),
    _b2f("1.0110000100111001010101011101110010000000001011111000", -35),
    _b2f("1.0110001010101000100001100001001101100010100110110110", 678),
]


LN2 = 0.6931471805599453


LN10 = 2.302585092994046


def args_exp(rng, lim):
    ovf, unf = lim["EXP_OVF"], lim["EXP_UNF"]
    red = []
    for _ in range(30_000):  # reduction boundaries: (K + 1/2)·ln2/512 (K's rounding flips), K·ln2/512 (r ≈ 0)
        k = rng.randint(-550_000, 524_000)
        red.append(ulps((k + 0.5) * LN2 / 512, rng.randint(-3, 3)))
        red.append(ulps(k * LN2 / 512, rng.randint(-3, 3)))
    return [
        ("special+hard", list(SPECIALS) + HARD_EXP + [-h for h in HARD_EXP]),
        ("binade-uniform", binade_uniform(rng, N_UNIFORM, -1074, 9)),
        ("typical [-700,700]", [rng.uniform(-700.0, 700.0) for _ in range(50_000)]),
        ("[-1,1]", [rng.uniform(-1.0, 1.0) for _ in range(50_000)]),
        ("subnormal results", [rng.uniform(unf - 0.01, -708.0) for _ in range(120_000)]),
        ("overflow end", [rng.uniform(700.0, ovf + 0.01) for _ in range(40_000)]),
        ("thresholds+-ulps", around(ovf, 2000) + around(unf, 2000) + around(708.0, 500) + around(-708.0, 500)
         + around(-708.3964185322641, 2000)),                               # the last: results near DBL_MIN
        ("tiny |x|", [math.copysign(2.0 ** rng.uniform(-60, -25), rng.random() - 0.5) for _ in range(60_000)]
         + around(2.0 ** -54, 300) + around(-2.0 ** -54, 300) + around(2.0 ** -30, 300) + around(-2.0 ** -30, 300)),
        ("reduction edges", red),
    ]


def _pi_scaled(bits_):
    """floor(π · 2^bits_), from Machin's formula π = 16·atan(1/5) − 4·atan(1/239) in exact integer arithmetic."""
    def atan_inv(n, scale):
        total, term, k, sign, n2 = 0, scale // n, 1, 1, n * n
        while term:
            total += sign * (term // k)
            term //= n2
            k += 2
            sign = -sign
        return total
    guard = 64
    s = 1 << (bits_ + guard)
    return (16 * atan_inv(5, s) - 4 * atan_inv(239, s)) >> guard


_PI_BITS = 1600


_PI_INT = _pi_scaled(_PI_BITS)


def _kpio2(k):
    """RN(k·π/2) as a double: Python's float(Fraction) rounds correctly."""
    from fractions import Fraction
    return float(Fraction(k * _PI_INT, 1 << (_PI_BITS + 1)))


def _twopi_int():
    """2/π to 1,344 bits as an integer T (2/π ≈ T/2^1344), kimiya's precision."""
    nb = 1344
    return (1 << (nb + 1 + _PI_BITS)) // _PI_INT, nb


# Lefèvre–Muller 2003 worst cases (kimiya's HARD_SIN, HARD_COS, HARD_ASIN, HARD_ACOS, HARD_ATAN) and the
# huge-argument cases of Hanrot, Lefèvre, Stehlé and Zimmermann (kimiya's HARD_SC_BIG), checked there with 400-bit
# MPFR.
HARD_SIN = [float.fromhex(h) for h in (
    "0x1.e0000000001c2p-20", "0x1.598bae9e632f6p-7", "0x1.fe767739d0f6dp-2", "0x1.921fb54442d18p+0",
    "0x1.6756745770a51p+1")]


HARD_ASIN = [float.fromhex(h) for h in ("0x1.dfffffffff02ep-20", "0x1.dffffffffc0b8p-19", "0x1.e9950730c4696p-2")]


HARD_COS = [float.fromhex(h) for h in (
    "0x1.8000000000009p-23", "0x1.8000000000024p-22", "0x1.2000000000f30p-18", "0x1.06b505550e6b2p-9",
    "0x1.97ccd3d2c438fp-6", "0x1.6b8a6273d7c21p+0")]


HARD_ACOS = [float.fromhex("0x1.fd737be914578p-11")]


HARD_ATAN = [float.fromhex(h) for h in (
    "0x1.e000000000546p-21", "0x1.22e8d75e2bc7fp-11", "0x1.a933fe176b375p-3", "0x1.7ba49f739829fp-1",
    "0x1.06b8e2c3cc000p+52")]


HARD_SC_BIG = [4621478864517314 * 2.0 ** 971, 5501214608935005 * 2.0 ** 971, 6381956970095103 * 2.0 ** 797]


PI = math.pi


def closest_to_pio2_multiples(p=53, emax=1023):
    """In every binade [2^e, 2^(e+1)), e = 0 ... emax, the p-bit floats m·2^(e−p+1) closest to a multiple of π/2
    (kimiya's continued-fraction construction: unchanged for p = 53; p = 24, emax = 127 for binary32)."""
    t, nb = _twopi_int()
    out = []
    for e in range(0, emax + 1):
        if nb - (e - (p - 1)) < 0:
            break
        num, den = t, 1 << (nb - (e - (p - 1)))
        p0, q0, p1, q1 = 0, 1, 1, 0
        a, b = num, den
        conv = []
        while b and q1 < (1 << p):
            c = a // b
            a, b = b, a - c * b
            p0, q0, p1, q1 = p1, q1, c * p1 + p0, c * q1 + q0
            conv.append(q1)
        for q in conv:
            if q < (1 << (p - 13)) or q >= (1 << p):
                continue
            tlo = -(-(1 << (p - 1)) // q)
            for tt in range(tlo, tlo + 4):
                m = tt * q
                if (1 << (p - 1)) <= m < (1 << p):
                    out.append(math.ldexp(float(m), e - (p - 1)))
    return out


def args_sc(rng, lim):
    tiny_edges = [2.0 ** -26, 2.0 ** -27, 2.0 ** -25]
    sp = list(SPECIALS) + [ulps(v, d) for v in tiny_edges for d in range(-3, 4)] + \
        [k * PI / 2 for k in range(-40, 41)] + [ulps(k * PI / 2, d) for k in range(1, 9) for d in (-2, -1, 1, 2)] + \
        [2 * PI, -2 * PI, PI, -PI, 2.0 ** 20, ulps(2.0 ** 20, -1), 2.0 ** 1023, fb(0x7FEFFFFFFFFFFFFF)]
    hard = HARD_SIN + HARD_COS + HARD_SC_BIG + [ulps(h, d) for h in HARD_SC_BIG for d in (-2, -1, 1, 2)]
    hard += [-h for h in hard]
    near = []
    for _ in range(25_000):                        # RN(k π/2) ± ulps, k < 2^40
        k = rng.choice([rng.randint(1, 64), rng.randint(1, 1 << 12), rng.randint(1, 1 << 20), rng.randint(1, 1 << 40)])
        x = _kpio2(k)
        for d in (rng.randint(-40, 40), rng.randint(-3, 3), 0, rng.randint(-2000, 2000)):
            near.append(math.copysign(ulps(x, d), rng.random() - 0.5))
    closest = closest_to_pio2_multiples()
    closest = [ulps(x, d) for x in closest for d in (-1, 0, 1)]
    closest += [-x for x in closest]
    fft = [-(2.0 * PI) / (1 << k) for k in range(1, 21)] + [-(2.0 * PI) / n for n in range(2, 4097)] + \
        [-(2.0 * PI) / rng.randint(2, 1 << 20) for _ in range(40_000)]
    edges = []
    for _ in range(15_000):                        # r near (i + 1/2)/256: the table index's rounding
        i = rng.randint(-201, 201)
        k = rng.choice([0, 0, 1, 2, 3, rng.randint(1, 1 << 19)])
        x0 = k * PI / 2 + (i + 0.5) / 256
        edges += [ulps(x0, rng.randint(-3, 3)), ulps(k * PI / 2 + i / 256, rng.randint(-3, 3))]
    return [
        ("special+hard", sp + hard),
        ("binade-uniform", binade_uniform(rng, 470_000, -1074, 1023)),
        ("PR range [-2.2, 3.2]", [rng.uniform(-2.2, 3.2) for _ in range(100_000)]),
        ("[-8, 8]", [rng.uniform(-8.0, 8.0) for _ in range(40_000)]),
        ("near k*pi/2 (k < 2^40)", near),
        ("closest to k*pi/2 per binade", closest),
        ("FFT angles -2pi/n", fft),
        ("huge [2^20, 2^1024)", binade_uniform(rng, 90_000, 20, 1023)),
        ("[0, 2^20] and the 2^20 edge", [rng.uniform(-2.0 ** 20, 2.0 ** 20) for _ in range(40_000)]
         + around(2.0 ** 20, 2000) + around(-2.0 ** 20, 2000)),
        ("tiny |x|", [math.copysign(2.0 ** rng.uniform(-60, -18), rng.random() - 0.5) for _ in range(40_000)]
         + [ulps(v, d) for v in tiny_edges for d in range(-500, 501)]),
        ("table edges (i + 1/2)/256", edges),
    ]


# NaNs with payloads, signalling ones among them (Python keeps their bits), for the two-argument specials: the
# cross-target comparison is exact, so it sees which of two NaNs a target returns.
NANS = [fb(0x7FF8000000000AAA), fb(0xFFF8000000000123), fb(0x7FF0000000000BBB), fb(0xFFF4000000000DDD)]


def atan2_specials():
    vals = [0.0, -0.0, fb(1), -fb(1), 1.0, -1.0, 2.0, -0.5, fb(0x7FEFFFFFFFFFFFFF), -fb(0x7FEFFFFFFFFFFFFF),
            INF, -INF, NAN, 3.0, -3.0, 2.0 ** -1022, -(2.0 ** -1022), 1e300, -1e-300] + NANS
    return [(y, x) for y in vals for x in vals]


def _vec(rng, scale):
    return [rng.uniform(-1.0, 1.0) * scale for _ in range(3)]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def bond_and_dihedral(rng, n):
    """kimiya's potential::bond_angle atan2(|ba x bc|, ba.bc) and dihedral_angle atan2(|b2| b1.n2, n1.n2), in doubles,
    at Angstrom (1) and metre (1e-10) scales, with near-collinear and perpendicular geometries."""
    bond, dih = [], []
    for _ in range(n):
        sc = rng.choice([1.0, 1e-10, 1.5, 1e-9, 3.7e-11])
        ba = _vec(rng, sc)
        bc = _vec(rng, sc)
        shape = rng.random()
        if shape < 0.25:                         # near-collinear (angle near 0 or pi)
            eps = 2.0 ** rng.uniform(-50, -5)
            sgn = rng.choice([1.0, -1.0])
            bc = [sgn * v * rng.uniform(0.5, 2.0) + eps * sc * rng.uniform(-1, 1) for v in ba]
        elif shape < 0.4:                        # near-perpendicular
            c = _cross(ba, _vec(rng, sc))
            nn = math.sqrt(_dot(c, c)) or 1.0
            bc = [v / nn * sc + 2.0 ** rng.uniform(-50, -5) * sc * rng.uniform(-1, 1) for v in c]
        cr = _cross(ba, bc)
        bond.append((math.sqrt(_dot(cr, cr)), _dot(ba, bc)))
        b1, b2, b3 = _vec(rng, sc), _vec(rng, sc), _vec(rng, sc)
        if shape < 0.2:
            b3 = [v + 2.0 ** rng.uniform(-40, -5) * sc * rng.uniform(-1, 1) for v in b1]
        n1 = _cross(b1, b2)
        n2 = _cross(b2, b3)
        dih.append((math.sqrt(_dot(b2, b2)) * _dot(b1, n2), _dot(n1, n2)))
    return bond, dih


def args_atan2(rng, lim):
    sgn = lambda: rng.choice((1.0, -1.0))   # noqa: E731
    quad = [(sgn() * binade_uniform(rng, 1, -1074, 1023, signs=(1,))[0],
             sgn() * binade_uniform(rng, 1, -1074, 1023, signs=(1,))[0]) for _ in range(300_000)]
    diffs = []
    for _ in range(200_000):                     # every exponent difference, -2097 ... 2097
        d = rng.randint(-2097, 2097)
        lo, hi = max(-1074, -1074 - d), min(1023, 1023 - d)
        e = rng.randint(lo, hi)
        y = binade_uniform(rng, 1, e + d, e + d, signs=(1,))[0]
        x = binade_uniform(rng, 1, e, e, signs=(1,))[0]
        diffs.append((sgn() * y, sgn() * x))
    near_pi = [(sgn() * x * 2.0 ** -rng.uniform(0, 80), -x) for x in
               (binade_uniform(rng, 1, -900, 900, signs=(1,))[0] for _ in range(60_000))]
    near_pio2 = [(sgn() * y, sgn() * y * 2.0 ** -rng.uniform(0, 80)) for y in
                 (binade_uniform(rng, 1, -900, 900, signs=(1,))[0] for _ in range(60_000))]
    sub = []
    for _ in range(60_000):                      # quotients from 2^-1100 to 2^-1015 (x > 0): subnormal, and below
        eq = rng.randint(-1100, -1015)
        ex = rng.randint(-1074 - eq, 1023)
        x = binade_uniform(rng, 1, ex, ex, signs=(1,))[0]
        y = binade_uniform(rng, 1, eq + ex, eq + ex, signs=(1,))[0]
        sub.append((sgn() * y, x))
    for _ in range(20_000):                      # exact quotients, midpoints (2K+1)*2^-1075 among them
        k = rng.randint(1, 1 << rng.randint(1, 52)) | 1
        b = rng.randint(1, 1021)
        a = rng.choice([-1075, -1075, -1076, -1074, -1060, rng.randint(-1100, -1000)])
        y = math.ldexp(float(k), a + b)
        if y != 0.0 and math.isfinite(y):
            sub.append((sgn() * y, math.ldexp(1.0, b)))
            sub.append((sgn() * y * 3.0, math.ldexp(3.0, b)))
    sub += [(3 * 2.0 ** -60, 2.0 ** 1015), (-3 * 2.0 ** -60, 2.0 ** 1015), (5 * 2.0 ** -61, 2.0 ** 1015),
            (2.0 ** -1074, 1.5), (2.0 ** -1074, 2.0 ** 1023), (fb(3), 2.0)]
    jpts = []
    for _ in range(30_000):                      # |y/x| near (j + 1/2)/256, near j/256, near 1
        j = rng.randint(0, 255)
        x = sgn() * binade_uniform(rng, 1, -500, 500, signs=(1,))[0]
        for z in ((j + 0.5) / 256, j / 256 + 2.0 ** -rng.uniform(20, 52), 1.0 - 2.0 ** -rng.uniform(1, 53)):
            jpts.append((sgn() * abs(x) * z, x))
    jpts += [(v, v) for v in binade_uniform(rng, 2000, -1074, 1023)] + \
        [(v, -v) for v in binade_uniform(rng, 2000, -1074, 1023)]
    bond, dih = bond_and_dihedral(rng, 100_000)
    hard = [(h, 1.0) for h in HARD_ATAN] + [(-h, 1.0) for h in HARD_ATAN] + \
        [(h * 2.0 ** k, 2.0 ** k) for h in HARD_ATAN for k in (-1000, -60, -1, 1, 60, 900)] + \
        [(1.0, h) for h in HARD_ATAN] + [(-1.0, -h) for h in HARD_ATAN]
    return [
        ("special+hard", atan2_specials() + hard),
        ("quadrants, binade-uniform", quad),
        ("every exponent difference", diffs),
        ("near +-pi (|y| << |x|, x < 0)", near_pi),
        ("near +-pi/2 (|x| << |y|)", near_pio2),
        ("subnormal and exact quotients", sub),
        ("|y/x| near j/256 and 1, |y| = |x|", jpts),
        ("bond angles", bond),
        ("dihedral angles", dih),
    ]


def args_asin(rng, lim):
    """ganita's own (1.3.0): acos's families (asin x = π/2 − acos x, the same 1 − x² and √ and the same atan core),
    with the 2^-26 edge where asin returns x itself, the ±1/√2 branch between the two octants, and the published asin
    hard cases (HARD_ASIN) and their neighbours."""
    sp = list(SPECIALS) + [ulps(2.0 ** -26, d) for d in range(-3, 4)] + [-ulps(2.0 ** -26, d) for d in range(-3, 4)] + \
        [1.0000000000000002, -1.0000000000000002, 2.0, -2.0] + HARD_ASIN + [-h for h in HARD_ASIN] + \
        [ulps(h, d) for h in HARD_ASIN for d in range(-5, 6)] + [math.cos(h) for h in HARD_ACOS]
    near1 = [1.0 - 2.0 ** -rng.uniform(1, 53) for _ in range(100_000)] + \
        [-1.0 + 2.0 ** -rng.uniform(1, 53) for _ in range(80_000)] + around(1.0, 3000) + around(-1.0, 3000)
    near1 = [v for v in near1 if abs(v) <= 1.0]
    branch = []
    for v in (0.5, 0.7071067811865476, 0.7071067811865475, 0.25, 0.1, 2.0 ** -26):
        branch += around(v, 2000) + around(-v, 2000)
    return [
        ("special+hard", sp),
        ("[-1, 1]", [rng.uniform(-1.0, 1.0) for _ in range(330_000)]),
        ("near +-1", near1),
        ("near 0", [math.copysign(2.0 ** -rng.uniform(1, 60), rng.random() - 0.5) for _ in range(150_000)]),
        ("binade-uniform |x| < 1", [v for v in binade_uniform(rng, 220_000, -1074, -1)]),
        ("branch points +-1/2, +-1/sqrt2, 2^-26, ...", branch),
    ]


def args_atan(rng, lim):
    """ganita's own (1.3.1): atan2's families at (x, 1). atan2 reduces |x| ≤ 1 to the quotient |x|/1 and |x| > 1 to
    1/|x| (π/2 minus), with the atan table at j/256 and a tiny-quotient branch below 2^-59; Lefèvre and Muller's
    arctan worst cases (HARD_ATAN) and their neighbours."""
    sp = list(SPECIALS) + HARD_ATAN + [-h for h in HARD_ATAN] + [ulps(h, d) for h in HARD_ATAN for d in range(-5, 6)]
    edges = []
    for v in (2.0 ** -59, 2.0 ** -60, 2.0 ** -26, 2.0 ** -25, 1.0, 2.0 ** 59, 2.0 ** 60, 2.0 ** 53):
        edges += around(v, 300) + around(-v, 300)
    jpts = []
    for _ in range(40_000):                      # |x| or 1/|x| near (j + 1/2)/256 and j/256
        j = rng.randint(1, 255)
        for z in ((j + 0.5) / 256, j / 256 + 2.0 ** -rng.uniform(20, 52)):
            jpts.append(math.copysign(z, rng.random() - 0.5))
            jpts.append(math.copysign(1.0 / z, rng.random() - 0.5))
    return [
        ("special+hard", sp),
        ("binade-uniform", binade_uniform(rng, 300_000, -1074, 1023)),
        ("[-10, 10]", [rng.uniform(-10.0, 10.0) for _ in range(150_000)]),
        ("near 0 and the x-itself end", [math.copysign(2.0 ** -rng.uniform(15, 65), rng.random() - 0.5)
                                         for _ in range(60_000)] + edges),
        ("|x| or 1/|x| near j/256", jpts),
        ("huge |x|, the pi/2 end", [math.copysign(2.0 ** rng.uniform(20, 1023), rng.random() - 0.5)
                                    for _ in range(40_000)]),
    ]


def args_atanf(rng, lim):
    """ganita's own (1.3.1): atanf's families, with every midpoint argument of the scan (added by gen_args)."""
    sp = list(SPECIALS32) + [s * v for v in (2.0 ** -12, 2.0 ** -13, 1.0, 2.0 ** 12, 2.0 ** 24, F32_MAX)
                             for s in (1.0, -1.0)]
    jpts = []
    for _ in range(5_000):
        j = rng.randint(1, 255)
        for z in ((j + 0.5) / 256, j / 256 + 2.0 ** -rng.uniform(10, 23)):
            jpts.append(f32(math.copysign(z, rng.random() - 0.5)))
            jpts.append(f32(math.copysign(1.0 / z, rng.random() - 0.5)))
    return [
        ("special+hard", sp),
        ("binade-uniform", binade_uniform32(rng, 60_000, -149, 127)),
        ("[-20, 20]", [f32(rng.uniform(-20.0, 20.0)) for _ in range(20_000)]),
        ("near +-1", around32(1.0, 3000) + around32(-1.0, 3000)),
        ("|x| or 1/|x| near j/256", jpts),
    ]


def args_acos(rng, lim):
    sp = list(SPECIALS) + [ulps(2.0 ** -56, d) for d in range(-3, 4)] + [-ulps(2.0 ** -56, d) for d in range(-3, 4)] + \
        [1.0000000000000002, -1.0000000000000002, 2.0, -2.0] + HARD_ACOS + [-h for h in HARD_ACOS] + \
        [math.sin(h) for h in HARD_ASIN] + [ulps(h, d) for h in HARD_ACOS for d in range(-5, 6)]
    near1 = [1.0 - 2.0 ** -rng.uniform(1, 53) for _ in range(100_000)] + \
        [-1.0 + 2.0 ** -rng.uniform(1, 53) for _ in range(80_000)] + around(1.0, 3000) + around(-1.0, 3000)
    near1 = [v for v in near1 if abs(v) <= 1.0]
    branch = []
    for v in (0.5, 0.7071067811865476, 0.7071067811865475, 0.25, 0.1):
        branch += around(v, 2000) + around(-v, 2000)
    return [
        ("special+hard", sp),
        ("[-1, 1]", [rng.uniform(-1.0, 1.0) for _ in range(330_000)]),
        ("near +-1", near1),
        ("near 0", [math.copysign(2.0 ** -rng.uniform(1, 60), rng.random() - 0.5) for _ in range(150_000)]),
        ("binade-uniform |x| < 1", [v for v in binade_uniform(rng, 220_000, -1074, -1)]),
        ("branch points +-1/2, +-1/sqrt2, ...", branch),
        ("PR-like (-q/2)/sqrt(-p^3/27)", [math.copysign(min(1.0, rng.uniform(0, 1) ** 0.25), rng.random() - 0.5)
                                         for _ in range(100_000)]),
    ]


def args_log(rng, lim):
    edges = []
    for _ in range(40_000):     # interval edges of the 512-entry table, in random binades
        j = rng.randrange(0, 512)
        e = rng.randint(-1021, 1022)
        b = 0x3FE7FC0000000000 + j * (1 << 43) + rng.randint(-4, 4)
        b = (b & 0x000FFFFFFFFFFFFF) | (((b >> 52) + e) << 52)
        if 0 < b < 0x7FF0000000000000:
            edges.append(fb(b))
    return [
        ("special+hard", list(SPECIALS) + HARD_LN + [-1.0, -INF, -2.5]),
        ("powers of 10", [10.0 ** k for k in range(-30, 31)]
         + [ulps(10.0 ** k, d) for k in range(-25, 26) for d in range(-50, 51) if d]),
        ("binade-uniform", binade_uniform(rng, N_UNIFORM, -1074, 1023, signs=(1,))),
        ("negative", binade_uniform(rng, 20_000, -1074, 1023, signs=(-1,))),
        ("near 1", [rng.uniform(1 - 2.0 ** -6, 1 + 2.0 ** -6) for _ in range(150_000)] + around(1.0, 3000)),
        ("[0.5,2]", [rng.uniform(0.5, 2.0) for _ in range(50_000)]),
        ("subnormal x", [fb(rng.randrange(1, 1 << 52)) for _ in range(30_000)]),
        ("table edges", edges),
    ]


# Published hard pow cases (Hubrecht, Jeannerod and Zimmermann, "Towards a correctly-rounded and fast power
# function in binary64 arithmetic", ARITH 2023, slides 2, 5 and 6): libraries that misrounded them.
HARD_POW = [
    (float.fromhex("0x1.0fbcd29b56829p-1"), float.fromhex("0x1.57347b643eac2p-1")),
    (float.fromhex("0x1.30b3e414e3d3bp-1"), float.fromhex("0x1.a6c0a38da8066p-1")),
    (float.fromhex("0x1.470574d68e0afp+1"), float.fromhex("0x1.02e0706205c0ep+1")),
    (float.fromhex("0x1.f80b060553772p-1"), float.fromhex("0x1.99cp+13")),      # 49 identical bits
    (float.fromhex("0x1.524ebae943097p+1"), float.fromhex("0x1.ep-2")),         # 64 identical bits
]


def pow_specials():
    """Every C99 Annex F special pair, over the special values of x and y."""
    xs = [0.0, -0.0, 1.0, -1.0, INF, -INF, NAN, 0.5, -0.5, 2.0, -2.0, fb(1), -fb(1), 1.5, -1.5,
          fb(0x7FEFFFFFFFFFFFFF), -fb(0x7FEFFFFFFFFFFFFF), 10.0, -10.0]
    ys = [0.0, -0.0, 1.0, -1.0, 2.0, -2.0, 3.0, -3.0, 0.5, -0.5, 2.5, -2.5, INF, -INF, NAN,
          fb(0x7FEFFFFFFFFFFFFF), -fb(0x7FEFFFFFFFFFFFFF), 2.0 ** 53, 2.0 ** 53 + 2, 2.0 ** 53 - 1,
          -(2.0 ** 53 - 1), 2.0 ** 64, 2.0 ** 63 + 2 ** 11, fb(1), -fb(1), 1e-300, 1075.0, -1075.0]
    return [(x, y) for x in xs + NANS for y in ys + NANS]


def args_pow(rng, lim):
    """(x, y) pairs over the regions that matter, by section."""
    def t_over(lo, hi, n, xgen):
        out = []
        for _ in range(n):
            x = xgen()
            l = math.log(x)
            if l == 0.0:
                continue
            out.append((x, rng.uniform(lo, hi) / l))
        return out
    pos = lambda: binade_uniform(rng, 1, -1074, 1023, signs=(1,))[0]                  # noqa: E731
    near1 = lambda: 1.0 + math.copysign(2.0 ** rng.uniform(-52, -1), rng.random() - 0.5)   # noqa: E731
    exact = []
    for m in (1, 3, 5, 7, 9, 11, 13, 15, 17, 21, 25, 27, 49, 81, 125, 243, 625, 2187, 3**10, 3**20, 3**33, 5**22,
              7**18):
        for e in range(-1100, 1050, 37):
            x = math.ldexp(float(m), e) if -1200 < e + m.bit_length() < 1024 else 0.0
            if not (0 < x < INF) or x != x:
                continue
            for n in range(1, 41):
                exact.append((x, float(n)))
                exact.append((x, -float(n)))
    for a in (1, 3, 5, 7, 9, 11, 13, 15, 27, 31, 101, 1001, 3**6, 65535, 2**26 - 1):
        for e in range(-540, 520, 23):
            for k, root in ((1, 2), (2, 4), (3, 8), (1, 2)):
                if a ** root >= 2 ** 53 or not (-1074 < root * e + (a ** root).bit_length() < 1024):
                    continue
                x = math.ldexp(float(a ** root), root * e)
                if not (0 < x < INF):
                    continue
                for n in range(1, 36, 2):
                    exact.append((x, n / 2 ** k))
                    exact.append((x, -n / 2 ** k))
    for e in range(-1080, 1024):                       # powers of two: exact, the tie 2^-1075, out of range
        for y in (0.5, 1.5, 2.0, 3.0, -0.5, -1.0, 0.25, 1.25):
            exact.append((math.ldexp(1.0, max(e, -1074)), y))
    exact += [(3 * 2.0 ** -215, 5.0), (9 * 2.0 ** -430, 2.5), (0.5, 1075.0), (0.5, 1074.0), (2.0, -1075.0),
              (4.0, -537.5), (0.25, 537.5), (10.0, 23.0), (10.0, 22.0), (27.0, float.fromhex("0x1.5555555555555p-2"))]
    sq = []                                            # perfect squares and cubes with y = 0.5, 1.5, 2.5, 1/3
    for _ in range(20_000):
        a = rng.randrange(1, 1 << 26)
        e = rng.randint(-330, 330)
        xs = math.ldexp(float(a * a), 2 * e)
        xc = math.ldexp(float(a ** 3), 3 * e) if a < (1 << 17) else xs
        for y in (0.5, 1.5, 2.5, -0.5, float.fromhex("0x1.5555555555555p-2")):
            sq.append((xs, y))
            sq.append((xc, y))
    negint = []
    for _ in range(60_000):
        x = -binade_uniform(rng, 1, -60, 60, signs=(1,))[0]
        n = rng.choice([rng.randint(-300, 300), rng.randint(-40, 40), 2 ** 53 + 2 * rng.randint(0, 99),
                        2 ** 53 - 1 - 2 * rng.randint(0, 99), rng.randint(-2000, 2000)])
        negint.append((x, float(n)))
    return [
        ("special+hard", pow_specials() + HARD_POW),
        ("x binade-uniform, y in [-1100,1100]", [(pos(), rng.uniform(-1100.0, 1100.0)) for _ in range(250_000)]),
        ("x binade-uniform, |y ln x| <= 745", t_over(-745.0, 709.0, 200_000, pos)),
        ("typical x in (0,100], y in [-10,10]",
         [(rng.uniform(1e-3, 100.0), rng.uniform(-10.0, 10.0)) for _ in range(50_000)]),
        ("subnormal results", t_over(-745.2, -708.3, 80_000, pos)),
        ("overflow end", t_over(700.0, 709.8, 60_000, pos)),
        ("x near 1, huge y", t_over(-745.0, 709.0, 120_000, near1)),
        ("x subnormal", [(fb(rng.randrange(1, 1 << 52)), rng.uniform(-1.5, 1.5)) for _ in range(30_000)]),
        ("negative x, integer y", negint),
        ("exact and midpoint families", exact),
        ("squares/cubes, y = 1/2, 3/2, 5/2, 1/3", sq),
        ("tiny |y|", [(pos(), math.copysign(2.0 ** rng.uniform(-80, -20), rng.random() - 0.5)) for _ in range(30_000)]),
        ("y = 2.5 (x^2.5)", [(binade_uniform(rng, 1, -500, 409, signs=(1,))[0], 2.5) for _ in range(40_000)]),
    ]


F32_MAX = fb32(0x7F7FFFFF)


F32_MIN = 2.0 ** -126


F32_SUB = fb32(1)


SPECIALS32 = [0.0, -0.0, INF, -INF, NAN, F32_SUB, -F32_SUB, F32_MIN, -F32_MIN, F32_MAX, -F32_MAX, 1.0, -1.0, 2.0,
              0.5, 10.0, f32(0.1), -f32(0.1), fb32(0x007FFFFF), 2.0 ** -24, -2.0 ** -24, 2.0 ** -25, -2.0 ** -25,
              2.0 ** -12, -2.0 ** -12, 2.0 ** -6, -2.0 ** -6, 88.0, -88.0, 100.0, -100.0]


def ulps32(x, k):
    """The binary32 x moved k ulps along the ordered bit line, staying finite."""
    b = f32_bits(x)
    o = b if b < 0x80000000 else -(b & 0x7FFFFFFF)
    o += k
    y = fb32(o if o >= 0 else ((-o) | 0x80000000))
    return y if math.isfinite(y) else x


def around32(x, k):
    return [ulps32(x, d) for d in range(-k, k + 1)]


def binade_uniform32(rng, n, emin, emax, signs=(1, -1)):
    """n binary32 values with a uniformly random binade 2^e (emin <= e <= emax, the subnormal binades too) and a
    uniformly random significand in it."""
    out = []
    for _ in range(n):
        e = rng.randint(emin, emax)
        if e < -126:
            k = e + 149
            b = (1 << k) | rng.randrange(0, 1 << k)
        else:
            b = ((e + 127) << 23) | rng.randrange(0, 1 << 23)
        out.append(rng.choice(signs) * fb32(b))
    return out


def f32_mid(b):
    """1 if the binary64 bits b are a binary32 midpoint (halfway between adjacent binary32 values, subnormal ones and
    f32::MAX / 2^128 included), as src/crf32.cyr's `_shar_f32_is_mid` decides; else 0."""
    eb = (b >> 52) & 0x7FF
    e = eb - 1023
    if eb == 0 or eb == 0x7FF or e >= 128 or e < -150:
        return 0
    m = (b & 0xFFFFFFFFFFFFF) | (1 << 52)
    s = 28 if e >= -126 else -e - 98            # the midpoint grid is 2^(e−24), or 2^-150 below 2^-126
    return int(m & ((2 << s) - 1) == 1 << s)


def near_mid32(rng, fns, emin, emax, signs, quick):
    """Binary32 arguments, binade-uniform with |x| in [2^emin, 2^(emax+1)), whose binary64 result under one of fns
    (the host libm's, within an ulp of the correctly rounded one) lies within MID_W binary64 ulps of a binary32
    midpoint, from a pool of POOL (normal binary32 results; the screen reads the low 29 significand bits)."""
    n = POOL // QUICK_DIV if quick else POOL
    raw = array.array("Q")
    raw.frombytes(rng.randbytes(8 * n))
    nb, e0 = emax - emin + 1, emin + 127
    sg = 0x80000000 if signs else 0
    us = array.array("I", ((((u >> 23) & 0xFFFFF) % nb + e0) << 23 | (u & 0x7FFFFF) | ((u >> 32) & sg) for u in raw))
    del raw
    fl = array.array("f")
    fl.frombytes(us.tobytes())
    xs = fl.tolist()
    del us, fl
    keep = set()
    for fn in fns:
        q = array.array("Q")
        q.frombytes(array.array("d", map(fn, xs)).tobytes())
        keep.update(i for i, b in enumerate(q) if ((b - 0x10000000 + MID_W) & 0x1FFFFFFF) <= 2 * MID_W)
    return [xs[i] for i in sorted(keep)]


def args_expf(rng, lim):
    ovf, unf, sub = lim["EXPF_OVF"], lim["EXPF_UNF"], lim["EXPF_SUB"]
    edges = [2.0 ** -24, 2.0 ** -25, 2.0 ** -26, 2.0 ** -27, 2.0 ** -30]
    return [
        ("special+hard", list(SPECIALS32) + [ovf, unf, sub, -ovf]),
        ("binade-uniform", binade_uniform32(rng, 90_000, -149, 6)),
        ("typical [-104, 89]", [f32(rng.uniform(-104.0, 89.0)) for _ in range(20_000)]),
        ("[-1, 1]", [f32(rng.uniform(-1.0, 1.0)) for _ in range(10_000)]),
        ("subnormal results", [f32(rng.uniform(unf, sub)) for _ in range(10_000)]),
        ("thresholds+-ulps", around32(ovf, 2000) + around32(unf, 2000) + around32(sub, 2000)),
        ("near 1: |x| near 2^-24 ... 2^-30", [ulps32(s * v, d) for v in edges for s in (1.0, -1.0)
                                              for d in range(-300, 301)]),
    ]


def args_logf(rng, lim):
    p10 = [f32(10.0 ** k) for k in range(-45, 39)]
    p10 = [v for v in p10 if 0.0 < v < INF]
    p10 += [ulps32(f32(10.0 ** k), d) for k in range(-30, 31) for d in range(-50, 51) if d]
    return [
        ("special+hard", list(SPECIALS32) + [-1.0, -INF, -2.5]),
        ("powers of 10", p10),
        ("binade-uniform", binade_uniform32(rng, 100_000, -149, 127, signs=(1,))),
        ("negative", binade_uniform32(rng, 2_000, -149, 127, signs=(-1,))),
        ("near 1", [f32(rng.uniform(1 - 2.0 ** -6, 1 + 2.0 ** -6)) for _ in range(20_000)] + around32(1.0, 3000)),
        ("[0.5, 2]", [f32(rng.uniform(0.5, 2.0)) for _ in range(10_000)]),
        ("subnormal x", [fb32(rng.randrange(1, 1 << 23)) for _ in range(5_000)]),
    ]


def args_sc32(rng, lim):
    sp = list(SPECIALS32) + [f32(k * PI / 2) for k in range(-40, 41)] + \
        [ulps32(f32(k * PI / 2), d) for k in range(1, 9) for d in (-2, -1, 1, 2)] + \
        [f32(2 * PI), f32(-2 * PI), f32(PI), f32(-PI), 2.0 ** 20, ulps32(2.0 ** 20, -1), 2.0 ** 127, F32_MAX] + \
        [ulps32(s * v, d) for v in (2.0 ** -12, 2.0 ** -27) for s in (1.0, -1.0) for d in range(-3, 4)]
    mids = [fb32(b) for b in SIN_MID32 + COS_MID32]
    hard = mids + [ulps32(x, d) for x in mids for d in (-2, -1, 1, 2)]
    near = []
    for _ in range(5_000):                         # RN(k π/2) ± ulps, k < 2^40
        k = rng.choice([rng.randint(1, 64), rng.randint(1, 1 << 12), rng.randint(1, 1 << 20), rng.randint(1, 1 << 40)])
        x = f32(_kpio2(k))
        for d in (rng.randint(-40, 40), rng.randint(-3, 3), 0, rng.randint(-2000, 2000)):
            near.append(math.copysign(ulps32(x, d), rng.random() - 0.5))
    closest = closest_to_pio2_multiples(24, 127)
    closest = [ulps32(x, d) for x in closest for d in (-1, 0, 1)]
    closest += [-x for x in closest]
    tiny = [math.copysign(f32(2.0 ** rng.uniform(-149, -10)), rng.random() - 0.5) for _ in range(10_000)]
    tiny += [ulps32(s * v, d) for v in (2.0 ** -12, 2.0 ** -27) for s in (1.0, -1.0) for d in range(-500, 501)]
    return [
        ("special+hard", sp + hard),
        ("binade-uniform", binade_uniform32(rng, 60_000, -149, 127)),
        ("[-8, 8]", [f32(rng.uniform(-8.0, 8.0)) for _ in range(20_000)]),
        ("near k*pi/2 (k < 2^40)", near),
        ("closest to k*pi/2 per binade", closest),
        ("huge [2^20, 2^128)", binade_uniform32(rng, 10_000, 20, 127)),
        ("tiny |x|, the 2^-12 and 2^-27 edges", tiny),
    ]


def args_asinf(rng, lim):
    """ganita's own (1.3.0): acosf's families, with the 2^-26 edge where asin returns x and the ±1/√2 branch."""
    sp = list(SPECIALS32) + [s * ulps32(2.0 ** -26, d) for d in range(-3, 4) for s in (1.0, -1.0)] + \
        [ulps32(1.0, 1), -ulps32(1.0, 1), 2.0, -2.0, 1.5, -1.5]
    near1 = [f32(1.0 - 2.0 ** -rng.uniform(1, 24)) for _ in range(15_000)] + \
        [f32(-1.0 + 2.0 ** -rng.uniform(1, 24)) for _ in range(10_000)] + around32(1.0, 3000) + around32(-1.0, 3000)
    near1 = [v for v in near1 if abs(v) <= 1.0]
    branch = []
    for v in (0.5, f32(0.7071067811865476), 0.25, f32(0.1), 2.0 ** -12):
        branch += around32(v, 500) + around32(-v, 500)
    return [
        ("special+hard", sp),
        ("[-1, 1]", [f32(rng.uniform(-1.0, 1.0)) for _ in range(60_000)]),
        ("near +-1", near1),
        ("near 0", [f32(math.copysign(2.0 ** -rng.uniform(1, 60), rng.random() - 0.5)) for _ in range(30_000)]),
        ("binade-uniform |x| < 1", binade_uniform32(rng, 40_000, -149, -1)),
        ("branch points +-1/2, +-1/sqrt2, ...", branch),
    ]


def args_acosf(rng, lim):
    sp = list(SPECIALS32) + [s * ulps32(2.0 ** -56, d) for d in range(-3, 4) for s in (1.0, -1.0)] + \
        [ulps32(1.0, 1), -ulps32(1.0, 1), 2.0, -2.0, 1.5, -1.5]
    near1 = [f32(1.0 - 2.0 ** -rng.uniform(1, 24)) for _ in range(15_000)] + \
        [f32(-1.0 + 2.0 ** -rng.uniform(1, 24)) for _ in range(10_000)] + around32(1.0, 3000) + around32(-1.0, 3000)
    near1 = [v for v in near1 if abs(v) <= 1.0]
    branch = []
    for v in (0.5, f32(0.7071067811865476), 0.25, f32(0.1)):
        branch += around32(v, 500) + around32(-v, 500)
    return [
        ("special+hard", sp),
        ("[-1, 1]", [f32(rng.uniform(-1.0, 1.0)) for _ in range(60_000)]),
        ("near +-1", near1),
        ("near 0", [f32(math.copysign(2.0 ** -rng.uniform(1, 60), rng.random() - 0.5)) for _ in range(30_000)]),
        ("binade-uniform |x| < 1", binade_uniform32(rng, 40_000, -149, -1)),
        ("branch points +-1/2, +-1/sqrt2, ...", branch),
    ]


def args_atan2f(rng, lim):
    vals = [0.0, -0.0, F32_SUB, -F32_SUB, 1.0, -1.0, 2.0, -0.5, F32_MAX, -F32_MAX, INF, -INF, NAN, 3.0, -3.0,
            F32_MIN, -F32_MIN, f32(1e30), -f32(1e-30)]
    sgn = lambda: rng.choice((1.0, -1.0))                                       # noqa: E731
    bu = lambda e0, e1: binade_uniform32(rng, 1, e0, e1, signs=(1,))[0]         # noqa: E731
    quad = [(sgn() * bu(-149, 127), sgn() * bu(-149, 127)) for _ in range(50_000)]
    diffs = []
    for _ in range(40_000):                      # every exponent difference, -276 ... 276
        d = rng.randint(-276, 276)
        e = rng.randint(max(-149, -149 - d), min(127, 127 - d))
        diffs.append((sgn() * bu(e + d, e + d), sgn() * bu(e, e)))
    near_pi = [(sgn() * f32(x * 2.0 ** -rng.uniform(0, 40)), -x) for x in (bu(-100, 100) for _ in range(10_000))]
    near_pio2 = [(sgn() * y, sgn() * f32(y * 2.0 ** -rng.uniform(0, 40)))
                 for y in (bu(-100, 100) for _ in range(10_000))]
    sub = []                                     # kimiya's binary64 family at binary32's subnormal end
    for _ in range(10_000):                      # quotients from 2^-170 to 2^-120 (x > 0): subnormal, and below
        eq = rng.randint(-170, -120)
        ex = rng.randint(-149 - eq, 127)
        sub.append((sgn() * bu(eq + ex, eq + ex), bu(ex, ex)))
    for _ in range(5_000):                       # exact quotients, midpoints (2K+1)*2^-150 among them
        k = rng.randint(1, 1 << rng.randint(1, 22)) | 1
        b = rng.randint(1, 100)
        a = rng.choice([-150, -150, -151, -149, -140, rng.randint(-170, -130)])
        for y, x in ((math.ldexp(float(k), a + b), math.ldexp(1.0, b)),
                     (math.ldexp(3.0 * k, a + b), math.ldexp(3.0, b))):
            if y != 0.0 and f32(y) == y:
                sub.append((sgn() * y, x))
    jpts = []
    for _ in range(5_000):                       # |y/x| near (j + 1/2)/256, near j/256, near 1
        j = rng.randint(0, 255)
        x = sgn() * bu(-60, 60)
        for z in ((j + 0.5) / 256, j / 256 + 2.0 ** -rng.uniform(10, 23), 1.0 - 2.0 ** -rng.uniform(1, 24)):
            jpts.append((sgn() * f32(abs(x) * z), x))
    jpts += [(v, v) for v in binade_uniform32(rng, 2000, -149, 127)] + \
        [(v, -v) for v in binade_uniform32(rng, 2000, -149, 127)]
    return [
        ("special+hard", [(y, x) for y in vals for x in vals]),
        ("quadrants, binade-uniform", quad),
        ("every exponent difference", diffs),
        ("near +-pi (|y| << |x|, x < 0)", near_pi),
        ("near +-pi/2 (|x| << |y|)", near_pio2),
        ("subnormal and exact quotients", sub),
        ("|y/x| near j/256 and 1, |y| = |x|", jpts),
    ]


def args_powf(rng, lim):
    """binary32 pow: C99's specials over a grid of binary32 values; exact cases (`_km_pow_exact`'s: small integer
    powers, powers of two, squares and square roots of exact values); binade-uniform bases with exponents across
    [-8, 8] and integers; negative bases with integer exponents; results near binary32's overflow, underflow and
    subnormal range."""
    vals = [0.0, -0.0, 1.0, -1.0, 0.5, -0.5, 2.0, -2.0, 3.0, F32_SUB, -F32_SUB, F32_MIN, F32_MAX, INF, -INF, NAN,
            f32(0.33), -f32(0.33), f32(1e-3), f32(1e4)]
    spec = [(x, y) for x in vals for y in vals]
    exact = []
    for _ in range(20_000):
        a = rng.randint(2, 4095)
        p = rng.randint(1, 12)
        exact.append((float(a), float(p)))
        exact.append((float(a * a), 0.5))
        k = rng.randint(-60, 60)
        exact.append((math.ldexp(1.0, k), f32(rng.choice((0.5, 0.25, 1.5, 3.0, -0.5, -2.0)))))
    bu = lambda e0, e1: binade_uniform32(rng, 1, e0, e1, signs=(1,))[0]       # noqa: E731
    wide = [(bu(-149, 127), f32(rng.uniform(-8.0, 8.0))) for _ in range(60_000)]
    wide += [(bu(-149, 127), float(rng.randint(-20, 20))) for _ in range(20_000)]
    neg = [(-bu(-40, 40), float(rng.randint(-9, 9))) for _ in range(20_000)]
    edge = []
    for _ in range(20_000):                       # x^y near 2^128, 2^-126 and 2^-149: y = t / log2 x
        x = bu(-20, 20)
        if x == 1.0:
            continue
        t = rng.choice((128.0, -126.0, -149.0)) + rng.uniform(-1.0, 1.0)
        y = f32(t / math.log2(x))
        edge.append((x, y))
    return [
        ("special+hard", spec),
        ("exact cases", exact),
        ("binade-uniform bases", wide),
        ("negative bases, integer exponents", neg),
        ("near overflow, underflow, subnormal", edge),
    ]


# ── from kimiya 2.0.1's scripts/oracle/cr_verify.py ──


def args_expm1(rng, lim):
    ovf, m1 = lim["EXPM1_OVF"], lim["EXPM1_M1"]
    red = []
    for _ in range(40_000):     # ± multiples of ln 2 / 512 and of ln 2 (j = 0, r ≈ 0; E changes)
        k = rng.randint(-30_000, 30_000)
        red.append(ulps(k * LN2 / 512, rng.randint(-3, 3)))
        red.append(ulps(rng.randint(-60, 60) * LN2, rng.randint(-200, 200)))
    return [
        ("special+hard", list(SPECIALS) + HARD_EXP + [-h for h in HARD_EXP]),
        ("binade-uniform", binade_uniform(rng, N_UNIFORM, -1074, 9)),
        ("typical [-40,40]", [rng.uniform(-40.0, 40.0) for _ in range(50_000)]),
        ("[-1,1]", [rng.uniform(-1.0, 1.0) for _ in range(50_000)]),
        ("near 0 (|x|<2^-6)", [math.copysign(2.0 ** rng.uniform(-60, -6), rng.random() - 0.5) for _ in range(150_000)]
         + around(2.0 ** -6, 2000) + around(-2.0 ** -6, 2000) + around(2.0 ** -53, 500) + around(-2.0 ** -53, 500)),
        ("the -1 end", around(m1, 3000) + [rng.uniform(-40.0, -30.0) for _ in range(30_000)]),
        ("overflow end", [rng.uniform(700.0, ovf + 0.01) for _ in range(20_000)] + around(ovf, 1000) + around(708.0, 500)),
        ("k·ln2/512, k·ln2", red),
    ]


# ── from bodh 2.0.1's scripts/golden/cr_verify.py (ushma's tanh, bodh's log1p and log2) ──


def args_tanh(rng, lim):
    """ushma's own (its M0 part 2c-3): the regions where the tanh changes path or the rounding is delicate."""
    one = lim["TANH_ONE"]
    tiny = 2.0 ** -27
    red = []
    for _ in range(30_000):     # 2a at the exp core's reduction points: K·ln2/512 and (K + 1/2)·ln2/512, 2a ≤ 38.2
        kk = rng.randint(1, 28_200)
        red.append(ulps((kk + 0.5) * LN2 / 1024, rng.randint(-3, 3)))
        red.append(ulps(kk * LN2 / 1024, rng.randint(-3, 3)))
    sgn = lambda: rng.choice((1.0, -1.0))
    return [
        ("special", list(SPECIALS) + [one, -one, ulps(one, 1), -ulps(one, 1), tiny, -tiny, ulps(tiny, -1),
                                      -ulps(tiny, -1), 2.0 ** -7, -2.0 ** -7, 19.0, 20.0, 50.0, 709.0]),
        ("binade-uniform |x| < 64", binade_uniform(rng, N_UNIFORM, -1074, 5)),
        ("typical [-20,20]", [rng.uniform(-20.0, 20.0) for _ in range(100_000)]),
        ("fins: mL in [0,50]", [rng.uniform(0.0, 50.0) for _ in range(50_000)]),
        ("[-1,1]", [rng.uniform(-1.0, 1.0) for _ in range(50_000)]),
        ("tiny end 2^-27", around(tiny, 3000) + around(-tiny, 3000)
         + [sgn() * 2.0 ** rng.uniform(-40, -20) for _ in range(60_000)]),
        ("expm1 branch 2a = 2^-6", around(2.0 ** -7, 2000) + around(-2.0 ** -7, 2000)),
        ("the 1 end", around(one, 3000) + around(-one, 3000) + [sgn() * rng.uniform(15.0, 19.1) for _ in range(30_000)]),
        ("2a at K·ln2/512", red),
    ]


def args_log1p(rng, lim):
    """log1p (pramana's): the regions where it changes path. |x| < 2^-60 returns x; |x| < 2^-10 is ln's core on x
    itself; otherwise 1 + x = s + t exactly (TwoSum) and ln s + log1p(t/s). The −1 end, where 1 + x is tiny, and x
    where 1 + x is exact or rounds."""
    sgn = lambda: rng.choice((1.0, -1.0))
    neg = [-x for x in binade_uniform(rng, 200_000, -1074, -1, signs=(1,))] + \
        [ulps(-1.0, k) for k in range(1, 3001)]
    return [
        ("special", list(SPECIALS) + [-1.0, ulps(-1.0, 1), -0.5, -0.9999999999999999, -2.0, 2.0 ** -60,
                                      -(2.0 ** -60), 2.0 ** -10, -(2.0 ** -10)]),
        ("binade-uniform x > 0", binade_uniform(rng, N_UNIFORM // 2, -1074, 1023, signs=(1,))),
        ("x in (-1, 0)", neg),
        ("the 2^-60 switch", around(2.0 ** -60, 3000) + around(-(2.0 ** -60), 3000)),
        ("the 2^-10 switch", around(2.0 ** -10, 3000) + around(-(2.0 ** -10), 3000)
         + [sgn() * 2.0 ** rng.uniform(-60, -10) for _ in range(150_000)]),
        ("1 + x exact or rounding", [math.ldexp(float(rng.randint(1, 1 << 52)), -rng.randint(0, 52))
                                     for _ in range(60_000)] + [rng.uniform(-0.99, 10.0) for _ in range(60_000)]),
        ("bodh: -alpha, alpha in (0, 1)", [-rng.random() for _ in range(40_000)]),
    ]


def args_log2(rng, lim):
    """log2 (pramana's): exact at the powers of 2; near 1, where the result is tiny; the ln table's interval edges;
    subnormal x; bodh's Fitts (2D/W, D/W + 1) and Hick (n, n + 1) arguments."""
    pw = [math.ldexp(1.0, k) for k in range(-1074, 1024)]
    near = [ulps(p, d) for p in (math.ldexp(1.0, k) for k in range(-1020, 1024, 7)) for d in (-3, -2, -1, 1, 2, 3)]
    sections = args_log(rng, lim)
    return [
        ("special", list(SPECIALS) + [-1.0, -INF, -2.5] + HARD_LN),
        ("powers of 2 (exact)", pw),
        ("powers of 2, +-3 ulps", near),
        ("binade-uniform", binade_uniform(rng, N_UNIFORM, -1074, 1023, signs=(1,))),
        ("near 1", [rng.uniform(1 - 2.0 ** -6, 1 + 2.0 ** -6) for _ in range(150_000)] + around(1.0, 3000)),
        ("subnormal x", [fb(rng.randrange(1, 1 << 52)) for _ in range(30_000)]),
        ("table edges (ln's)", dict(sections)["table edges"]),
        ("bodh: integers 1..2^17, Fitts' ratios", [float(n) for n in range(1, 1 << 17)]
         + [rng.uniform(1.0, 1e6) for _ in range(40_000)]),
    ]


# ════ ganita's own families ════

def pyth_triples(rng, n, cmin_bits, cmax_bits, leg_bits, odd_c=True):
    """n primitive Pythagorean triples (a, b, c), a² + b² = c², with c in [2^cmin_bits, 2^cmax_bits) (odd when
    odd_c: Euclid's c = m² + n² with m, n coprime of opposite parity is always odd) and both legs below 2^leg_bits."""
    out = []
    lo = math.isqrt(1 << (cmin_bits - 1))
    hi = math.isqrt(1 << cmax_bits)
    tries = 0
    while len(out) < n and tries < 200 * n:
        tries += 1
        m = rng.randint(lo, hi)
        k = rng.randint(1, m - 1)
        if (m - k) % 2 == 0 or math.gcd(m, k) != 1:
            continue
        a, b, c = m * m - k * k, 2 * m * k, m * m + k * k
        if (1 << cmin_bits) <= c < (1 << cmax_bits) and a < (1 << leg_bits) and b < (1 << leg_bits):
            out.append((a, b, c))
    return out


def args_hypot(rng, lim):
    """hypot (impetus's): the specials; exact results (triples with c ≤ 53 bits) and exact binary64 midpoints
    (triples with a 54-bit odd c and 53-bit legs), scaled across the exponent range, subnormal included; every
    exponent difference; the filing's |x|, |y| < 10; results in the first normal binade and below (the slow path's
    subnormal grid); the overflow end; b/a at the 2^-54 switch."""
    sp = [0.0, -0.0, INF, -INF, NAN, fb(1), -fb(1), fb(0x0010000000000000), fb(0x000FFFFFFFFFFFFF),
          fb(0x7FEFFFFFFFFFFFFF), -fb(0x7FEFFFFFFFFFFFFF), 1.0, -1.0, 3.0, 4.0, 0.5, 2.0 ** -1022, 1e300,
          1e-300] + NANS
    special = [(x, y) for x in sp for y in sp] + [(3.0, 4.0), (5.0, 12.0), (2.0 ** 1023, 2.0 ** 1023),
                                                   (fb(3), fb(4)), (1.0, 2.0 ** -54), (1.0, ulps(2.0 ** -54, 1))]
    exact = []
    for a, b, c in pyth_triples(rng, 3_000, 10, 53, 53) + pyth_triples(rng, 3_000, 53, 54, 53):
        for e in (0, rng.randint(-1074, 970), rng.randint(-1100, -1000), rng.randint(900, 970),
                  rng.randint(-200, 200)):
            x, y = math.ldexp(float(a), e), math.ldexp(float(b), e)
            if x != 0.0 and y != 0.0 and math.isfinite(x) and math.isfinite(y) and \
                    math.ldexp(x, -e) == a and math.ldexp(y, -e) == b:
                exact.append((rng.choice((1.0, -1.0)) * x, rng.choice((1.0, -1.0)) * y))
    sgn = lambda: rng.choice((1.0, -1.0))   # noqa: E731
    bu = lambda e0, e1: binade_uniform(rng, 1, e0, e1, signs=(1,))[0]   # noqa: E731
    quad = [(sgn() * bu(-1074, 1023), sgn() * bu(-1074, 1023)) for _ in range(100_000)]
    diffs = []
    for _ in range(150_000):
        d = rng.choice([rng.randint(-60, 60), rng.randint(-60, 60), rng.randint(-2097, 2097)])
        e = rng.randint(max(-1074, -1074 - d), min(1023, 1023 - d))
        diffs.append((sgn() * bu(e + d, e + d), sgn() * bu(e, e)))
    typ = [(rng.uniform(-10.0, 10.0), rng.uniform(-10.0, 10.0)) for _ in range(100_000)]
    low = [(sgn() * bu(-1074, -1021), sgn() * bu(-1074, -1021)) for _ in range(60_000)]
    over = []
    for _ in range(30_000):
        x = rng.uniform(0.5, 1.0) * fb(0x7FEFFFFFFFFFFFFF)
        over.append((x, x * rng.uniform(0.0, 1.0)))
    edge = [(1.0, ulps(2.0 ** -54, d)) for d in range(-300, 301)] + \
        [(bu(-500, 500), 0.0) for _ in range(1000)]
    return [
        ("special+hard", special),
        ("exact results and exact midpoints, scaled", exact),
        ("quadrants, binade-uniform", quad),
        ("exponent differences", diffs),
        ("|x|, |y| < 10", typ),
        ("first normal binade and below", low),
        ("overflow end", over),
        ("b/a at 2^-54, y = 0", edge),
    ]


def mids32(name):
    return [fb32(b) for b in MIDS.get(name, [])]


def args_expm1f(rng, lim):
    m1 = lim["EXPM1F_M1"]
    return [
        ("special+hard", list(SPECIALS32) + [lim["EXPF_OVF"], m1, ulps32(m1, 1), -88.0]),
        ("binade-uniform", binade_uniform32(rng, 90_000, -149, 6)),
        ("typical [-20, 89]", [f32(rng.uniform(-20.0, 89.0)) for _ in range(20_000)]),
        ("near 0", [f32(math.copysign(2.0 ** rng.uniform(-40, -6), rng.random() - 0.5)) for _ in range(20_000)]),
        ("the -1 end", around32(m1, 2000)),
    ]


def args_log1pf(rng, lim):
    return [
        ("special+hard", list(SPECIALS32) + [-1.0, ulps32(-1.0, 1), -0.5, -2.0, -INF]),
        ("binade-uniform x > 0", binade_uniform32(rng, 60_000, -149, 127, signs=(1,))),
        ("x in (-1, 0)", [-v for v in binade_uniform32(rng, 40_000, -149, -1, signs=(1,))]
         + [ulps32(-1.0, k) for k in range(1, 2001)]),
        ("near 0", [f32(math.copysign(2.0 ** rng.uniform(-60, -8), rng.random() - 0.5)) for _ in range(20_000)]),
    ]


def args_log2f(rng, lim, base=2.0):
    pw = [f32(base ** k) for k in range(-160, 160)]
    pw = [v for v in pw if 0.0 < v < INF and v == f32(v)]
    return [
        ("special+hard", list(SPECIALS32) + [-1.0, -INF, -2.5]),
        ("powers of the base, +-ulps", pw + [ulps32(v, d) for v in pw for d in (-2, -1, 1, 2)]),
        ("binade-uniform", binade_uniform32(rng, 80_000, -149, 127, signs=(1,))),
        ("near 1", [f32(rng.uniform(1 - 2.0 ** -6, 1 + 2.0 ** -6)) for _ in range(20_000)] + around32(1.0, 3000)),
        ("subnormal x", [fb32(rng.randrange(1, 1 << 23)) for _ in range(5_000)]),
    ]


def args_log10f(rng, lim):
    return args_log2f(rng, lim, 10.0)


def args_tanf(rng, lim):
    return [(t, sec + mids32("tan") if t == "special+hard" else sec) for t, sec in args_sc32(rng, lim)]


def args_tanhf(rng, lim):
    one = lim["TANHF_ONE"]
    return [
        ("special+hard", list(SPECIALS32) + [one, -one, ulps32(one, 1), -ulps32(one, 1), 9.0, 10.0]),
        ("binade-uniform |x| < 64", binade_uniform32(rng, 90_000, -149, 5)),
        ("typical [-10, 10]", [f32(rng.uniform(-10.0, 10.0)) for _ in range(20_000)]),
        ("tiny |x|", [f32(math.copysign(2.0 ** rng.uniform(-40, -10), rng.random() - 0.5)) for _ in range(10_000)]),
        ("the 1 end", around32(one, 3000) + around32(-one, 3000)),
    ]


def args_hypotf(rng, lim):
    """binary32 hypot: the specials; exact binary32 results and exact binary32 midpoints (triples with a 25-bit odd
    hypotenuse and 24-bit legs: the ties the exact tie-break rounds to even), scaled, subnormal included; every
    exponent difference; subnormal results; the overflow end."""
    vals = [0.0, -0.0, F32_SUB, -F32_SUB, 1.0, -1.0, 3.0, 4.0, F32_MAX, -F32_MAX, INF, -INF, NAN, F32_MIN, f32(1e30)]
    spec = [(x, y) for x in vals for y in vals] + [(388131.0, 16777180.0), (3 * F32_SUB, 4 * F32_SUB)]
    exact = []
    for a, b, c in pyth_triples(rng, 2_000, 4, 24, 24) + pyth_triples(rng, 2_000, 24, 25, 24):
        for e in (0, rng.randint(-149, 100), rng.randint(-160, -126), rng.randint(90, 104)):
            x, y = f32(math.ldexp(float(a), e)), f32(math.ldexp(float(b), e))
            if x != 0.0 and y != 0.0 and math.isfinite(x) and math.isfinite(y) and \
                    math.ldexp(x, -e) == a and math.ldexp(y, -e) == b:
                exact.append((rng.choice((1.0, -1.0)) * x, rng.choice((1.0, -1.0)) * y))
    sgn = lambda: rng.choice((1.0, -1.0))   # noqa: E731
    bu = lambda e0, e1: binade_uniform32(rng, 1, e0, e1, signs=(1,))[0]   # noqa: E731
    quad = [(sgn() * bu(-149, 127), sgn() * bu(-149, 127)) for _ in range(40_000)]
    diffs = []
    for _ in range(40_000):
        d = rng.choice([rng.randint(-30, 30), rng.randint(-276, 276)])
        e = rng.randint(max(-149, -149 - d), min(127, 127 - d))
        diffs.append((sgn() * bu(e + d, e + d), sgn() * bu(e, e)))
    low = [(sgn() * bu(-149, -120), sgn() * bu(-149, -120)) for _ in range(10_000)]
    over = [(f32(rng.uniform(0.5, 1.0) * F32_MAX), f32(rng.uniform(0.0, 1.0) * F32_MAX)) for _ in range(10_000)]
    return [
        ("special+hard", spec),
        ("exact results and exact midpoints, scaled", exact),
        ("quadrants, binade-uniform", quad),
        ("exponent differences", diffs),
        ("subnormal and first-binade results", low),
        ("overflow end", over),
    ]


def args_powf_g(rng, lim):
    """sharira's args_powf, with jantu's powf midpoint pairs (its scan of every positive base at its exponents)."""
    return args_powf(rng, lim) + [("binary32 midpoints (jantu's powf)",
                                   [(fb32(a), fb32(b)) for a, b in JANTU_POWF_MIDS])]


def args_atan2f_g(rng, lim):
    """sharira's args_atan2f, with the filing's tiny-quotient case first: atan2f(3·2^-149, 2) = 0x00000001."""
    secs = args_atan2f(rng, lim)
    tag, sp = secs[0]
    return [(tag, [(3 * F32_SUB, 2.0), (-3 * F32_SUB, 2.0), (5 * F32_SUB, 2.0), (3 * F32_SUB, 4.0)] + sp)] + secs[1:]


def near_mid_pairs(rng, fn, gen, quick):
    """Binary32 pairs from gen() whose host-libm binary64 fn result (within an ulp of the correctly rounded one) is a
    normal binary32 within MID_W binary64 ulps of a binary32 midpoint: the pairs most likely to need the tie-break."""
    n = POOL2 // QUICK_DIV if quick else POOL2
    out = []
    for _ in range(n):
        a = gen()
        try:
            v = fn(*a)
        except (ValueError, OverflowError):
            continue
        if not (2.0 ** -126 <= abs(v) < 2.0 ** 128):
            continue
        b = bits(v)
        if ((b - 0x10000000 + MID_W) & 0x1FFFFFFF) <= 2 * MID_W:
            out.append(a)
    return out


def _pos32(rng, e0, e1):
    return binade_uniform32(rng, 1, e0, e1, signs=(1,))[0]


PAIR_SCREEN = {
    "powf": (math.pow, lambda r: (_pos32(r, -30, 30), f32(r.uniform(-8.0, 8.0)))),
    "atan2f": (math.atan2, lambda r: (r.choice((1.0, -1.0)) * _pos32(r, -40, 40),
                                      r.choice((1.0, -1.0)) * _pos32(r, -40, 40))),
    "hypotf": (math.hypot, lambda r: (_pos32(r, -60, 60), _pos32(r, -60, 60))),
}
# The one-argument screens: the host libm functions, the binades of |x|, signed or not.
SCREEN32 = {
    "expf": ((math.exp,), -24, 6, True),
    "expm1f": ((math.expm1,), -24, 6, True),
    "logf": ((math.log,), -126, 127, False),
    "log1pf": ((math.log1p,), -24, 127, False),
    "log2f": ((math.log2,), -126, 127, False),
    "log10f": ((math.log10,), -126, 127, False),
    "sinf": ((math.sin,), -12, 6, True),
    "cosf": ((math.cos,), -12, 6, True),
    "sincosf": ((math.sin, math.cos), -12, 6, True),
    "tanf": ((math.tan,), -12, 6, True),
    "acosf": ((math.acos,), -30, -1, True),
    "asinf": ((math.asin,), -30, -1, True),
    "atanf": ((math.atan,), -30, 30, True),
    "tanhf": ((math.tanh,), -12, 4, True),
}
SEEDS = {"exp": 1001, "expm1": 1002, "ln": 1004, "log10": 1005, "pow": 1006, "sin": 1007, "cos": 1008,
         "sincos": 1007, "atan2": 1009, "acos": 1010, "asin": 1013, "atan": 1014, "tan": 1011, "hypot": 1012,
         "tanh": 1040,
         "log1p": 1041,
         "log2": 1042}       # kimiya's, bodh's and ganita's; sincos on sin's arguments; binary32: + 6100
ARGS64 = {"exp": args_exp, "expm1": args_expm1, "ln": args_log, "log10": args_log, "pow": args_pow,
          "sin": args_sc, "cos": args_sc, "sincos": args_sc, "tan": args_sc, "atan2": args_atan2, "acos": args_acos,
          "asin": args_asin, "atan": args_atan,
          "hypot": args_hypot, "tanh": args_tanh, "log1p": args_log1p, "log2": args_log2}
ARGS32 = {"expf": args_expf, "expm1f": args_expm1f, "logf": args_logf, "log1pf": args_log1pf, "log2f": args_log2f,
          "log10f": args_log10f, "sinf": args_sc32, "cosf": args_sc32, "sincosf": args_sc32, "tanf": args_tanf,
          "acosf": args_acosf, "asinf": args_asinf, "atanf": args_atanf, "atan2f": args_atan2f_g, "hypotf": args_hypotf,
          "powf": args_powf_g, "tanhf": args_tanhf}


def cut(rng, sections, target):
    """The sections with every forced one whole and the rest sampled, in order, to about target arguments."""
    whole = sum(len(s) for t, s in sections if t in FORCED)
    rest = sum(len(s) for t, s in sections if t not in FORCED)
    keep = min(1.0, max(0, target - whole) / rest) if rest else 1.0
    out = []
    for t, s in sections:
        if t in FORCED or keep >= 1.0:
            out.append((t, s))
        else:
            k = max(1, int(len(s) * keep))
            out.append((t, [s[i] for i in sorted(rng.sample(range(len(s)), k))]))
    return out


def gen_args(f, lim, quick):
    """(arguments, accurate-forced arguments, [(section, start, end)]) for one function."""
    fid, name = f[0], f[1]
    if fid < 100:
        sections = ARGS64[name](random.Random(SEEDS[name]), lim)
        disp = [tuple(fb(w) for w in a) if isinstance(a, tuple) else fb(a) for a in GEN.DISPATCH[name]]
        sections[0] = (sections[0][0], sections[0][1] + disp)
        sections = cut(random.Random(SEEDS[name] + 1), sections, TARGET64 // (QUICK_DIV if quick else 1))
    else:
        base = NAME64[fid]
        rng = random.Random(SEEDS[base] + 6100)
        sections = ARGS32[name](rng, lim)
        sections = cut(random.Random(SEEDS[base] + 6101), sections, TARGET32 // (QUICK_DIV if quick else 1))
        mids = [fb32(b) for nm in (("sin", "cos") if base == "sincos" else (base,)) for b in MIDS.get(nm, [])]
        if mids:
            sections.append(("binary32 midpoints (all 2^32 inputs)", mids))
        if name in SCREEN32:
            fns, e0, e1, signed = SCREEN32[name]
            sections.append(("near binary32 midpoints (screened)",
                             near_mid32(random.Random(SEEDS[base] + 6200), fns, e0, e1, signed, quick)))
        if name in PAIR_SCREEN:
            fn, gen = PAIR_SCREEN[name]
            r2 = random.Random(SEEDS[base] + 6200)
            sections.append(("near binary32 midpoints (screened pairs)",
                             near_mid_pairs(r2, fn, lambda: gen(r2), quick)))
    xs = []
    spans = []
    for tag, sec in sections:
        spans.append((tag, len(xs), len(xs) + len(sec)))
        xs += sec
    if fid >= 100:
        return xs, [], spans
    head = [a for tag, sec in sections if tag in FORCED for a in sec]
    k = N_ACC // (QUICK_DIV if quick else 1)
    acc = head + [xs[i] for i in random.Random(77).sample(range(len(xs)), min(k, len(xs)))]
    return xs, acc, spans


# ════ the driver ════

# Its own names carry `crv_`: the stdlib leaves share one namespace with it.
PROBE = r'''# GENERATED by scripts/oracle/cr_verify.py; do not edit (the script rewrites it on every run).
#
# Reads job.bin (u64 words: function id, mode, n, then n arguments, two words each for pow, atan2, hypot and their
# binary32 forms; a binary32 argument is its bits) and writes res.bin: k·n result words, k·n second words, then n
# flag bytes, with k = 2 for sincos (sin, cos) and 1 elsewhere. binary64, mode 0: the public function's result, the
# fast path's result, and 1 if the fast path's rounding test passed (hypot: if phase 1 decided). Mode 1: the
# accurate path's result (twice) and 0. binary32 (ids 100 and up, mode 0 only): the result's bits, the binary64
# result it narrows, and 1 if that is a binary32 midpoint (sincos: 1 for sin, 2 for cos). Exit status 0, or 2 to 5
# on a bad job, a failed allocation or a failed write.
include "lib/syscalls.cyr"
include "lib/string.cyr"
include "lib/alloc.cyr"
include "lib/fmt.cyr"
include "lib/io.cyr"
include "src/crmath_data.cyr"
include "src/crmath.cyr"
include "src/crmath_api.cyr"

# --tamper's self-test: the id of a function whose result the driver corrupts at one argument, or -1.
var CRV_TAMPER = TAMPER_FID;

# The arity of function id fid, in argument words; 0 for an unknown id.
#must_use
fn crv_arity(fid): i64 {
    var b = fid % 100;
    if (b == 5 || b == 8 || b == 12) { return 2; }
    if (b == 0 || b == 2 || b == 3 || b == 4 || b == 6 || b == 7 || b == 9 || b == 10 || b == 11) { return 1; }
    if (b == 13 || b == 14) { return 1; }
    if (b == 40 || b == 41 || b == 42) { return 1; }
    return 0;
}

# The number of results of function id fid.
#must_use
fn crv_nout(fid): i64 {
    if (fid % 100 == 10) { return 2; }
    return 1;
}

# hypot by impetus's slow path alone: _gcr_im_hypot's specials, ordering and exact scaling, then its fixed-point
# decision from a candidate within an ulp (`_gcr_im_hypot_slow`), as it would run when phase 1 cannot decide.
#must_use
fn crv_hypot_slow(x: f64, y: f64): f64 {
    var ax: f64 = f64_abs(x);
    var ay: f64 = f64_abs(y);
    var a: f64 = ax;
    var b: f64 = ay;
    if (b > a) {
        a = ay;
        b = ax;
    }
    var big: f64 = 0x7FF0000000000000;
    if (ax != ax || ay != ay || a == big || b == 0.0) {
        var sp: f64 = ganita_f64_hypot_cr(x, y);
        return sp;
    }
    var top: f64 = a;
    var k = 0;
    var ef = load64(&a) >> 52;
    if (ef == 0) {
        var up: f64 = _gcr_im_pow2(64);
        a = a * up;
        b = b * up;
        k = 0 - 64;
        ef = load64(&a) >> 52;
    }
    var e = ef - 1023;
    var sa: f64 = _gcr_im_ldexp(a, 0 - e);
    var sb: f64 = _gcr_im_ldexp(b, 0 - e);
    k = k + e;
    var tiny: f64 = _gcr_im_pow2(0 - 54);
    if (sb < tiny) { return top; }
    var s2: f64 = (sa * sa) + (sb * sb);
    var c0: f64 = f64_sqrt(s2);
    var r: f64 = _gcr_im_hypot_slow(sa, sb, k, c0);
    return r;
}

# A one-result binary64 function at (a, b) (pow's (x, y), atan2's (y, x), hypot's (x, y)): (full result, fast
# result, fast flag) in mode 0, (accurate result, accurate result, 0) in mode 1.
#must_use
fn crv_run(fid, mode, a: f64, b: f64): (f64, f64, i64) {
    if (mode == 1) {
        var z: f64 = 0.0;
        if (fid == 0) { z = _gcr_cr_exp_acc(a); }
        if (fid == 2) { z = _gcr_cr_expm1_acc(a); }
        if (fid == 3) { z = _gcr_cr_ln_acc(a); }
        if (fid == 4) { z = _gcr_cr_log10_acc(a); }
        if (fid == 5) { z = _gcr_cr_pow_acc(a, b); }
        if (fid == 6) { z = _gcr_cr_sin_acc(a); }
        if (fid == 7) { z = _gcr_cr_cos_acc(a); }
        if (fid == 8) { z = _gcr_cr_atan2_acc(a, b); }
        if (fid == 9) { z = _gcr_cr_acos_acc(a); }
        if (fid == 13) { z = _gcr_cr_asin_acc(a); }
        if (fid == 14) {
            var one: f64 = 1.0;
            z = _gcr_cr_atan2_acc(a, one);
        }
        if (fid == 11) { z = _gcr_cr_tan_acc(a); }
        if (fid == 12) { z = crv_hypot_slow(a, b); }
        if (fid == 40) { z = _gcr_cr_tanh_acc(a); }
        if (fid == 41) { z = _gcr_cr_log1p_acc(a); }
        if (fid == 42) { z = _gcr_cr_log2_acc(a); }
        return (z, z, 0);
    }
    var r: f64 = 0.0;
    var rf: f64 = 0.0;
    var ok = 0;
    if (fid == 0) {
        r = ganita_f64_exp_cr(a);
        var f1, o1 = _gcr_cr_exp_fast(a);
        rf = f1;
        ok = o1;
    }
    if (fid == 2) {
        r = ganita_f64_expm1_cr(a);
        var f2, o2 = _gcr_cr_expm1_fast(a);
        rf = f2;
        ok = o2;
    }
    if (fid == 3) {
        r = ganita_f64_ln_cr(a);
        var f3, o3 = _gcr_cr_ln_fast(a);
        rf = f3;
        ok = o3;
    }
    if (fid == 4) {
        r = ganita_f64_log10_cr(a);
        var f4, o4 = _gcr_cr_log10_fast(a);
        rf = f4;
        ok = o4;
    }
    if (fid == 5) {
        r = ganita_f64_pow_cr(a, b);
        var f5, o5 = _gcr_cr_pow_fast(a, b);
        rf = f5;
        ok = o5;
    }
    if (fid == 6) {
        r = ganita_f64_sin_cr(a);
        var f6, o6 = _gcr_cr_sin_fast(a);
        rf = f6;
        ok = o6;
    }
    if (fid == 7) {
        r = ganita_f64_cos_cr(a);
        var f7, o7 = _gcr_cr_cos_fast(a);
        rf = f7;
        ok = o7;
    }
    if (fid == 8) {
        r = ganita_f64_atan2_cr(a, b);
        var f8, o8 = _gcr_cr_atan2_fast(a, b);
        rf = f8;
        ok = o8;
    }
    if (fid == 9) {
        r = ganita_f64_acos_cr(a);
        var f9, o9 = _gcr_cr_acos_fast(a);
        rf = f9;
        ok = o9;
    }
    if (fid == 13) {
        r = ganita_f64_asin_cr(a);
        var f14, o14 = _gcr_cr_asin_fast(a);
        rf = f14;
        ok = o14;
    }
    if (fid == 14) {
        r = ganita_f64_atan_cr(a);
        var one14: f64 = 1.0;
        var f15, o15 = _gcr_cr_atan2_fast(a, one14);
        rf = f15;
        ok = o15;
    }
    if (fid == 11) {
        r = ganita_f64_tan_cr(a);
        var f10, o10 = _gcr_cr_tan_fast(a);
        rf = f10;
        ok = o10;
    }
    if (fid == 12) {
        var before = _gcr_im_hypot_slow_calls;
        r = ganita_f64_hypot_cr(a, b);
        if (_gcr_im_hypot_slow_calls == before) {
            rf = r;
            ok = 1;
        }
    }
    if (fid == 40) {
        r = ganita_f64_tanh_cr(a);
        var f11, o11 = _gcr_cr_tanh_fast(a);
        rf = f11;
        ok = o11;
    }
    if (fid == 41) {
        r = ganita_f64_log1p_cr(a);
        var f12, o12 = _gcr_cr_log1p_fast(a);
        rf = f12;
        ok = o12;
    }
    if (fid == 42) {
        r = ganita_f64_log2_cr(a);
        var f13, o13 = _gcr_cr_log2_fast(a);
        rf = f13;
        ok = o13;
    }
    return (r, rf, ok);
}

# sincos at a: stores (sin, cos) at r and the fast pair (mode 0) or the accurate pair again (mode 1) at w; returns
# the fast flag (0 in mode 1).
#must_use
fn crv_sincos(mode, a: f64, r, w): i64 {
    if (mode == 1) {
        var sa, ca = _gcr_cr_sincos_acc(a);
        store64(r, sa);
        store64(r + 8, ca);
        store64(w, sa);
        store64(w + 8, ca);
        return 0;
    }
    var s, c = ganita_f64_sincos_cr(a);
    var fs, fc, fo = _gcr_cr_sincos_fast(a);
    store64(r, s);
    store64(r + 8, c);
    store64(w, fs);
    store64(w + 8, fc);
    return fo;
}

# A binary32 function at the bits a (and b, the second argument): stores the result's bits at r (sin's, then cos's
# for sincos) and the binary64 result it narrows at w; returns the midpoint flag.
#must_use
fn crv_f32(fid, a, b, r, w): i64 {
    var xf: f32 = a;
    var yf: f32 = b;
    var xd: f64 = f32_to(a);
    var yd: f64 = f32_to(b);
    if (fid == 110) {
        var bs, bc = ganita_f32_sincos_cr(xf);
        var ys, yc = ganita_f64_sincos_cr(xd);
        store64(r, bs);
        store64(r + 8, bc);
        store64(w, ys);
        store64(w + 8, yc);
        var ms = _gcr_f32_is_mid(ys);
        var mc = _gcr_f32_is_mid(yc);
        return ms + 2 * mc;
    }
    var rb = 0;
    var y: f64 = 0.0;
    if (fid == 100) {
        rb = ganita_f32_exp_cr(xf);
        y = ganita_f64_exp_cr(xd);
    }
    if (fid == 102) {
        rb = ganita_f32_expm1_cr(xf);
        y = ganita_f64_expm1_cr(xd);
    }
    if (fid == 103) {
        rb = ganita_f32_ln_cr(xf);
        y = ganita_f64_ln_cr(xd);
    }
    if (fid == 104) {
        rb = ganita_f32_log10_cr(xf);
        y = ganita_f64_log10_cr(xd);
    }
    if (fid == 105) {
        rb = ganita_f32_pow_cr(xf, yf);
        y = ganita_f64_pow_cr(xd, yd);
    }
    if (fid == 106) {
        rb = ganita_f32_sin_cr(xf);
        y = ganita_f64_sin_cr(xd);
    }
    if (fid == 107) {
        rb = ganita_f32_cos_cr(xf);
        y = ganita_f64_cos_cr(xd);
    }
    if (fid == 108) {
        rb = ganita_f32_atan2_cr(xf, yf);
        y = ganita_f64_atan2_cr(xd, yd);
    }
    if (fid == 109) {
        rb = ganita_f32_acos_cr(xf);
        y = ganita_f64_acos_cr(xd);
    }
    if (fid == 113) {
        rb = ganita_f32_asin_cr(xf);
        y = ganita_f64_asin_cr(xd);
    }
    if (fid == 114) {
        rb = ganita_f32_atan_cr(xf);
        y = ganita_f64_atan_cr(xd);
    }
    if (fid == 111) {
        rb = ganita_f32_tan_cr(xf);
        y = ganita_f64_tan_cr(xd);
    }
    if (fid == 112) {
        rb = ganita_f32_hypot_cr(xf, yf);
        y = ganita_f64_hypot_cr(xd, yd);
    }
    if (fid == 140) {
        rb = ganita_f32_tanh_cr(xf);
        y = ganita_f64_tanh_cr(xd);
    }
    if (fid == 141) {
        rb = ganita_f32_log1p_cr(xf);
        y = ganita_f64_log1p_cr(xd);
    }
    if (fid == 142) {
        rb = ganita_f32_log2_cr(xf);
        y = ganita_f64_log2_cr(xd);
    }
    store64(r, rb);
    store64(w, y);
    var m = _gcr_f32_is_mid(y);
    return m;
}

# Reads the job (its header first, for the size), runs every argument, writes the results.
fn main(): i64 {
    alloc_init();
    var hdr = alloc(24);
    if (file_read_all("job.bin", hdr, 24) != 24) { return 2; }
    var fid = load64(hdr);
    var mode = load64(hdr + 8);
    var n = load64(hdr + 16);
    var ar = crv_arity(fid);
    var k = crv_nout(fid);
    if (ar == 0 || mode < 0 || mode > 1 || (fid >= 100 && mode != 0) || n <= 0 || n > 50000000) { return 2; }
    var size = 8 * (3 + ar * n);
    var rsize = 16 * k * n + n;
    var buf = alloc(size + 8);
    var out = alloc(rsize + 8);
    if (buf == 0 || out == 0) { return 3; }
    if (file_read_all("job.bin", buf, size + 8) != size) { return 4; }
    var sec = out + 8 * k * n;
    var flg = out + 16 * k * n;
    var i = 0;
    while (i < n) {
        var at = buf + 24 + 8 * ar * i;
        var r = out + 8 * k * i;
        var w = sec + 8 * k * i;
        var ok = 0;
        if (fid >= 100) {
            ok = crv_f32(fid, load64(at), load64(at + 8 * (ar - 1)), r, w);
        } elif (fid == 10) {
            var xs: f64 = load64(at);
            ok = crv_sincos(mode, xs, r, w);
        } else {
            var x: f64 = load64(at);
            var y: f64 = 0.0;
            if (ar == 2) { y = load64(at + 8); }
            var v, vf, vo = crv_run(fid, mode, x, y);
            store64(r, v);
            store64(w, vf);
            ok = vo;
        }
        store8(flg + i, ok);
        if (fid == CRV_TAMPER && i == n / 2) { store64(r, load64(r) ^ 1); }
        i = i + 1;
    }
    if (file_write_all("res.bin", out, rsize) != rsize) { return 5; }
    return 0;
}

var crv_status = main();
sys_exit_group(crv_status);
'''

TARGETS = {   # flags, binary, runner
    "elf": ([], "probe", []),
    "aarch64": (["--aarch64"], "probe-aarch64", ["qemu-aarch64"]),
}


def build(root, work, targets, tamper_fid):
    src = work / "probe.cyr"
    src.write_text(PROBE.replace("TAMPER_FID", str(tamper_fid)))
    for t in targets:
        flags, out, _ = TARGETS[t]
        r = subprocess.run(["cyrius", "build", *flags, str(src), str(work / out)], cwd=root,
                           capture_output=True, text=True)
        log = r.stdout + r.stderr
        bad = [ln for ln in log.splitlines() if any(w in ln.lower() for w in ("warn", "error", "refus"))]
        if r.returncode != 0 or bad or not (work / out).exists():
            print(log)
            print(f"cr_verify: driver build failed for {t} (exit {r.returncode})")
            sys.exit(2)


def run_probe(work, target, fid, mode, args):
    """(results, second words, flags) for the arguments (floats, or pairs): k words per argument in each of the first
    two (k outputs), one flag byte per argument."""
    _, out, runner = TARGETS[target]
    n = len(args)
    k = NOUT.get(fid, 1)
    enc = f32_bits if fid >= 100 else bits
    job = array.array("Q", (fid, mode, n))
    if isinstance(args[0], tuple):
        job.extend(enc(v) for a in args for v in a)
    else:
        job.extend(enc(a) for a in args)
    (work / "job.bin").write_bytes(job.tobytes())
    del job
    res = work / "res.bin"
    want = 16 * k * n + n
    log = work / "run.log"
    rc = None
    for attempt in range(2):   # an emulator under load has been seen to exit 0 without its output, once
        if res.exists():
            res.unlink()
        with open(log, "wb") as h:
            try:
                rc = subprocess.run([*runner, str(work / out)], cwd=work, stdout=h, stderr=subprocess.STDOUT,
                                    timeout=RUN_TIMEOUT).returncode
            except subprocess.TimeoutExpired:
                rc = f"timed out after {RUN_TIMEOUT} s"
        if rc == 0 and res.exists() and res.stat().st_size == want:
            break
        if attempt == 0:
            size = res.stat().st_size if res.exists() else None
            print(f"  (retrying on {target}: exit {rc}, res.bin {size} bytes, want {want})")
    if rc != 0 or not res.exists() or res.stat().st_size != want:
        print(log.read_bytes().decode(errors="replace")[-4000:])
        size = res.stat().st_size if res.exists() else None
        print(f"cr_verify: driver failed on {target} (exit {rc}, res.bin {size} bytes, want {want})")
        sys.exit(2)
    log.unlink()
    data = res.read_bytes()
    res.unlink()
    (work / "job.bin").unlink()
    words = array.array("Q")
    words.frombytes(data[:16 * k * n])
    return words[:k * n], words[k * n:], data[16 * k * n:]


def _last_true(pred, lo, hi):
    """The last bit pattern in [lo, hi] (pred true at lo, false at hi) where pred holds: a binary search."""
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if pred(mid):
            lo = mid
        else:
            hi = mid
    return lo


def limits(root):
    """The thresholds, from MPFR by bisection (bit patterns increase with |x| on either side): exp's overflow end (the
    largest x with a finite result) and underflow end (the most negative x with a nonzero result), expm1's −1 end
    (the most negative x with expm1(x) > −1) and tanh's 1 end (the largest x with tanh x < 1), in both formats, and
    binary32's normal-result end of exp. The binary64 ones the vendored code reads are checked against
    src/crmath_data.cyr."""
    got = {
        "EXP_OVF": _last_true(lambda w: M.exp(fb(w)) < INF, bits(700.0), bits(720.0)),
        "EXP_UNF": _last_true(lambda w: M.exp(fb(w)) > 0.0, bits(-740.0), bits(-750.0)),
        "EXPM1_OVF": _last_true(lambda w: M.expm1(fb(w)) < INF, bits(700.0), bits(720.0)),
        "EXPM1_M1": _last_true(lambda w: M.expm1(fb(w)) > -1.0, bits(-30.0), bits(-40.0)),
        "TANH_ONE": _last_true(lambda w: M.tanh(fb(w)) < 1.0, bits(18.0), bits(20.0)),
    }
    data = (root / "src" / "crmath_data.cyr").read_text(encoding="utf-8")
    for name, w in got.items():
        line = next(ln for ln in data.split("\n") if ln.startswith(f"const _GCR_CR_{name} = "))
        vendored = int(line.split("=")[1].split(";")[0].strip(), 16)
        if vendored != w:
            raise SystemExit(f"cr_verify: _GCR_CR_{name} is {vendored:016x} in src/crmath_data.cyr, "
                             f"MPFR gives {w:016x}")
    print("thresholds: EXP_OVF, EXP_UNF, EXPM1_OVF, EXPM1_M1, TANH_ONE recomputed on MPFR, equal to "
          "src/crmath_data.cyr's")
    lim = {k: fb(v) for k, v in got.items()}
    lim["EXPF_OVF"] = fb32(_last_true(lambda b: M.expf(fb32(b)) < INF, f32_bits(80.0), f32_bits(100.0)))
    lim["EXPF_UNF"] = fb32(_last_true(lambda b: M.expf(fb32(b)) > 0.0, f32_bits(-100.0), f32_bits(-110.0)))
    lim["EXPF_SUB"] = fb32(_last_true(lambda b: M.expf(fb32(b)) >= F32_MIN, f32_bits(-80.0), f32_bits(-90.0)))
    lim["EXPM1F_M1"] = fb32(_last_true(lambda b: M.expm1f(fb32(b)) > -1.0, f32_bits(-10.0), f32_bits(-30.0)))
    lim["TANHF_ONE"] = fb32(_last_true(lambda b: M.tanhf(fb32(b)) < 1.0, f32_bits(5.0), f32_bits(20.0)))
    return lim


def same(a, b):
    """Bit-identical, or both NaN (the results compared against MPFR, whose NaN has no sign)."""
    if a == b:
        return True
    return math.isnan(fb(a)) and math.isnan(fb(b))


def same32(a, b):
    """The binary32 result word a (its high half must be 0) is b, or both are NaN."""
    if a == b:
        return True
    return a >> 32 == 0 and (a & 0x7FFFFFFF) > 0x7F800000 and (b & 0x7FFFFFFF) > 0x7F800000


def signalling(a):
    """An operand of a (an argument, or a pair) is a signalling NaN."""
    return any(mpfr_ref.is_snan(v) for v in (a if isinstance(a, tuple) else (a,)))


def ref_of(ref, a):
    return ref(*a) if isinstance(a, tuple) else ref(a)


def wants(refs, args, w32):
    """The reference bits, k words per argument in output order."""
    enc = f32_bits if w32 else bits
    return array.array("Q", (enc(ref_of(r, a)) for a in args for r in refs))


def call(name, a, w32=False):
    """`name(x)` or `name(x, y)`, the arguments as Python reads them back (and their binary32 bits)."""
    show = (lambda v: f"{v!r} [{f32_bits(v):08x}]") if w32 else repr
    return f"{name}({', '.join(show(v) for v in a)})" if isinstance(a, tuple) else f"{name}({show(a)})"


def _libm(name, arity, w32):
    import ctypes
    f = getattr(ctypes.CDLL("libm.so.6"), name)
    t = ctypes.c_float if w32 else ctypes.c_double
    f.argtypes = [t] * arity
    f.restype = t
    return f


def special_checks(work, target, funcs, spec):
    """Each function's special values and hard cases (its first section): ours, MPFR and glibc. True if ours differs
    from MPFR anywhere (glibc is reported, not gated)."""
    failed = False
    for fid, name, _, _, refs, gnames in funcs:
        sp = spec[name]
        w32 = fid >= 100
        k = len(refs)
        enc, eq = (f32_bits, same32) if w32 else (bits, same)
        gl = [_libm(g, ARITY.get(fid, 1), w32) for g in gnames]
        got, _, _ = run_probe(work, target, fid, 0, sp)
        n_om = n_og = n_mg = 0
        for i, a in enumerate(sp):
            for o in range(k):
                m = enc(ref_of(refs[o], a))
                g = enc(ref_of(gl[o], a))
                ours = got[i * k + o]
                if not eq(m, g):
                    n_mg += 1
                    if n_mg <= 3:
                        w = 8 if w32 else 16
                        print(f"  special: MPFR and glibc differ at {call(gnames[o], a, w32)}: MPFR {m:0{w}x}, "
                              f"glibc {g:0{w}x}, ours {ours:0{w}x}")
                n_om += not eq(ours, m)
                n_og += not eq(ours, g)
        print(f"{name} special values and hard cases: {len(sp)}; ours vs MPFR {n_om} differ, ours vs glibc {n_og}, "
              f"MPFR vs glibc {n_mg}")
        failed |= bool(n_om)
    return failed


def check64(work, targets, f, xs, acc, spans, t0, tally):
    """One binary64 function on every target. True if anything failed."""
    fid, name, full, accname, refs, _ = f
    k = len(refs)
    out = ("", "") if k == 1 else (" (sin)", " (cos)")
    want = wants(refs, xs, False)
    want_acc = wants(refs, acc, False)
    t_ref = time.time() - t0
    failed = False
    first = None
    for t in targets:
        t1 = time.time()
        got, gotf, flags = run_probe(work, t, fid, 0, xs)
        got_acc, _, _ = run_probe(work, t, fid, 1, acc)
        t_run = time.time() - t1
        bad = [j for j in range(len(want)) if got[j] != want[j] and not same(got[j], want[j])]
        bad_acc = [j for j in range(len(want_acc)) if got_acc[j] != want_acc[j] and not same(got_acc[j], want_acc[j])
                   and not signalling(acc[j // k])]
        bad_fast = [j for j in range(len(want)) if flags[j // k] == 1 and gotf[j] != got[j]
                    and not signalling(xs[j // k])]
        for j in bad[:5]:
            print(f"  MISMATCH {call(full, xs[j // k])}{out[j % k]} on {t}: got {got[j]:016x}, want {want[j]:016x}")
        for j in bad_acc[:5]:
            print(f"  MISMATCH {call(accname, acc[j // k])}{out[j % k]} on {t}: got {got_acc[j]:016x}, "
                  f"want {want_acc[j]:016x}")
        for j in bad_fast[:5]:
            print(f"  FAST/FULL DIFFER {call(name + ' fast', xs[j // k])}{out[j % k]} on {t}: {gotf[j]:016x} vs "
                  f"{got[j]:016x}")
        slow = len(xs) - sum(flags)
        if first is None:
            first = (got, got_acc, flags)
            xdiff = 0
        else:
            xdiff = sum(1 for a, b in zip(got, first[0]) if a != b) + \
                sum(1 for a, b in zip(got_acc, first[1]) if a != b) + \
                sum(1 for a, b in zip(flags, first[2]) if a != b)
        print(f"{name:8} {t:8} {len(xs):9,} args: {len(bad)} mismatches; accurate path forced on "
              f"{len(acc):,}: {len(bad_acc)} mismatches; fast path: {len(bad_fast)} differ, fell back "
              f"{slow:,} ({slow / len(xs):.2e}); bits or flags differing from {targets[0]}: {xdiff} "
              f"[{t_run:.0f} s]")
        tally.append((name, t, len(xs), len(bad), len(acc), len(bad_acc), xdiff))
        failed |= bool(bad or bad_acc or bad_fast or xdiff)
        if slow == 0:
            print(f"  NEVER FELL BACK: {full} took its fast path at every argument on {t}, so its accurate path was "
                  "not tested through the public name (gen_crmath_tests.py's DISPATCH should prevent this)")
            failed = True
        if t == targets[0]:
            rates = [f"{tag} {(b - a) - sum(flags[a:b])}/{b - a}" for tag, a, b in spans]
            print("         fallbacks by section: " + "; ".join(rates))
    print(f"       [{name}: {time.time() - t0:.0f} s, of which arguments and MPFR {t_ref:.0f} s]")
    return failed


def check32(work, targets, f, xs, spans, t0, tally):
    """One binary32 function on every target: its bits against MPFR at 24 bits, the binary64 result it narrows
    against MPFR at 53, the driver's midpoint flags against f32_mid's. True if anything failed."""
    fid, name, full, _, refs, _ = f
    k = len(refs)
    out = ("", "") if k == 1 else (" (sin)", " (cos)")
    want = wants(refs, xs, True)
    want64 = wants(REF64[fid], xs, False)
    pm = bytes(sum(f32_mid(want64[i * k + o]) << o for o in range(k)) for i in range(len(xs)))
    t_ref = time.time() - t0
    failed = False
    first = None
    for t in targets:
        t1 = time.time()
        got, got64, flags = run_probe(work, t, fid, 0, xs)
        t_run = time.time() - t1
        bad = [j for j in range(len(want)) if got[j] != want[j] and not same32(got[j], want[j])]
        bad64 = [j for j in range(len(want64)) if got64[j] != want64[j] and not same(got64[j], want64[j])]
        bad_mid = [i for i in range(len(xs)) if flags[i] != pm[i]]
        for j in bad[:5]:
            print(f"  MISMATCH {call(full, xs[j // k], True)}{out[j % k]} on {t}: got {got[j]:08x}, "
                  f"want {want[j]:08x} (binary64 {got64[j]:016x})")
        for j in bad64[:5]:
            print(f"  MISMATCH (binary64 under {full}) at {call(full, xs[j // k], True)}{out[j % k]} on {t}: "
                  f"got {got64[j]:016x}, want {want64[j]:016x}")
        for i in bad_mid[:5]:
            print(f"  MIDPOINT TEST DIFFERS {call(full, xs[i], True)} on {t}: driver {flags[i]}, script {pm[i]}")
        nmid = sum(bin(v).count("1") for v in flags)
        if first is None:
            first = (got, got64, flags)
            xdiff = 0
        else:
            xdiff = sum(1 for a, b in zip(got, first[0]) if a != b) + \
                sum(1 for a, b in zip(got64, first[1]) if a != b) + \
                sum(1 for a, b in zip(flags, first[2]) if a != b)
        print(f"{name:8} {t:8} {len(xs):9,} args: {len(bad)} mismatches; binary64 results narrowed: {len(bad64)} "
              f"mismatches; binary32 midpoints (tie-break) {nmid}, midpoint-test disagreements {len(bad_mid)}; "
              f"bits or flags differing from {targets[0]}: {xdiff} [{t_run:.0f} s]")
        tally.append((name, t, len(xs), len(bad), nmid, len(bad_mid), xdiff))
        failed |= bool(bad or bad64 or bad_mid or xdiff)
        if t == targets[0]:
            hits = [f"{tag} {sum(bin(v).count('1') for v in flags[a:b])}" for tag, a, b in spans if any(flags[a:b])]
            near = [b - a for tag, a, b in spans if tag.startswith("near binary32")]
            print("         " + (f"screened near-midpoint arguments: {near[0]:,}; " if near else "")
                  + "midpoints by section: " + ("; ".join(hits) if hits else "none"))
    print(f"       [{name}: {time.time() - t0:.0f} s, of which arguments and MPFR {t_ref:.0f} s]")
    return failed


def main():
    argv = sys.argv[1:]
    known = {"--quick", "--only", "--targets", "--work", "--tamper"}
    flags = [a for a in argv if a.startswith("--")]
    if any(a not in known for a in flags) or "-h" in argv:
        print(__doc__.split("\n\n")[1])
        sys.exit(2)
    root = _here.parents[1]
    work = root / "build/cr-verify"
    quick = "--quick" in argv
    targets = ["elf", "aarch64"]
    if "--work" in argv:
        work = Path(argv[argv.index("--work") + 1]).resolve()
    if "--targets" in argv:
        targets = argv[argv.index("--targets") + 1].split(",")
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    tamper = argv[argv.index("--tamper") + 1] if "--tamper" in argv else None
    names = [f[1] for f in FUNCS]
    if any(t not in TARGETS for t in targets) or (only and any(o not in names for o in only)) or \
            (tamper is not None and tamper not in names):
        print(f"cr_verify: targets are {', '.join(TARGETS)}; functions are {', '.join(names)}")
        sys.exit(2)
    if sys.byteorder != "little":
        print("cr_verify: the job and result files are read as little-endian words")
        sys.exit(2)
    t_start = time.time()
    work.mkdir(parents=True, exist_ok=True)
    lim = limits(root)
    tamper_fid = next((f[0] for f in FUNCS if f[1] == tamper), -1)
    build(root, work, targets, tamper_fid)
    funcs = [f for f in FUNCS if only is None or f[1] in only]
    print(f"cr_verify: {'quick' if quick else 'full'}; MPFR {mpfr_ref.VERSION}; targets {', '.join(targets)}; "
          f"driver in {work}" + (f"; TAMPERED: {tamper}'s result has a bit flipped once a run" if tamper else ""))
    failed = False
    spec = {}
    tally = []
    for f in funcs:
        t0 = time.time()
        xs, acc, spans = gen_args(f, lim, quick)
        spec[f[1]] = xs[spans[0][1]:spans[0][2]]
        if f[0] >= 100:
            failed |= check32(work, targets, f, xs, spans, t0, tally)
        else:
            failed |= check64(work, targets, f, xs, acc, spans, t0, tally)
        del xs, acc
    failed |= special_checks(work, targets[0], funcs, spec)
    print(f"cr_verify: {len(tally)} function-target runs, {sum(r[2] for r in tally):,} arguments in all, "
          f"{sum(r[3] for r in tally)} mismatches; {time.time() - t_start:.0f} s")
    print("cr_verify: " + ("FAILED" if failed else "all results correctly rounded, identical on every target"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

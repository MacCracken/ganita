"""Writes tests/crmath.tcyr: the correctly rounded tier's test rows, each expected value certified by MPFR.

    python3 -I -B scripts/oracle/gen_crmath_tests.py .            # write tests/crmath.tcyr
    python3 -I -B scripts/oracle/gen_crmath_tests.py . --check    # exit 1 when it differs from what this writes

Every expected bit pattern is MPFR's correctly rounded value (scripts/oracle/mpfr_ref.py: 53 bits with binary64's
exponent range, or 24 with binary32's, subnormalized), computed here, never typed. The rows, per function:
- the IEEE special values and the C99 Annex F cases (NaN compares as any NaN);
- seeded arguments over the domain and its delicate regions (deterministic: random.Random with fixed seeds);
- the published hard-to-round arguments (Lefèvre–Muller for exp, ln, sin, cos, acos, asin, atan; Hubrecht–Jeannerod–
  Zimmermann for pow), exact and midpoint results (pow's 25^11.5 = 5^23, hypot's Pythagorean triples), and the
  arguments next to fl(k·π/2) where sin and cos take their accurate path;
- the 48 rows of the filing's repro (docs/development/issues/repros/2026-11-09-correctly-rounded-exp-sin-cos-hypot.cyr),
  whose expected bits are checked against MPFR here;
- last, DISPATCH: arguments at which the fast path's rounding test fails (found by seeded searches, 1.3.1), so the
  public name takes its accurate path; the tests assert that each one does, and that its result is MPFR's. They reach
  every fallback site of each public function, and where a site rounds between two candidates, each candidate is
  wrong at one of them, so no shortcut past the accurate path passes;
- binary32: every midpoint argument of scripts/oracle/f32_midpoints.tsv (all 2^32 inputs of the one-argument
  functions), jantu 2.0.1's powf midpoints, the atan2f tiny-quotient case atan2f(3·2^-149, 2) = 0x00000001 (sharira's,
  in the filing), exact binary32 ties of hypotf, and the binary32 arguments whose RN64(tanh x) comes nearest a
  binary32 midpoint (the binary32 tanh is ganita_f64_tanh_fast narrowed, 1.3.1).
Every binary64 row also runs the accurate path alone (`_gcr_cr_<f>_acc`; hypot: impetus's slow path on the scaled
operands) and the fast path wherever its test passes; every function is also called by name with typed arguments
(the typed calling convention) beside the untyped bit-pattern rows. ganita_f64_tanh_fast, which is not correctly
rounded, gets rows of its own: its bits from its documented formula evaluated here in binary64 (the exp from MPFR),
each checked to be within the error bound its doc comment states (read from src/crmath_api.cyr) of tanh computed in
80-digit decimal; a wrong bound in the doc stops the generator. hypot's NaN pairs are pinned bit for bit (1.3.1: the
targets differ there). `--check` compares all but the header's MPFR version, so it runs on any machine with MPFR 4.x
(CI's included). Stdlib only, besides libmpfr.
"""
import importlib.util
import math
import random
import re
import sys
from decimal import Decimal, localcontext
from pathlib import Path

sys.dont_write_bytecode = True
_here = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("mpfr_ref", _here / "mpfr_ref.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else ".").resolve()
CHECK = "--check" in sys.argv
OUT = ROOT / "tests" / "crmath.tcyr"
REPRO = ROOT / "docs/development/issues/repros/2026-11-09-correctly-rounded-exp-sin-cos-hypot.cyr"

fb, bits, f32, f32_bits, fb32 = M.from_bits, M.bits, M.f32, M.f32_bits, M.from_bits32
INF, NAN = float("inf"), float("nan")

# (id, name, arity, accurate entry or None, fast entry or None). ids as scripts/oracle/cr_verify.py's.
F64 = [
    (0, "exp", 1, "_gcr_cr_exp_acc", "_gcr_cr_exp_fast"),
    (2, "expm1", 1, "_gcr_cr_expm1_acc", "_gcr_cr_expm1_fast"),
    (3, "ln", 1, "_gcr_cr_ln_acc", "_gcr_cr_ln_fast"),
    (41, "log1p", 1, "_gcr_cr_log1p_acc", "_gcr_cr_log1p_fast"),
    (42, "log2", 1, "_gcr_cr_log2_acc", "_gcr_cr_log2_fast"),
    (4, "log10", 1, "_gcr_cr_log10_acc", "_gcr_cr_log10_fast"),
    (6, "sin", 1, "_gcr_cr_sin_acc", "_gcr_cr_sin_fast"),
    (7, "cos", 1, "_gcr_cr_cos_acc", "_gcr_cr_cos_fast"),
    (10, "sincos", 1, "_gcr_cr_sincos_acc", "_gcr_cr_sincos_fast"),
    (11, "tan", 1, "_gcr_cr_tan_acc", "_gcr_cr_tan_fast"),
    (9, "acos", 1, "_gcr_cr_acos_acc", "_gcr_cr_acos_fast"),
    (13, "asin", 1, "_gcr_cr_asin_acc", "_gcr_cr_asin_fast"),
    (14, "atan", 1, "_gcr_cr_atan2_acc", "_gcr_cr_atan2_fast"),
    (8, "atan2", 2, "_gcr_cr_atan2_acc", "_gcr_cr_atan2_fast"),
    (12, "hypot", 2, "crt_hypot_slow", None),
    (5, "pow", 2, "_gcr_cr_pow_acc", "_gcr_cr_pow_fast"),
    (40, "tanh", 1, "_gcr_cr_tanh_acc", "_gcr_cr_tanh_fast"),
]
REF64 = {"exp": M.exp, "expm1": M.expm1, "ln": M.log, "log1p": M.log1p, "log2": M.log2, "log10": M.log10,
         "sin": M.sin, "cos": M.cos, "tan": M.tan, "acos": M.acos, "asin": M.asin, "atan": M.atan, "atan2": M.atan2,
         "hypot": M.hypot,
         "pow": M.pow, "tanh": M.tanh}
REF32 = {"exp": M.expf, "expm1": M.expm1f, "ln": M.logf, "log1p": M.log1pf, "log2": M.log2f, "log10": M.log10f,
         "sin": M.sinf, "cos": M.cosf, "tan": M.tanf, "acos": M.acosf, "asin": M.asinf, "atan": M.atanf,
         "atan2": M.atan2f, "hypot": M.hypotf,
         "pow": M.powf, "tanh": M.tanhf}

SPECIALS = [0.0, -0.0, INF, -INF, NAN, fb(1), -fb(1), fb(0x000FFFFFFFFFFFFF), fb(0x0010000000000000),
            -fb(0x0010000000000000), fb(0x7FEFFFFFFFFFFFFF), -fb(0x7FEFFFFFFFFFFFFF), 1.0, -1.0, 2.0, -2.0, 0.5, -0.5,
            10.0, 0.1, -0.1, 2.0 ** -27, -(2.0 ** -27), 2.0 ** -54, 2.0 ** -60, 708.0, -708.0, 1e300, -1e-300]
HARD = {
    "exp": ["-0x1.ed318efb627eap-27", "-0x1.40000000000c8p-46", "-0x1.0000000000001p-51", "0x1.fffffffffffffp-53",
            "0x1.fffffffffff80p-46", "0x1.1ffffffffffafp-45", "0x1.83d4bcdebb3f4p+2", "0x1.62e42fefa39efp+9",
            "-0x1.74910d52d3051p+9", "-0x1.74910d52d3052p+9"],
    "ln": ["0x1.ea71d85cee020p-509", "0x1.9476e304cd7c7p-384", "0x1.26e9c4d327960p-232", "0x1.61395577202f8p-35",
           "0x1.62a88613629b6p+678"],
    "sin": ["0x1.e0000000001c2p-20", "0x1.598bae9e632f6p-7", "0x1.fe767739d0f6dp-2", "0x1.921fb54442d18p+0",
            "0x1.6756745770a51p+1", "0x1.921fb54442d18p+1", "0x1.921fb54442d18p+2", "0x1.2d97c7f3321d2p+2",
            "0x1.f6a7a2955385ep+1023"],
    "cos": ["0x1.8000000000009p-23", "0x1.8000000000024p-22", "0x1.2000000000f30p-18", "0x1.06b505550e6b2p-9",
            "0x1.97ccd3d2c438fp-6", "0x1.6b8a6273d7c21p+0", "0x1.921fb54442d18p+0", "0x1.921fb54442d18p+1"],
    "acos": ["0x1.fd737be914578p-11", "-0x1.fd737be914578p-11", "0x1.dffffffffc0b8p-19", "0x1.6a09e667f3bcdp-1"],
    "asin": ["0x1.dfffffffff02ep-20", "0x1.dffffffffc0b8p-19", "0x1.e9950730c4696p-2", "-0x1.e9950730c4696p-2"],
    "atan2": ["0x1.e000000000546p-21", "0x1.22e8d75e2bc7fp-11", "0x1.a933fe176b375p-3", "0x1.7ba49f739829fp-1",
              "0x1.06b8e2c3cc000p+52"],
    "pow": [("0x1.0fbcd29b56829p-1", "0x1.57347b643eac2p-1"), ("0x1.30b3e414e3d3bp-1", "0x1.a6c0a38da8066p-1"),
            ("0x1.470574d68e0afp+1", "0x1.02e0706205c0ep+1"), ("0x1.f80b060553772p-1", "0x1.99cp+13"),
            ("0x1.524ebae943097p+1", "0x1.ep-2")],
}
# Arguments at which the fast path's rounding test fails, so the public name returns the accurate path's result. Found
# by seeded searches (the 1.3.1 audit repair): uniform arguments over [-700, 700] for exp, [-1, 1] for expm1, acos and
# asin, |x - 1| < 2^-9 for ln, log2 and log10, |x| < 2^-8 for log1p, [-10, 10] for sin, cos, sincos, tan, atan, atan2
# and hypot, [-20, 20] for tanh, x in [0.5, 2) with y in [-10, 10) for pow; then, for the public functions' other
# fallback sites, exp beyond -708, expm1 below 2^-6, ln and log10 at subnormals, sin and cos from 2^20 (Payne-Hanek),
# atan2 at subnormals and pow at a negative x. Chosen so that every fallback site is reached and, where the site
# rounds between two candidates inline (u and v, one ulp apart), one row's result is u and another's v: returning
# either candidate, or the failed fast value, in place of the accurate path fails a row (checked by mutating each
# site of src/crmath.cyr and asin's in src/crmath_api.cyr). crt_rows64 asserts that each row fails the test (hypot:
# that impetus's phase 1 leaves it to the slow path), and its result is MPFR's.
DISPATCH = {
    "exp": [0xC0705860D9AED362, 0xC05FF94124F01458, 0x4059B6BA4C833F80, 0xC08632617B0130AB],
    "expm1": [0xBFD76917731CD220, 0xBFE0D7CE207472F8, 0xBF784214FC853100, 0xBF814C3F73D98B00],
    "ln": [0x3FEFFB95B7976D1D, 0x3FEFEBC2042F6F9C, 0x3FEFFBC87EDDBDC0, 0x00043E5DA48CE884],
    "log1p": [0xBF4D190C3FBA8800, 0xBF51EAA5492C8A64, 0xBF51CE9F52EAE68C],
    "log2": [0x3FEFF9FF787BF229, 0x3FEFFB491598FA29, 0x3FEFFB4969BAF3F4],
    "log10": [0x3FEFF83AB22AD8A5, 0x3FEFF9CACCC3DD76, 0x3FEFF97723FCB25C, 0x0003A46A1E4ECFB7],
    "sin": [0x400CDBE90F9F9728, 0x3FDA1A3CD42D17A0, 0xC02139DAD0E306D3, 0x7A56A0A40590E9D2, 0xF011903F0A890F37],
    "cos": [0xC021CC5A0FB9D83C, 0xC0056EBD8AD16C32, 0x4023822CB702E32A, 0xCB956E3854650C11, 0x55602990922E9B05],
    "sincos": [0x4023D6C139F5650A, 0x3FBFBEA82F072A80, 0xBFDDB051DB679820],
    "tan": [0xC01B6977AE986C82, 0x401A10C6231F84D0, 0x4020145832BAB9B8],
    "acos": [0x3FCCF714A4D41B58, 0x3FB892BE75DC1030, 0xBFD5C5E9A6BBFB80],
    "asin": [0xBFC43C1BECBFED28, 0x3FEB6D6A04FCA614, 0xBFCD78815B3E0B68],
    "atan": [0x40231E50BAE2BC5A, 0xBFF403DA3B101970, 0x3FF81138CD42E7C0],
    "atan2": [(0xC00C2B337EC82C12, 0x4012D82E3714796A), (0xC0083E90BD769CAC, 0x40065915B9BA0118),
              (0xBFD0302F4F5521C0, 0x402131632B26CB20), (0x800C97CFA2567EA5, 0x000EA8573EB06B05)],
    "hypot": [(0xC005465EF7DE2F94, 0x3FC3FFD662B3FF00), (0x4017051CC7153B84, 0xBFF6EDF04641C110),
              (0x4020ED3B722ECCEC, 0x401204D2F2EBBE78)],
    "pow": [(0x3FF0B47BB3D1BC0B, 0xC00B0E06BD68E740), (0x3FE002CF4274F148, 0xC021CF3203936037),
            (0x3FF183F50151196E, 0x401B76692BA3FE90), (0xBFFBE7E98BF23BEC, 0x401C000000000000)],
    "tanh": [0xBFF0BF4C48F32280, 0xBFE4F8E4BF157D20, 0x3FB85FB2AFAE7000],
}
# The binary32 arguments whose RN64(tanh x) comes nearest a binary32 midpoint: the nearest in each sixteenth of
# [2^-27, 10) by an exhaustive scan (1.3.1), 5, 9, 13, 14, 18 and 25 binary64 ulps (none is nearer than 5): where
# ganita_f32_tanh_cr, ganita_f64_tanh_fast narrowed, would misround first.
TANH32_NEAR = [0x3AC37DE2, 0x3EEE0566, 0x3CD41B91, 0x40ACB4D0, 0x3D7C3055, 0x3FF8BC7E]
PI = math.pi


def hx(s):
    return float.fromhex(s)


def ulps(x, k):
    b = bits(x)
    o = b if b < (1 << 63) else -(b & ((1 << 63) - 1))
    o += k
    return fb(o if o >= 0 else ((-o) | (1 << 63)))


def ulps32(x, k):
    b = f32_bits(x)
    o = b if b < 0x80000000 else -(b & 0x7FFFFFFF)
    o += k
    return fb32(o if o >= 0 else ((-o) | 0x80000000))


def bu(rng, e0, e1):
    """A double with a uniformly random binade in [2^e0, 2^e1] and significand (subnormal binades too)."""
    e = rng.randint(e0, e1)
    if e < -1022:
        k = e + 1074
        return fb((1 << k) | rng.randrange(0, 1 << k))
    return fb(((e + 1023) << 52) | rng.randrange(0, 1 << 52))


def bu32(rng, e0, e1):
    e = rng.randint(e0, e1)
    if e < -126:
        k = e + 149
        return fb32((1 << k) | rng.randrange(0, 1 << k))
    return fb32(((e + 127) << 23) | rng.randrange(0, 1 << 23))


def sg(rng):
    return rng.choice((1.0, -1.0))


def kpio2(k):
    """RN(k·π/2), from 1,600 bits of π (Machin's formula in exact integers)."""
    from fractions import Fraction

    def atan_inv(n, scale):
        total, term, j, sign = 0, scale // n, 1, 1
        while term:
            total += sign * (term // j)
            term //= n * n
            j += 2
            sign = -sign
        return total
    s = 1 << 1664
    pi_int = (16 * atan_inv(5, s) - 4 * atan_inv(239, s)) >> 64
    return float(Fraction(k * pi_int, 1 << 1601))


def args64(name, rng):
    """The arguments of a binary64 function: specials, hard cases, seeded regions."""
    sp = list(SPECIALS)
    if name in ("exp", "expm1"):
        return sp + [hx(h) for h in HARD["exp"]] + [rng.uniform(-745.2, 709.8) for _ in range(16)] + \
            [sg(rng) * bu(rng, -60, 3) for _ in range(16)] + [-37.42994775023704, ulps(-37.42994775023704, -1),
                                                             709.782712893384, ulps(709.782712893384, 1)]
    if name in ("ln", "log2", "log10", "log1p"):
        extra = [hx(h) for h in HARD["ln"]] + [10.0 ** k for k in range(-5, 23, 3)] + \
            [2.0 ** k for k in (-1074, -1022, -1, 1, 52, 1023)] + [bu(rng, -1074, 1023) for _ in range(20)] + \
            [rng.uniform(1 - 2.0 ** -6, 1 + 2.0 ** -6) for _ in range(8)] + [ulps(1.0, d) for d in (-2, -1, 1, 2)]
        if name == "log1p":
            extra += [-1.0, ulps(-1.0, 1), -0.75, -2.0 ** -11, 2.0 ** -11, 2.0 ** -61, -(2.0 ** -61)] + \
                [-rng.random() for _ in range(8)]
        return sp + extra
    if name in ("sin", "cos", "sincos", "tan"):
        near = [ulps(kpio2(k), d) for k in (1, 2, 3, 4, 7, 29, 64, 1000) for d in (-1, 0, 1)]
        return sp + [hx(h) for h in HARD["sin"] + HARD["cos"]] + near + \
            [rng.uniform(-10.0, 10.0) for _ in range(16)] + [sg(rng) * bu(rng, 20, 1023) for _ in range(8)] + \
            [sg(rng) * bu(rng, -40, 19) for _ in range(12)] + [2.0 ** 20, ulps(2.0 ** 20, -1)]
    if name == "acos":
        return sp + [hx(h) for h in HARD["acos"]] + [rng.uniform(-1.0, 1.0) for _ in range(20)] + \
            [1.0 - 2.0 ** -rng.uniform(1, 53) for _ in range(6)] + [ulps(1.0, -1), ulps(-1.0, -1), 2.0 ** -56,
                                                                    ulps(2.0 ** -56, -1), 1.0000000000000002]
    if name == "asin":
        e26 = 2.0 ** -26
        return sp + [hx(h) for h in HARD["asin"]] + [ulps(hx(h), d) for h in HARD["asin"][:3] for d in (-1, 1)] + \
            [rng.uniform(-1.0, 1.0) for _ in range(20)] + [1.0 - 2.0 ** -rng.uniform(1, 53) for _ in range(6)] + \
            [ulps(1.0, -1), ulps(-1.0, -1), e26, ulps(e26, -1), -e26, ulps(-e26, -1), 0.7071067811865476,
             0.7071067811865475, -0.7071067811865476, 0.5, ulps(0.5, -1), 1.0000000000000002] + \
            [s * v for v in (1.5 * e26, 1.75 * e26, ulps(2 * e26, -1), 2 * e26) for s in (1.0, -1.0)]
    if name == "atan":
        hard = [hx(h) for h in HARD["atan2"]]
        return sp + hard + [-h for h in hard] + [ulps(h, d) for h in hard for d in (-1, 1)] + \
            [rng.uniform(-10.0, 10.0) for _ in range(16)] + [sg(rng) * bu(rng, -1074, 1023) for _ in range(16)] + \
            [s * v for v in (2.0 ** -26, 1.5 * 2.0 ** -26, 2.0 ** -25, ulps(2.0 ** -59, -1), 2.0 ** -59, 2.0 ** 59,
                             ulps(2.0 ** 60, -1), 2.0 ** 60, ulps(1.0, -1), ulps(1.0, 1), 2.0 ** 53, 1e300)
             for s in (1.0, -1.0)]
    if name == "tanh":
        one = 19.061547465398494
        return sp + [one, ulps(one, 1), -one, 2.0 ** -7, -(2.0 ** -7), 0.5493061443340549, 20.0, 50.0] + \
            [rng.uniform(-20.0, 20.0) for _ in range(16)] + [sg(rng) * bu(rng, -40, 4) for _ in range(16)]
    raise KeyError(name)


def pyth(rng, n, cmin, cmax, leg):
    """Primitive Pythagorean triples (a, b, c) with c in [2^cmin, 2^cmax) (odd) and legs below 2^leg."""
    out = []
    lo, hi = math.isqrt(1 << (cmin - 1)), math.isqrt(1 << cmax)
    while len(out) < n:
        m = rng.randint(lo, hi)
        k = rng.randint(1, m - 1)
        if (m - k) % 2 == 0 or math.gcd(m, k) != 1:
            continue
        a, b, c = m * m - k * k, 2 * m * k, m * m + k * k
        if (1 << cmin) <= c < (1 << cmax) and a < (1 << leg) and b < (1 << leg):
            out.append((a, b, c))
    return out


def args64_2(name, rng):
    vals = [0.0, -0.0, INF, -INF, NAN, 1.0, -1.0, 2.0, 0.5, -0.5, 3.0, fb(1), fb(0x7FEFFFFFFFFFFFFF),
            2.0 ** -1022, 1e-300]
    sp = [(x, y) for x in vals for y in vals]
    if name == "atan2":
        return sp + [(hx(h), 1.0) for h in HARD["atan2"]] + [(-hx(h), -1.0) for h in HARD["atan2"]] + \
            [(rng.uniform(-10, 10), rng.uniform(-10, 10)) for _ in range(16)] + \
            [(sg(rng) * bu(rng, -1074, 1023), sg(rng) * bu(rng, -1074, 1023)) for _ in range(16)] + \
            [(3 * 2.0 ** -60, 2.0 ** 1015), (fb(3), 2.0), (2.0 ** -1074, 1.5), (fb(5), 4.0), (1.0, 1.0),
             (-1.0, -1.0), (fb(1), 2.0 ** 1023)]
    if name == "hypot":
        ex = []
        for a, b, c in pyth(rng, 6, 20, 53, 53) + pyth(rng, 6, 53, 54, 53):
            e = rng.choice((0, rng.randint(-1100, -1000), rng.randint(900, 970), rng.randint(-60, 60)))
            ex.append((math.ldexp(float(a), e), math.ldexp(float(b), e)))
        return sp + ex + [(rng.uniform(-10, 10), rng.uniform(-10, 10)) for _ in range(16)] + \
            [(sg(rng) * bu(rng, -1074, 1023), sg(rng) * bu(rng, -1074, 1023)) for _ in range(12)] + \
            [(bu(rng, -1074, -1021), bu(rng, -1074, -1021)) for _ in range(6)] + \
            [(1.0, 2.0 ** -54), (1.0, ulps(2.0 ** -54, 1)), (fb(0x7FEFFFFFFFFFFFFF), fb(0x7FEFFFFFFFFFFFFF)),
             (fb(3), fb(4)), (3.0, 4.0)]
    if name == "pow":
        return sp + [(hx(a), hx(b)) for a, b in HARD["pow"]] + \
            [(rng.uniform(1e-3, 100.0), rng.uniform(-10.0, 10.0)) for _ in range(16)] + \
            [(bu(rng, -1074, 1023), rng.uniform(-1100.0, 1100.0)) for _ in range(8)] + \
            [(25.0, 11.5), (3 * 2.0 ** -215, 5.0), (9 * 2.0 ** -430, 2.5), (0.5, 1075.0), (0.5, 1074.0),
             (2.0, -1075.0), (10.0, 22.0), (10.0, 23.0), (-1.0, fb(0x7FEFFFFFFFFFFFFF)), (-2.0, 3.0), (-2.0, 0.5),
             (-0.0, -3.0), (1.0 + 2.0 ** -52, 2.0 ** 60), (27.0, hx("0x1.5555555555555p-2"))]
    raise KeyError(name)


SPECIALS32 = [0.0, -0.0, INF, -INF, NAN, fb32(1), -fb32(1), fb32(0x00800000), fb32(0x7F7FFFFF), -fb32(0x7F7FFFFF),
              1.0, -1.0, 2.0, 0.5, 10.0, f32(0.1), -f32(0.1), 2.0 ** -24, -(2.0 ** -24), 88.0, -88.0, 100.0, -104.0]


def args32(name, rng):
    sp = list(SPECIALS32)
    lo, hi = {"exp": (-104, 89), "expm1": (-20, 89), "tanh": (-12, 12), "sin": (-20, 20), "cos": (-20, 20),
              "sincos": (-20, 20), "tan": (-20, 20), "acos": (-1, 1), "asin": (-1, 1),
              "atan": (-20, 20)}.get(name, (0, 1000))
    xs = sp + [f32(rng.uniform(lo, hi)) for _ in range(12)]
    if name == "tanh":
        xs += [s * fb32(b) for b in TANH32_NEAR for s in (1.0, -1.0)] + [9.0, f32(9.010913), 10.0, -10.0]
    if name in ("ln", "log2", "log10", "log1p"):
        xs += [bu32(rng, -149, 127) for _ in range(12)] + [f32(10.0 ** k) for k in range(0, 11)] + \
            [2.0 ** k for k in (-149, -126, 127)]
    elif name in ("acos", "asin"):
        xs += [sg(rng) * bu32(rng, -149, -1) for _ in range(8)]
    else:
        xs += [sg(rng) * bu32(rng, -149, 7) for _ in range(12)]
    return xs


def args32_2(name, rng):
    vals = [0.0, -0.0, INF, -INF, NAN, 1.0, -1.0, 2.0, 0.5, 3.0, fb32(1), fb32(0x7F7FFFFF), 2.0 ** -126]
    sp = [(x, y) for x in vals for y in vals]
    rows = sp + [(sg(rng) * bu32(rng, -149, 127), sg(rng) * bu32(rng, -149, 127)) for _ in range(12)]
    if name == "pow":
        rows += [(f32(rng.uniform(1e-3, 100.0)), f32(rng.uniform(-8.0, 8.0))) for _ in range(12)]
        rows += [(25.0, 1.5), (2.0, 10.0), (f32(0.1), 2.0), (-2.0, 3.0), (-1.0, fb32(0x7F7FFFFF))]
    if name == "atan2":
        rows += [(3 * fb32(1), 2.0), (-3 * fb32(1), 2.0), (5 * fb32(1), 2.0), (3 * fb32(1), 4.0)]
    if name == "hypot":
        rows += [(388131.0, 16777180.0), (3 * fb32(1), 4 * fb32(1))] + near_mid_hypot(rng, 6)
        for a, b, c in pyth(rng, 8, 24, 25, 24) + pyth(rng, 8, 8, 24, 24):
            e = rng.choice((0, rng.randint(-149, -100), rng.randint(60, 100)))
            x, y = f32(math.ldexp(float(a), e)), f32(math.ldexp(float(b), e))
            if math.ldexp(x, -e) == a and math.ldexp(y, -e) == b:
                rows.append((x, y))
    return rows


def near_mid_hypot(rng, n):
    """n binary32 pairs (M − 1, y) with M an odd 25-bit integer and y² within 2^-5 of 2M − 1 (y the binary32 nearest
    √(2M − 1)), so x² + y² is within about 2^-53·M² of M² without equalling it: RN64(hypot) is the binary32 midpoint M
    and the tie-break must find the side (searched over seeded M; MPFR confirms each)."""
    out = []
    while len(out) < n:
        m = rng.randrange((1 << 24) + 1, 1 << 25, 2)
        y = f32(math.sqrt(2 * m - 1))
        x = float(m - 1)
        r = M.hypot(x, y)
        if r == float(m) and M.side("hypot", (x, y), r) != 0:
            out.append((x, y))
    return out


def midpoints():
    out = {}
    for ln in (ROOT / "scripts/oracle/f32_midpoints.tsv").read_text().split("\n"):
        if ln and not ln.startswith(("#", "count")):
            f, xb, yb, rb = ln.split("\t")
            out.setdefault(f, []).append((int(xb, 16), int(yb, 16), int(rb, 16)))
    return out


JANTU_POWF = [(0x0423AA4A, 0x3F2AC083, 0x17E8E484), (0x08BBF46A, 0xBE99999A, 0x4FE421F2),
              (0x0AE5A3EE, 0x3F2AC083, 0x1C68652B), (0x1535A234, 0x3F2AC083, 0x2347B5AC),
              (0x1DC9193A, 0xBE99999A, 0x49937D70), (0x28C43CD3, 0x3F2AC083, 0x30542F4E),
              (0x57A629A1, 0xBE99999A, 0x38336749), (0x68390912, 0x3F2AC083, 0x5AA6C224),
              (0x6F051C21, 0xBE99999A, 0x3132E7E5)]


def repro_rows():
    """The filing's 48 rows: (function, x bits, y bits, expected bits), each expected value checked against MPFR."""
    which = {0: "hypot", 1: "exp", 2: "sin", 3: "cos", 4: "pow", 5: "atan2"}
    rows = []
    for m in re.finditer(r"check\(\"\w+\", (\d), ([^,]+), ([^,]+), ([^)]+\)?)\);", REPRO.read_text()):
        def val(s):
            s = s.strip()
            mm = re.fullmatch(r"\(0 - (\d+)\)", s)
            return (-int(mm.group(1))) & 0xFFFFFFFFFFFFFFFF if mm else int(s)
        f = which[int(m.group(1))]
        x, y, w = val(m.group(2)), val(m.group(3)), val(m.group(4))
        ref = REF64[f](fb(x), fb(y)) if f in ("hypot", "pow", "atan2") else REF64[f](fb(x))
        assert bits(ref) == w, f"repro {f}({x:#x}, {y:#x}): expected {w:#x}, MPFR {bits(ref):#x}"
        rows.append((f, x, y, w))
    assert len(rows) == 48, len(rows)
    return rows


def table(name, words):
    """A `var name: i64[n] = { … };` of 64-bit words, four a line."""
    out = [f"var {name}: i64[{len(words)}] = {{"]
    for i in range(0, len(words), 4):
        out.append("    " + ", ".join(f"0x{w & 0xFFFFFFFFFFFFFFFF:016X}" for w in words[i:i + 4]) + ",")
    out.append("};")
    return "\n".join(out)


def generate():
    rng_seed = {f[1]: 3000 + f[0] for f in F64}
    mids = midpoints()
    tables = []
    calls = []
    counts = {}
    rep = repro_rows()
    for fid, name, ar, acc, fast in F64:
        rng = random.Random(rng_seed[name])
        words = []
        if ar == 1:
            for x in args64(name, rng):
                if name == "sincos":
                    words += [bits(x), bits(M.sin(x)), bits(M.cos(x))]
                else:
                    words += [bits(x), bits(REF64[name](x))]
            for f, x, y, w in rep:
                if f == name:
                    words += [x, w]
            for xb in DISPATCH[name]:
                x = fb(xb)
                if name == "sincos":
                    words += [xb, bits(M.sin(x)), bits(M.cos(x))]
                else:
                    words += [xb, bits(REF64[name](x))]
        else:
            for x, y in args64_2(name, rng):
                words += [bits(x), bits(y), bits(REF64[name](x, y))]
            for f, x, y, w in rep:
                if f == name:
                    words += [x, y, w]
            for xb, yb in DISPATCH[name]:
                words += [xb, yb, bits(REF64[name](fb(xb), fb(yb)))]
        stride = 3 if (ar == 2 or name == "sincos") else 2
        n = len(words) // stride
        nd = len(DISPATCH[name])
        counts[name] = n
        tname = f"CRT_F64_{name.upper()}"
        lay = "x, sin, cos" if name == "sincos" else "x, y, want" if ar == 2 else "x, want"
        tables.append(f"# {name}: {n} rows of ({lay}), then the filing's repro rows, and last {nd} rows at which the "
                      "fast path's test fails.")
        tables.append(table(tname, words))
        calls.append(f"crt_rows64({fid}, &{tname}, {n}, {nd});")
    for fid, name, ar, acc, fast in F64:
        rng = random.Random(rng_seed[name] + 500)
        words = []
        if ar == 1:
            xs = args32(name, rng)
            mnames = ("sin", "cos") if name == "sincos" else (name,)
            for mn in mnames:
                xs += [fb32(xb) for xb, _, _ in mids.get(mn, [])]
            for x in xs:
                if name == "sincos":
                    words += [f32_bits(x), f32_bits(M.sinf(x)), f32_bits(M.cosf(x))]
                else:
                    words += [f32_bits(x), f32_bits(REF32[name](x))]
            for mn in mnames:          # the tsv's binary32 answers agree with this script's MPFR call
                for xb, _, rb in mids.get(mn, []):
                    assert f32_bits(REF32[mn](fb32(xb))) == rb
        else:
            for x, y in args32_2(name, rng):
                words += [f32_bits(x), f32_bits(y), f32_bits(REF32[name](x, y))]
            if name == "pow":
                for xb, yb, rb in JANTU_POWF:
                    assert f32_bits(M.powf(fb32(xb), fb32(yb))) == rb, (hex(xb), hex(yb))
                    words += [xb, yb, rb]
        stride = 3 if (ar == 2 or name == "sincos") else 2
        n = len(words) // stride
        counts[name + "f"] = n
        tname = f"CRT_F32_{name.upper()}"
        lay = "x, sin, cos" if name == "sincos" else "x, y, want" if ar == 2 else "x, want"
        tables.append(f"# {name}, binary32: {n} rows of ({lay}), the midpoint arguments last.")
        tables.append(table(tname, words))
        calls.append(f"crt_rows32({fid + 100}, &{tname}, {n});")
    trows = tanh_fast_rows()
    tables.append(f"# ganita_f64_tanh_fast: {len(trows)} rows of (x, its bits), the formula's (see tanh_fast_rows).")
    tables.append(table("CRT_TANH_FAST", [w for r in trows for w in r]))
    calls.append(f"crt_tanh_fast(&CRT_TANH_FAST, {len(trows)});")
    counts["tanh_fast"] = len(trows)
    srows = side_rows(mids)
    words = [w for r in srows for w in r]
    tables.append(f"# The binary32 tie-breaks: {len(srows)} rows of (id, a, b, y, side), MPFR's sign of f(a, b) − y "
                  "at a binary32 midpoint y.")
    tables.append(table("CRT_SIDES", words))
    calls.append(f"crt_sides(&CRT_SIDES, {len(srows)});")
    counts["tie-breaks"] = len(srows)
    return tables, calls, counts


# Cephes' tanh rational (Moshier, Cephes Math Library 2.x, tanh.c), as published: P0, P1, P2, Q0, Q1, Q2.
CEPHES_TANH = (-9.64399179425052238628e-1, -9.92877231001918586564e1, -1.61468768441708447952e3,
               1.12811678491632931402e2, 2.23548839060100448583e3, 4.84406305325125486048e3)
# ganita_f64_tanh_fast's worst arguments in each band, against MPFR (the 1.3.1 audit, F040): 1.3448 ulp on
# [0.625, 2), 0.9142 and 0.8942 below 0.625, 0.5618 and 0.5615 above 2, and the 1.3.0 doc's own worst.
TANH_FAST_WORST = [0x3FE4000000193037, 0x3FE4000000847DA7, 0x3FE16DCF3DF40FFD, 0x3FE193E9FAACB636,
                   0x3FE15AD0137DAE91, 0x40009592C61714A6, 0x40009759D571CA45, 0x4000A15360018D21]


def tanh_fast(x):
    """ganita_f64_tanh_fast by its doc comment's formula, in binary64 (Python's float operations round once each, to
    nearest even, as f64_add, f64_mul and f64_div do), e^(2|x|) from MPFR: the rational below 0.625,
    1 - 2/(e^(2|x|) + 1) to 20, 1 above; odd; a NaN is itself."""
    if x != x:
        return x
    a = abs(x)
    if a > 20.0:
        r = 1.0
    elif a < 0.625:
        p0, p1, p2, q0, q1, q2 = CEPHES_TANH
        z = a * a
        p = (p0 * z + p1) * z + p2
        q = ((z + q0) * z + q1) * z + q2
        r = a + a * ((z * p) / q)
    else:
        r = 1.0 - 2.0 / (M.exp(a + a) + 1.0)
    return -r if math.copysign(1.0, x) < 0 else r


def tanh_fast_bounds():
    """The three error bounds (ulps below 0.625, on [0.625, 2), above) in ganita_f64_tanh_fast's doc comment."""
    text = " ".join(ln.lstrip("#").strip() for ln in (ROOT / "src/crmath_api.cyr").read_text().split("\n")
                    if ln.startswith("#"))
    m = re.search(r"at most ([0-9.]+) ulp below 0\.625, ([0-9.]+) ulp on \[0\.625, 2\) and ([0-9.]+) ulp above", text)
    assert m, "src/crmath_api.cyr: ganita_f64_tanh_fast's ACCURACY sentence not found"
    return tuple(float(v) for v in m.groups())


def tanh_ulps(x, y):
    """|y - tanh x| in ulps of tanh x, x >= 2^-30, with tanh x = (e^2x - 1)/(e^2x + 1) in 80-digit decimal."""
    with localcontext() as c:
        c.prec = 80
        e = (2 * Decimal(abs(x))).exp()
        t = (e - 1) / (e + 1)
        ulp = Decimal(2) ** (math.frexp(float(t))[1] - 53)
        return float(abs(Decimal(abs(y)) - t) / ulp)


def tanh_fast_rows():
    """(x, ganita_f64_tanh_fast(x)) rows, x ≥ +0 (the tests run -x as well): each band's worst arguments
    (TANH_FAST_WORST), both sides of the 0.625 cut and of 2, the exp form up to 20 (5 to 18.5 give 1 - k ulp, not 1)
    and the saturation past it, the specials. Each row's error is checked here against the doc comment's bound for
    its band: a bound the code exceeds stops this."""
    xs = [fb(w) for w in TANH_FAST_WORST] + [0.5, ulps(0.625, -1), 0.625, fb(0x3FE55D66EA514FED), 1.5,
                                            ulps(2.0, -1), 2.0, 3.5, 5.0, 10.0, 15.0, 17.0, 18.5, 19.0,
                                            19.061547465398494, 20.0, ulps(20.0, 1), 25.0, 2.0 ** -30, 0.75, 2.5]
    xs += [0.0, fb(1), INF, NAN]                 # crt_tanh_fast runs -x too
    bound = tanh_fast_bounds()
    rows = []
    for x in xs:
        y = tanh_fast(x)
        a = abs(x)
        if 2.0 ** -30 <= a < INF:
            b = bound[0] if a < 0.625 else bound[1] if a < 2.0 else bound[2]
            e = tanh_ulps(x, y)
            assert e <= b, f"tanh_fast({x!r} = 0x{bits(x):016x}) is {e:.4f} ulp off; its doc comment says {b}"
        rows.append((bits(x), bits(y)))
    return rows


def f32_mid(b):
    """1 if the binary64 bits b are a binary32 midpoint (`_gcr_f32_is_mid`)."""
    eb = (b >> 52) & 0x7FF
    e = eb - 1023
    if eb == 0 or eb == 0x7FF or e >= 128 or e < -150:
        return 0
    m = (b & 0xFFFFFFFFFFFFF) | (1 << 52)
    sh = 28 if e >= -126 else -e - 98
    return int(m & ((2 << sh) - 1) == 1 << sh)


def side_rows(mids):
    """(id, a, b, y, side) for every binary32 tie-break the tests can reach: the midpoint arguments of the one-argument
    functions (their side functions at x and y = RN64(f(x))), jantu's powf pairs (on magnitudes), and the atan2f,
    powf and hypotf rows of the binary32 tables whose binary64 result is a midpoint. side is MPFR's sign of f − y."""
    ids = {"ln": (3, "log"), "log1p": (41, "log1p"), "sin": (6, "sin"), "cos": (7, "cos"), "acos": (9, "acos"),
           "asin": (13, "asin"), "atan": (14, "atan"), "log10": (4, "log10"), "tan": (11, "tan")}
    rows = []
    for f, (fid, mname) in ids.items():
        for xb, yb, _ in mids.get(f, []):
            x = fb32(xb)
            rows.append((fid, bits(x), 0, yb, M.side(mname, (x,), fb(yb))))
    pairs = [(5, fb32(a), fb32(b)) for a, b, _ in JANTU_POWF]
    for fid, name in ((5, "pow"), (8, "atan2"), (12, "hypot")):
        pairs += [(fid, x, y) for x, y in args32_2(name, random.Random(3000 + fid + 500))]
    seen = set()
    for fid, x, y in pairs:
        name = {5: "pow", 8: "atan2", 12: "hypot"}[fid]
        r = REF64[name](x, y)
        if not f32_mid(bits(r)) or (fid, x, y) in seen:
            continue
        seen.add((fid, x, y))
        if fid == 5:          # the side is taken on magnitudes: |x|^y against |r|
            ax, ar = abs(x), abs(r)
            rows.append((5, bits(ax), bits(y), bits(ar), M.side("pow", (ax, y), ar)))
        else:
            rows.append((fid, bits(x), bits(y), bits(r), M.side(name, (x, y), r)))
    return rows


HEAD = r"""# crmath.tcyr — ganita's correctly rounded tier (src/crmath_api.cyr), every expected bit pattern MPFR's.
# GENERATED by scripts/oracle/gen_crmath_tests.py (MPFR MPFR_VERSION): do not edit. Regenerate:
#   python3 -I -B scripts/oracle/gen_crmath_tests.py .
#
# Each row is an argument and MPFR's correctly rounded result (53 bits with binary64's exponent range, or 24 bits
# with binary32's, subnormalized; a NaN matches any NaN). crt_rows64 runs a binary64 table through the public
# function by name in ganita's untyped bit-pattern style, through its accurate path alone (`_gcr_cr_<f>_acc`;
# hypot: impetus's slow path, crt_hypot_slow) and through its fast path wherever its rounding test passes; crt_rows32
# runs a binary32 table, whose last rows are every binary32 midpoint argument of scripts/oracle/f32_midpoints.tsv
# (all 2^32 inputs of the one-argument functions) and jantu's powf midpoints. crt_typed calls every function again
# with typed f64 / f32 arguments. The binary64 tables end with the 48 rows of the filing's repro
# (docs/development/issues/repros/2026-11-09-correctly-rounded-exp-sin-cos-hypot.cyr), then rows at which the fast
# path's rounding test fails, each asserted to take the accurate path through the public name. crt_tanh_fast pins
# ganita_f64_tanh_fast's own bits (its formula's, evaluated by the generator, each within the error bound its doc
# comment states); crt_hypot_nans pins hypot's NaN pairs bit for bit, where the targets differ. Its own includes, so
# it builds with `cyrius build --no-deps` too: the stdlib leaves it calls (io for print) and the three crmath files,
# nothing else of ganita's.

include "lib/syscalls.cyr"
include "lib/string.cyr"
include "lib/alloc.cyr"
include "lib/fmt.cyr"
include "lib/io.cyr"
include "lib/vec.cyr"
include "lib/assert.cyr"
include "src/crmath_data.cyr"
include "src/crmath.cyr"
include "src/crmath_api.cyr"

# The f64 whose bit pattern is w, typed (for the typed calls).
fn crt_f(w): f64 {
    var b[8];
    store64(&b, w);
    var r: f64 = load64(&b);
    return r;
}

# 1 when the binary64 bit patterns a and b are equal, or both NaN.
fn crt_same64(a, b): i64 {
    if (a == b) { return 1; }
    var na = a & 0x7FFFFFFFFFFFFFFF;
    var nb = b & 0x7FFFFFFFFFFFFFFF;
    if (na > 0x7FF0000000000000 && nb > 0x7FF0000000000000) { return 1; }
    return 0;
}

# 1 when the binary32 result word a is b (its high 32 bits clear), or both are NaN.
fn crt_same32(a, b): i64 {
    if (a == b) { return 1; }
    if ((a >> 32) != 0) { return 0; }
    if ((a & 0x7FFFFFFF) > 0x7F800000 && (b & 0x7FFFFFFF) > 0x7F800000) { return 1; }
    return 0;
}

# One assertion named name; on a failure, the argument and the two words on stdout.
fn crt_check(ok, name, x, got, want): i64 {
    assert(ok, name);
    if (ok != 1) {
        print("    x ", 6);
        fmt_hex0x(x);
        print(" got ", 5);
        fmt_hex0x(got);
        print(" want ", 6);
        fmt_hex0x(want);
        println("");
    }
    return 0;
}

# The name of function id fid (binary32: fid + 100), for the assertion messages.
fn crt_name(fid): i64 {
    var b = fid % 100;
    if (b == 0) { return "exp"; }
    if (b == 2) { return "expm1"; }
    if (b == 3) { return "ln"; }
    if (b == 4) { return "log10"; }
    if (b == 5) { return "pow"; }
    if (b == 6) { return "sin"; }
    if (b == 7) { return "cos"; }
    if (b == 8) { return "atan2"; }
    if (b == 9) { return "acos"; }
    if (b == 10) { return "sincos"; }
    if (b == 11) { return "tan"; }
    if (b == 12) { return "hypot"; }
    if (b == 13) { return "asin"; }
    if (b == 14) { return "atan"; }
    if (b == 40) { return "tanh"; }
    if (b == 41) { return "log1p"; }
    return "log2";
}

# hypot by impetus's slow path alone: `_gcr_im_hypot`'s specials, ordering and exact scaling, then its fixed-point
# decision (`_gcr_im_hypot_slow`) from a candidate within an ulp, as when phase 1 cannot decide.
fn crt_hypot_slow(x: f64, y: f64): f64 {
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

# Binary64 function fid at the bit patterns x (and y), called by name in the untyped style: (sin's or the result's
# bits, cos's bits for sincos).
fn crt_call64(fid, x, y): (i64, i64) {
    if (fid == 0) { var r0 = ganita_f64_exp_cr(x); return (r0, 0); }
    if (fid == 2) { var r2 = ganita_f64_expm1_cr(x); return (r2, 0); }
    if (fid == 3) { var r3 = ganita_f64_ln_cr(x); return (r3, 0); }
    if (fid == 4) { var r4 = ganita_f64_log10_cr(x); return (r4, 0); }
    if (fid == 5) { var r5 = ganita_f64_pow_cr(x, y); return (r5, 0); }
    if (fid == 6) { var r6 = ganita_f64_sin_cr(x); return (r6, 0); }
    if (fid == 7) { var r7 = ganita_f64_cos_cr(x); return (r7, 0); }
    if (fid == 8) { var r8 = ganita_f64_atan2_cr(x, y); return (r8, 0); }
    if (fid == 9) { var r9 = ganita_f64_acos_cr(x); return (r9, 0); }
    if (fid == 10) {
        var s, c = ganita_f64_sincos_cr(x);
        return (s, c);
    }
    if (fid == 11) { var r11 = ganita_f64_tan_cr(x); return (r11, 0); }
    if (fid == 12) { var r12 = ganita_f64_hypot_cr(x, y); return (r12, 0); }
    if (fid == 13) { var r13 = ganita_f64_asin_cr(x); return (r13, 0); }
    if (fid == 14) { var r14 = ganita_f64_atan_cr(x); return (r14, 0); }
    if (fid == 40) { var r40 = ganita_f64_tanh_cr(x); return (r40, 0); }
    if (fid == 41) { var r41 = ganita_f64_log1p_cr(x); return (r41, 0); }
    var r42 = ganita_f64_log2_cr(x);
    return (r42, 0);
}

# Binary64 function fid by its accurate path alone (hypot: impetus's slow path): (result bits, cos's for sincos).
fn crt_acc64(fid, x, y): (i64, i64) {
    if (fid == 0) { var a0 = _gcr_cr_exp_acc(x); return (a0, 0); }
    if (fid == 2) { var a2 = _gcr_cr_expm1_acc(x); return (a2, 0); }
    if (fid == 3) { var a3 = _gcr_cr_ln_acc(x); return (a3, 0); }
    if (fid == 4) { var a4 = _gcr_cr_log10_acc(x); return (a4, 0); }
    if (fid == 5) { var a5 = _gcr_cr_pow_acc(x, y); return (a5, 0); }
    if (fid == 6) { var a6 = _gcr_cr_sin_acc(x); return (a6, 0); }
    if (fid == 7) { var a7 = _gcr_cr_cos_acc(x); return (a7, 0); }
    if (fid == 8) { var a8 = _gcr_cr_atan2_acc(x, y); return (a8, 0); }
    if (fid == 9) { var a9 = _gcr_cr_acos_acc(x); return (a9, 0); }
    if (fid == 10) {
        var s, c = _gcr_cr_sincos_acc(x);
        return (s, c);
    }
    if (fid == 11) { var a11 = _gcr_cr_tan_acc(x); return (a11, 0); }
    if (fid == 12) { var a12 = crt_hypot_slow(x, y); return (a12, 0); }
    if (fid == 13) { var a13 = _gcr_cr_asin_acc(x); return (a13, 0); }
    if (fid == 14) {
        var one = 0x3FF0000000000000;
        var a14 = _gcr_cr_atan2_acc(x, one);
        return (a14, 0);
    }
    if (fid == 40) { var a40 = _gcr_cr_tanh_acc(x); return (a40, 0); }
    if (fid == 41) { var a41 = _gcr_cr_log1p_acc(x); return (a41, 0); }
    var a42 = _gcr_cr_log2_acc(x);
    return (a42, 0);
}

# Binary64 function fid by its fast path: (1 if its rounding test passed, result bits, cos's for sincos); hypot:
# (1 if impetus's phase 1 decided, the result, 0).
fn crt_fast64(fid, x, y): (i64, i64, i64) {
    if (fid == 0) {
        var f0, o0 = _gcr_cr_exp_fast(x);
        return (o0, f0, 0);
    }
    if (fid == 2) {
        var f2, o2 = _gcr_cr_expm1_fast(x);
        return (o2, f2, 0);
    }
    if (fid == 3) {
        var f3, o3 = _gcr_cr_ln_fast(x);
        return (o3, f3, 0);
    }
    if (fid == 4) {
        var f4, o4 = _gcr_cr_log10_fast(x);
        return (o4, f4, 0);
    }
    if (fid == 5) {
        var f5, o5 = _gcr_cr_pow_fast(x, y);
        return (o5, f5, 0);
    }
    if (fid == 6) {
        var f6, o6 = _gcr_cr_sin_fast(x);
        return (o6, f6, 0);
    }
    if (fid == 7) {
        var f7, o7 = _gcr_cr_cos_fast(x);
        return (o7, f7, 0);
    }
    if (fid == 8) {
        var f8, o8 = _gcr_cr_atan2_fast(x, y);
        return (o8, f8, 0);
    }
    if (fid == 9) {
        var f9, o9 = _gcr_cr_acos_fast(x);
        return (o9, f9, 0);
    }
    if (fid == 10) {
        var fs, fc, o10 = _gcr_cr_sincos_fast(x);
        return (o10, fs, fc);
    }
    if (fid == 11) {
        var f11, o11 = _gcr_cr_tan_fast(x);
        return (o11, f11, 0);
    }
    if (fid == 12) {
        var before = _gcr_im_hypot_slow_calls;
        var h = ganita_f64_hypot_cr(x, y);
        var o12 = 0;
        if (_gcr_im_hypot_slow_calls == before) { o12 = 1; }
        return (o12, h, 0);
    }
    if (fid == 13) {
        var f13, o13 = _gcr_cr_asin_fast(x);
        return (o13, f13, 0);
    }
    if (fid == 14) {
        var one = 0x3FF0000000000000;
        var f14, o14 = _gcr_cr_atan2_fast(x, one);
        return (o14, f14, 0);
    }
    if (fid == 40) {
        var f40, o40 = _gcr_cr_tanh_fast(x);
        return (o40, f40, 0);
    }
    if (fid == 41) {
        var f41, o41 = _gcr_cr_log1p_fast(x);
        return (o41, f41, 0);
    }
    var f42, o42 = _gcr_cr_log2_fast(x);
    return (o42, f42, 0);
}

# Runs the n rows of binary64 function fid's table tab ((x, want), or (x, y, want) for pow, atan2 and hypot, or
# (x, sin, cos)): the public function, its accurate path alone, and its fast path where its rounding test passes. Its
# last nd rows must fail the fast path's test, so the public function's result there is its accurate path's.
fn crt_rows64(fid, tab, n, nd): i64 {
    var two = 0;
    if (fid == 5 || fid == 8 || fid == 12) { two = 1; }
    var stride = 16;
    if (two == 1 || fid == 10) { stride = 24; }
    var name = crt_name(fid);
    var i = 0;
    while (i < n) {
        var at = tab + stride * i;
        var x = load64(at);
        var y = 0;
        var w = load64(at + 8);
        var w2 = 0;
        if (two == 1) {
            y = load64(at + 8);
            w = load64(at + 16);
        }
        if (fid == 10) { w2 = load64(at + 16); }
        var g, g2 = crt_call64(fid, x, y);
        crt_check(crt_same64(g, w), name, x, g, w);
        var a, a2 = crt_acc64(fid, x, y);
        crt_check(crt_same64(a, w), name, x, a, w);
        var ok, f, f2 = crt_fast64(fid, x, y);
        if (ok == 1) { crt_check(crt_same64(f, w), name, x, f, w); }
        if (i >= n - nd) { crt_check(ok == 0, name, x, ok, 0); }
        if (fid == 10) {
            crt_check(crt_same64(g2, w2), name, x, g2, w2);
            crt_check(crt_same64(a2, w2), name, x, a2, w2);
            if (ok == 1) { crt_check(crt_same64(f2, w2), name, x, f2, w2); }
        }
        i = i + 1;
    }
    return 0;
}

# Binary32 function fid (binary64 id + 100) at the bit patterns x (and y), called by name: (the result's bits, cos's
# for sincos).
fn crt_call32(fid, x, y): (i64, i64) {
    if (fid == 100) { return (ganita_f32_exp_cr(x), 0); }
    if (fid == 102) { return (ganita_f32_expm1_cr(x), 0); }
    if (fid == 103) { return (ganita_f32_ln_cr(x), 0); }
    if (fid == 104) { return (ganita_f32_log10_cr(x), 0); }
    if (fid == 105) { return (ganita_f32_pow_cr(x, y), 0); }
    if (fid == 106) { return (ganita_f32_sin_cr(x), 0); }
    if (fid == 107) { return (ganita_f32_cos_cr(x), 0); }
    if (fid == 108) { return (ganita_f32_atan2_cr(x, y), 0); }
    if (fid == 109) { return (ganita_f32_acos_cr(x), 0); }
    if (fid == 110) {
        var s, c = ganita_f32_sincos_cr(x);
        return (s, c);
    }
    if (fid == 111) { return (ganita_f32_tan_cr(x), 0); }
    if (fid == 112) { return (ganita_f32_hypot_cr(x, y), 0); }
    if (fid == 113) { return (ganita_f32_asin_cr(x), 0); }
    if (fid == 114) { return (ganita_f32_atan_cr(x), 0); }
    if (fid == 140) { return (ganita_f32_tanh_cr(x), 0); }
    if (fid == 141) { return (ganita_f32_log1p_cr(x), 0); }
    return (ganita_f32_log2_cr(x), 0);
}

# Runs the n rows of binary32 function fid's table tab (binary32 bit patterns, as crt_rows64's layout). tanh's rows
# run through ganita_f32_tanh_fast too, which is correctly rounded at every binary32 argument as well.
fn crt_rows32(fid, tab, n): i64 {
    var two = 0;
    if (fid == 105 || fid == 108 || fid == 112) { two = 1; }
    var stride = 16;
    if (two == 1 || fid == 110) { stride = 24; }
    var name = crt_name(fid);
    var i = 0;
    while (i < n) {
        var at = tab + stride * i;
        var x = load64(at);
        var y = 0;
        var w = load64(at + 8);
        if (two == 1) {
            y = load64(at + 8);
            w = load64(at + 16);
        }
        var g, g2 = crt_call32(fid, x, y);
        crt_check(crt_same32(g, w), name, x, g, w);
        if (fid == 140) {
            var tf = ganita_f32_tanh_fast(x);
            crt_check(crt_same32(tf, w), "tanh_fast, binary32", x, tf, w);
        }
        if (fid == 110) {
            var w2 = load64(at + 16);
            crt_check(crt_same32(g2, w2), name, x, g2, w2);
        }
        i = i + 1;
    }
    return 0;
}

# The binary32 tie-break of function id fid at the binary64 arguments a (and b) and the binary32 midpoint y: the sign
# of f − y it decides (pow's on magnitudes, as ganita_f32_pow_cr calls it).
fn crt_side(fid, a, b, y): i64 {
    if (fid == 3) { return _gcr_ln_side(a, y); }
    if (fid == 41) { return _gcr_log1p_side(a, y); }
    if (fid == 6) { return _gcr_sin_side(a, y); }
    if (fid == 7) { return _gcr_sc_side(a & 0x7FFFFFFFFFFFFFFF, 1, y); }
    if (fid == 9) { return _gcr_acos_side(a, y); }
    if (fid == 13) { return _gcr_asin_side(a, y); }
    if (fid == 14) {
        var one = 0x3FF0000000000000;
        return _gcr_atan2_side(a, one, y);
    }
    if (fid == 4) { return _gcr_log10_side(a, y); }
    if (fid == 11) { return _gcr_tan_side(a, y); }
    if (fid == 5) { return _gcr_pow_side(a, b, y); }
    if (fid == 8) { return _gcr_atan2_side(a, b, y); }
    return _gcr_hypotf_side(a, b, y);
}

# Runs the n rows (id, a, b, y, side) of the tie-break table tab: each side function must return MPFR's sign.
fn crt_sides(tab, n): i64 {
    var i = 0;
    while (i < n) {
        var at = tab + 40 * i;
        var got = crt_side(load64(at), load64(at + 8), load64(at + 16), load64(at + 24));
        var want = load64(at + 32);
        crt_check(got == want, crt_name(load64(at)), load64(at + 8), got, want);
        i = i + 1;
    }
    return 0;
}

# Runs the n rows (x, bits) of ganita_f64_tanh_fast's table tab: its bits exactly, and -x gives -bits (odd).
fn crt_tanh_fast(tab, n): i64 {
    var i = 0;
    while (i < n) {
        var x = load64(tab + 16 * i);
        var w = load64(tab + 16 * i + 8);
        var g = ganita_f64_tanh_fast(x);
        crt_check(g == w, "tanh_fast", x, g, w);
        var gn = ganita_f64_tanh_fast(x ^ 0x8000000000000000);
        crt_check(gn == (w ^ 0x8000000000000000), "tanh_fast, odd", x, gn, w ^ 0x8000000000000000);
        i = i + 1;
    }
    return 0;
}

# hypot's NaN arguments, bit for bit (1.3.1): two NaNs give x's NaN, quieted (sign and payload kept); one NaN gives
# that NaN, quieted, unless it is a quiet one and the other argument infinite (+inf; 1.6.0: beside a signalling one
# too before, IEEE 754-2019 9.2.1). impetus's x + y leaves a NaN pair to the target
# (x86_64 returns the first NaN, aarch64 a signalling one), so these rows tell the targets apart where crt_same64,
# blind to which NaN, would not. Expected bits: that rule (src/crmath_api.cyr), by hand.
fn crt_hypot_nans(): i64 {
    var qa = 0x7FF8000000000AAA;
    var qb = 0xFFF8000000000123;
    var sa = 0x7FF0000000000BBB;
    var sb = 0xFFF4000000000DDD;
    var one = 0x3FF0000000000000;
    var inf = 0x7FF0000000000000;
    var ninf = 0xFFF0000000000000;
    assert_eq(ganita_f64_hypot_cr(qa, sa), 0x7FF8000000000AAA, "hypot NaN: (qNaN, sNaN)");
    assert_eq(ganita_f64_hypot_cr(qa, sb), 0x7FF8000000000AAA, "hypot NaN: (qNaN, -sNaN)");
    assert_eq(ganita_f64_hypot_cr(qb, sa), 0xFFF8000000000123, "hypot NaN: (-qNaN, sNaN)");
    assert_eq(ganita_f64_hypot_cr(sa, qa), 0x7FF8000000000BBB, "hypot NaN: (sNaN, qNaN)");
    assert_eq(ganita_f64_hypot_cr(sb, sa), 0xFFFC000000000DDD, "hypot NaN: (-sNaN, sNaN)");
    assert_eq(ganita_f64_hypot_cr(qb, qa), 0xFFF8000000000123, "hypot NaN: (-qNaN, qNaN)");
    assert_eq(ganita_f64_hypot_cr(one, sa), 0x7FF8000000000BBB, "hypot NaN: (1, sNaN)");
    assert_eq(ganita_f64_hypot_cr(sb, one), 0xFFFC000000000DDD, "hypot NaN: (-sNaN, 1)");
    assert_eq(ganita_f64_hypot_cr(inf, sa), 0x7FF8000000000BBB, "hypot NaN: (inf, sNaN)");
    assert_eq(ganita_f64_hypot_cr(sb, ninf), 0xFFFC000000000DDD, "hypot NaN: (-sNaN, -inf)");
    assert_eq(ganita_f64_hypot_cr(inf, qa), 0x7FF0000000000000, "hypot NaN: (inf, qNaN)");
    assert_eq(ganita_f64_hypot_cr(qb, ninf), 0x7FF0000000000000, "hypot NaN: (-qNaN, -inf)");
    var qf = 0x7FC00AAA;
    var sf = 0x7F800BBB;
    assert_eq(ganita_f32_hypot_cr(qf, sf), 0x7FC00AAA, "hypotf NaN: (qNaN, sNaN)");
    assert_eq(ganita_f32_hypot_cr(sf, qf), 0x7FC00BBB, "hypotf NaN: (sNaN, qNaN)");
    var inff = 0x7F800000;
    assert_eq(ganita_f32_hypot_cr(inff, sf), 0x7FC00BBB, "hypotf NaN: (inf, sNaN)");
    assert_eq(ganita_f32_hypot_cr(sf, inff), 0x7FC00BBB, "hypotf NaN: (sNaN, inf)");
    assert_eq(ganita_f32_hypot_cr(qf, inff), 0x7F800000, "hypotf NaN: (qNaN, inf)");
    return 0;
}
"""

TAIL = r"""
crt_typed();
crt_hypot_nans();

var crt_status = assert_summary();
syscall(SYS_EXIT, crt_status);
"""


def typed_section():
    """crt_typed: every function called with typed arguments (x: f64, or x: f32 from a bit pattern), its result
    bound to a typed f64 and used in arithmetic (doubled, exactly), against MPFR."""
    def lit(v):
        return repr(v)
    lines = ["# Every function called with typed arguments, its binary64 result bound to a typed f64 and doubled",
             "# (exact here), its binary32 result as bits: the typed calling convention, against MPFR.",
             "fn crt_typed(): i64 {"]
    a1 = {"exp": 0.75, "expm1": -0.375, "ln": 2.5, "log1p": 0.625, "log2": 3.25, "log10": 0.875, "sin": 1.25,
          "cos": 1.25, "tan": 1.125, "acos": 0.75, "asin": 0.625, "atan": 2.75, "tanh": 0.4375}
    for name, x in a1.items():
        w = bits(2 * REF64[name](x))
        lines += [f"    var t_{name}: f64 = {lit(x)};",
                  f"    var r_{name}: f64 = ganita_f64_{name}_cr(t_{name});",
                  f"    var d_{name}: f64 = r_{name} * 2.0;",
                  f"    assert_eq(load64(&d_{name}), 0x{w:016X}, \"typed {name}\");"]
    for name, x, y in (("atan2", 0.75, -1.25), ("hypot", 0.75, 1.25), ("pow", 1.25, 0.75)):
        w = bits(2 * REF64[name](x, y))
        lines += [f"    var t_{name}: f64 = {lit(x)};",
                  f"    var u_{name}: f64 = {lit(y)};",
                  f"    var r_{name}: f64 = ganita_f64_{name}_cr(t_{name}, u_{name});",
                  f"    var d_{name}: f64 = r_{name} * 2.0;",
                  f"    assert_eq(load64(&d_{name}), 0x{w:016X}, \"typed {name}\");"]
    ws, wc = bits(2 * M.sin(1.25)), bits(2 * M.cos(1.25))
    lines += ["    var t_sc: f64 = 1.25;",
              "    var s_sc, c_sc = ganita_f64_sincos_cr(t_sc);",
              "    var s2: f64 = crt_f(s_sc);",
              "    var c2: f64 = crt_f(c_sc);",
              "    var ds: f64 = s2 * 2.0;",
              "    var dc: f64 = c2 * 2.0;",
              f"    assert_eq(load64(&ds), 0x{ws:016X}, \"typed sincos (sin)\");",
              f"    assert_eq(load64(&dc), 0x{wc:016X}, \"typed sincos (cos)\");"]
    for name, x in a1.items():
        xb = f32_bits(f32(x))
        w = f32_bits(REF32[name](f32(x)))
        lines += [f"    var b_{name} = 0x{xb:08X};",
                  f"    var f_{name}: f32 = b_{name};",
                  f"    assert_eq(ganita_f32_{name}_cr(f_{name}), 0x{w:08X}, \"typed {name}, binary32\");"]
    for name, x, y in (("atan2", 0.75, -1.25), ("hypot", 0.75, 1.25), ("pow", 1.25, 0.75)):
        w = f32_bits(REF32[name](x, y))
        lines += [f"    var b_{name} = 0x{f32_bits(x):08X};",
                  f"    var c_{name} = 0x{f32_bits(y):08X};",
                  f"    var f_{name}: f32 = b_{name};",
                  f"    var g_{name}: f32 = c_{name};",
                  f"    assert_eq(ganita_f32_{name}_cr(f_{name}, g_{name}), 0x{w:08X}, \"typed {name}, binary32\");"]
    lines += ["    var f_sc: f32 = 1.25;",
              "    var s3, c3 = ganita_f32_sincos_cr(f_sc);",
              f"    assert_eq(s3, 0x{f32_bits(M.sinf(1.25)):08X}, \"typed sincos (sin), binary32\");",
              f"    assert_eq(c3, 0x{f32_bits(M.cosf(1.25)):08X}, \"typed sincos (cos), binary32\");"]
    # A typed f64 given to a binary32 function is narrowed (round to nearest, ties to even, as f32_from rounds):
    # 1 + 2^-24 is a tie (to 1, ln 1 = 0), one ulp above it rounds up. A typed f32 given to a binary64 function
    # must be widened with f32_to first (it is not converted on the way in).
    tie, up = fb(0x3FF0000010000000), fb(0x3FF0000010000001)
    lines += [f"    assert_eq(ganita_f32_ln_cr(crt_f(0x{bits(tie):016X})), 0x{f32_bits(M.logf(f32(tie))):08X}, "
              "\"typed f64 narrowed: a tie\");",
              f"    assert_eq(ganita_f32_ln_cr(crt_f(0x{bits(up):016X})), 0x{f32_bits(M.logf(f32(up))):08X}, "
              "\"typed f64 narrowed: up\");",
              "    var t_w: f32 = 0.75;",
              f"    assert_eq(ganita_f64_exp_cr(f32_to(t_w)), 0x{bits(M.exp(0.75)):016X}, \"typed f32, widened\");",
              "    return 0;", "}"]
    return "\n".join(lines)


def main():
    tables, calls, counts = generate()
    text = HEAD.replace("MPFR_VERSION", M.VERSION) + "\n" + typed_section() + "\n\n" + "\n\n".join(tables) + \
        "\n\n" + "\n".join(calls) + "\n" + TAIL
    for no, ln in enumerate(text.split("\n"), 1):
        assert len(ln) <= 120, f"tests/crmath.tcyr:{no} is {len(ln)} columns"
    # Mind the size: `cyrius test` warns (and the gate fails) past 128 KiB (131,072 bytes) of static data in one test
    # binary: the globals, these tables (about 73 KB) and the stdlib's, not the string literals. At 1.3.1 that is
    # 130,768 bytes (the .bss of `cyrius build tests/crmath.tcyr`), so about 300 bytes, 18 rows, remain.
    if CHECK:
        # The header names the MPFR that wrote the file, which need not be this machine's (CI's runner has its own):
        # compare without it. The rows do not depend on it, since MPFR rounds correctly in every 4.x.
        old = OUT.read_text() if OUT.exists() else ""
        ver = re.compile(r"^(# GENERATED by scripts/oracle/gen_crmath_tests\.py) \(MPFR [^)\n]*\)", re.M)
        if ver.sub(r"\1", old, count=1) != ver.sub(r"\1", text, count=1):
            print("gen_crmath_tests: tests/crmath.tcyr stale (regenerate: python3 -I -B "
                  "scripts/oracle/gen_crmath_tests.py .)")
            return 1
        print(f"gen_crmath_tests: ok (MPFR {M.VERSION})")
        return 0
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}: {text.count(chr(10))} lines; rows: " +
          ", ".join(f"{k} {v}" for k, v in counts.items()) + f"; {sum(counts.values())} in all")
    return 0


if __name__ == "__main__":
    sys.exit(main())

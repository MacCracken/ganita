"""Correctly rounded binary64 and binary32 results from the system MPFR library, for ganita's correctly rounded tier
(src/crmath_api.cyr).

    python3 -I -B scripts/oracle/mpfr_ref.py        # the self-checks

- **binary64**: MPFR at 53 bits with binary64's exponent range (emin = -1073, emax = 1024) and `mpfr_subnormalize`,
  so subnormal results, overflow to infinity and exact ties round exactly as IEEE round-to-nearest-even does. A
  decimal reference at fixed precision can't do that: it misjudges exact ties.
- **binary32**: the same at 24 bits with binary32's range (emin = -148, emax = 128), for the `ganita_f32_*_cr` tier.

sharira 2.1.1's scripts/oracle/mpfr_ref.py (jantu's, mastishk's, rasayan's, ushma's and kimiya's before it), with the
seventeen functions of ganita's tier: exp, expm1, ln, log1p, log2, log10, sin, cos, tan, acos, asin, atan, atan2,
hypot, pow, tanh and sincos. No Python package is needed: MPFR (libmpfr.so.6, MPFR 4.x) is called through ctypes.
Stdlib only.
"""
import ctypes
import ctypes.util
import math
import struct
import sys

_lib = ctypes.util.find_library("mpfr") or "libmpfr.so.6"
_m = ctypes.CDLL(_lib)

# mpfr_t on LP64: _mpfr_prec (long), _mpfr_sign (int, padded), _mpfr_exp (long), _mpfr_d (limb *).
_MPFR_T = ctypes.c_byte * 32
_RNDN = 0
_P = ctypes.c_void_p

_m.mpfr_get_version.restype = ctypes.c_char_p
_m.mpfr_set_emin.argtypes = [ctypes.c_long]
_m.mpfr_set_emax.argtypes = [ctypes.c_long]
_m.mpfr_init2.argtypes = [_P, ctypes.c_long]
_m.mpfr_set_prec.argtypes = [_P, ctypes.c_long]
_m.mpfr_set_d.argtypes = [_P, ctypes.c_double, ctypes.c_int]
_m.mpfr_get_d.argtypes = [_P, ctypes.c_int]
_m.mpfr_get_d.restype = ctypes.c_double
_m.mpfr_subnormalize.argtypes = [_P, ctypes.c_int, ctypes.c_int]
_m.mpfr_cmp_d.argtypes = [_P, ctypes.c_double]

_UNARY = ("exp", "expm1", "log", "log1p", "log2", "log10", "sin", "cos", "tan", "acos", "asin", "atan", "tanh")
_BINARY = ("pow", "atan2", "hypot")
for _name in _UNARY:
    getattr(_m, "mpfr_" + _name).argtypes = [_P, _P, ctypes.c_int]
for _name in _BINARY:
    getattr(_m, "mpfr_" + _name).argtypes = [_P, _P, _P, ctypes.c_int]

# Inputs are held at 53 bits (a binary32 input is exact there too); the result's precision is the format's.
_a = _MPFR_T()
_b = _MPFR_T()
_r = _MPFR_T()
for _v in (_a, _b, _r):
    _m.mpfr_init2(ctypes.byref(_v), 53)

# (precision, emin, emax) of each format.
_F64 = (53, -1073, 1024)
_F32 = (24, -148, 128)

VERSION = _m.mpfr_get_version().decode()


def bits(x):
    return struct.unpack("<Q", struct.pack("<d", x))[0]


def from_bits(b):
    return struct.unpack("<d", struct.pack("<Q", b & 0xFFFFFFFFFFFFFFFF))[0]


def f32(x):
    """x rounded to binary32, nearest even (the value as a Python float: binary32 values are exact in binary64)."""
    try:
        return struct.unpack("<f", struct.pack("<f", x))[0]
    except OverflowError:
        return math.copysign(math.inf, x)


def f32_bits(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def from_bits32(b):
    return struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0]


def _call(fmt, name, args):
    prec, emin, emax = fmt
    _m.mpfr_set_emin(_F64[1])
    _m.mpfr_set_emax(_F64[2])
    _m.mpfr_set_d(ctypes.byref(_a), args[0], _RNDN)
    if len(args) == 2:
        _m.mpfr_set_d(ctypes.byref(_b), args[1], _RNDN)
    _m.mpfr_set_emin(emin)
    _m.mpfr_set_emax(emax)
    _m.mpfr_set_prec(ctypes.byref(_r), prec)
    if len(args) == 2:
        t = getattr(_m, "mpfr_" + name)(ctypes.byref(_r), ctypes.byref(_a), ctypes.byref(_b), _RNDN)
    else:
        t = getattr(_m, "mpfr_" + name)(ctypes.byref(_r), ctypes.byref(_a), _RNDN)
    t = _m.mpfr_subnormalize(ctypes.byref(_r), t, _RNDN)
    out = _m.mpfr_get_d(ctypes.byref(_r), _RNDN)
    _m.mpfr_set_emin(_F64[1])
    _m.mpfr_set_emax(_F64[2])
    return out


def exp(x): return _call(_F64, "exp", (x,))
def expm1(x): return _call(_F64, "expm1", (x,))
def log(x): return _call(_F64, "log", (x,))
def log1p(x): return _call(_F64, "log1p", (x,))
def log2(x): return _call(_F64, "log2", (x,))
def log10(x): return _call(_F64, "log10", (x,))
def sin(x): return _call(_F64, "sin", (x,))
def cos(x): return _call(_F64, "cos", (x,))
def tan(x): return _call(_F64, "tan", (x,))
def acos(x): return _call(_F64, "acos", (x,))
def asin(x): return _call(_F64, "asin", (x,))
def atan(x): return _call(_F64, "atan", (x,))
def tanh(x): return _call(_F64, "tanh", (x,))
def atan2(y, x): return _call(_F64, "atan2", (y, x))


def is_snan(x):
    """x is a signalling binary64 NaN (Python keeps a NaN's bits)."""
    b = bits(x)
    return b & 0x7FF8000000000000 == 0x7FF0000000000000 and b & 0x0007FFFFFFFFFFFF != 0


def pow(x, y):
    """x^y with IEEE 754-2019 §9.2.1's NaN rule: pow(x, ±0) = 1 and pow(+1, y) = 1 hold for a quiet NaN only. MPFR has
    one NaN, a quiet one, so a signalling operand is settled here: a NaN, whatever the other operand."""
    if is_snan(x) or is_snan(y):
        return math.nan
    return _call(_F64, "pow", (x, y))


def hypot(x, y):
    """√(x² + y²) with the same rule: +∞ for an infinite operand holds beside a quiet NaN only."""
    if is_snan(x) or is_snan(y):
        return math.nan
    return _call(_F64, "hypot", (x, y))


def _need32(*xs):
    for x in xs:
        if x == x and f32(x) != x:
            raise ValueError(f"{x!r} is not a binary32 value")


# binary32: the arguments must already be binary32 values.
def expf(x): _need32(x); return _call(_F32, "exp", (x,))
def expm1f(x): _need32(x); return _call(_F32, "expm1", (x,))
def logf(x): _need32(x); return _call(_F32, "log", (x,))
def log1pf(x): _need32(x); return _call(_F32, "log1p", (x,))
def log2f(x): _need32(x); return _call(_F32, "log2", (x,))
def log10f(x): _need32(x); return _call(_F32, "log10", (x,))
def sinf(x): _need32(x); return _call(_F32, "sin", (x,))
def cosf(x): _need32(x); return _call(_F32, "cos", (x,))
def tanf(x): _need32(x); return _call(_F32, "tan", (x,))
def acosf(x): _need32(x); return _call(_F32, "acos", (x,))
def asinf(x): _need32(x); return _call(_F32, "asin", (x,))
def atanf(x): _need32(x); return _call(_F32, "atan", (x,))
def tanhf(x): _need32(x); return _call(_F32, "tanh", (x,))
def atan2f(y, x): _need32(y, x); return _call(_F32, "atan2", (y, x))
def hypotf(x, y): _need32(x, y); return _call(_F32, "hypot", (x, y))
def powf(x, y): _need32(x, y); return _call(_F32, "pow", (x, y))


def side(name, args, y):
    """The sign (−1, 0 or 1) of f(args) − y, f the MPFR function `name`, from f at 400 bits in a wide exponent range:
    exact when f(args) is y or is at least 2^-400 (relative) away from it, which holds at every argument used here
    (transcendental values, or exact ones). What a binary32 tie-break must return at a midpoint y."""
    _m.mpfr_set_emin(-100000)
    _m.mpfr_set_emax(100000)
    _m.mpfr_set_d(ctypes.byref(_a), args[0], _RNDN)
    if len(args) == 2:
        _m.mpfr_set_d(ctypes.byref(_b), args[1], _RNDN)
    _m.mpfr_set_prec(ctypes.byref(_r), 400)
    if len(args) == 2:
        getattr(_m, "mpfr_" + name)(ctypes.byref(_r), ctypes.byref(_a), ctypes.byref(_b), _RNDN)
    else:
        getattr(_m, "mpfr_" + name)(ctypes.byref(_r), ctypes.byref(_a), _RNDN)
    c = _m.mpfr_cmp_d(ctypes.byref(_r), y)
    _m.mpfr_set_emin(_F64[1])
    _m.mpfr_set_emax(_F64[2])
    return (c > 0) - (c < 0)


# The binary64 and binary32 references by ganita's function names (`ganita_f64_<name>_cr`, `ganita_f32_<name>_cr`).
F64 = {"exp": exp, "expm1": expm1, "ln": log, "log1p": log1p, "log2": log2, "log10": log10, "sin": sin, "cos": cos,
       "tan": tan, "acos": acos, "asin": asin, "atan": atan, "tanh": tanh, "atan2": atan2, "hypot": hypot, "pow": pow}
F32 = {"exp": expf, "expm1": expm1f, "ln": logf, "log1p": log1pf, "log2": log2f, "log10": log10f, "sin": sinf,
       "cos": cosf, "tan": tanf, "acos": acosf, "asin": asinf, "atan": atanf, "tanh": tanhf, "atan2": atan2f,
       "hypot": hypotf, "pow": powf}


def self_checks():
    # Exact ties, rounded to even (glibc 2.44's pow returns 121 here: kimiya port-parity.md §8).
    assert bits(pow(3 * 2.0 ** -215, 5)) == 122
    assert pow(0.5, 1075) == 0.0 and bits(pow(0.5, 1074)) == 1
    # Subnormal and overflow ends of exp.
    assert bits(exp(-745.1332191019411)) == 1 and exp(-745.2) == 0.0
    assert exp(709.78) < math.inf and exp(709.8) == math.inf
    # Specials (C99 Annex F, as glibc's).
    assert bits(log(1.0)) == 0 and math.isnan(log(-1.0)) and log(0.0) == -math.inf and log(math.inf) == math.inf
    assert exp(-math.inf) == 0.0 and bits(exp(-0.0)) == bits(1.0) and math.isnan(exp(math.nan))
    assert pow(-1.0, math.inf) == 1.0 and pow(math.nan, 0.0) == 1.0 and pow(1.0, math.nan) == 1.0
    assert math.isnan(pow(from_bits(0x7FF0000000000001), 0.0)) and math.isnan(pow(1.0, from_bits(0xFFF4000000000ABC)))
    assert bits(pow(-0.0, 3.0)) == bits(-0.0) and pow(-0.0, -1.0) == -math.inf and math.isnan(pow(-1.0, 0.5))
    assert pow(-1.0, 1.7976931348623157e308) == 1.0
    assert bits(acos(1.0)) == 0 and acos(-1.0) == math.pi and acos(0.0) == math.pi / 2 and math.isnan(acos(1.5))
    assert asin(1.0) == math.pi / 2 and asin(-1.0) == -math.pi / 2 and bits(asin(-0.0)) == bits(-0.0)
    assert math.isnan(asin(1.5)) and asin(2.0 ** -30) == 2.0 ** -30 and f32_bits(asinf(1.0)) == 0x3FC90FDB
    assert bits(atan2(0.0, 1.0)) == 0 and bits(atan2(-0.0, 1.0)) == bits(-0.0) and atan2(0.0, -1.0) == math.pi
    assert bits(atan(-0.0)) == bits(-0.0) and atan(math.inf) == math.pi / 2 and atan(-math.inf) == -math.pi / 2
    assert atan(1.0) == math.pi / 4 and math.isnan(atan(math.nan)) and atan(2.0 ** -30) == 2.0 ** -30
    assert all(atan(x) == atan2(x, 1.0) for x in (0.1, -0.75, 3.0, 1e300, 5e-324, 2.0 ** -26 * 1.5))
    assert f32_bits(atanf(1.0)) == 0x3F490FDB and f32_bits(atanf(from_bits32(0x3D8D6B23))) == 0x3D8D31C3
    assert bits(sin(0.0)) == 0 and bits(sin(-0.0)) == bits(-0.0) and math.isnan(sin(math.inf))
    assert math.isnan(hypot(math.inf, from_bits(0x7FF0000000000001)))
    assert hypot(math.inf, math.nan) == math.inf and hypot(3.0, 4.0) == 5.0 and bits(hypot(-0.0, 0.0)) == 0
    assert bits(expm1(-0.0)) == bits(-0.0) and expm1(-math.inf) == -1.0 and bits(log1p(-0.0)) == bits(-0.0)
    assert log1p(-1.0) == -math.inf and log2(8.0) == 3.0 and log10(1000.0) == 3.0 and tanh(math.inf) == 1.0
    assert bits(tan(-0.0)) == bits(-0.0) and math.isnan(tan(math.inf)) and bits(tanh(-0.0)) == bits(-0.0)
    # pow(x, 0.5) and hypot(x, 0) agree with the correctly rounded sqrt and abs.
    for x in (3.0, 10.0, 1e-300, 5e-324, 1.7976931348623157e308):
        assert pow(x, 0.5) == math.sqrt(x) and hypot(x, 0.0) == x, x
    # Agrees with glibc where glibc is correctly rounded.
    assert exp(1.0) == math.e and log(10.0) == math.log(10.0) and sin(0.5) == math.sin(0.5)
    # binary32: the format's range and rounding.
    assert f32_bits(expf(0.0)) == 0x3F800000 and f32_bits(expf(1.0)) == 0x402DF854
    assert expf(88.75) == math.inf and expf(-104.0) == 0.0 and f32_bits(expf(f32(-103.9))) == 1
    assert f32_bits(logf(2.0)) == 0x3F317218 and f32_bits(cosf(1.0)) == 0x3F0A5140
    assert f32_bits(sinf(1.0)) == 0x3F576AA4 and f32_bits(acosf(0.0)) == 0x3FC90FDB and acosf(1.0) == 0.0
    assert f32_bits(atan2f(1.0, 1.0)) == 0x3F490FDB and f32_bits(powf(2.0, 10.0)) == 0x44800000
    # atan2 at a binary32 subnormal midpoint: the exact quotient 3·2^-150 rounds toward zero (atan q < q).
    assert f32_bits(atan2f(3 * 2.0 ** -149, 2.0)) == 1
    # hypot at an exact binary32 tie: 388131² + 16777180² = 16781669², a 25-bit odd hypotenuse, rounds to even.
    assert hypotf(388131.0, 16777180.0) == 16781668.0 and hypot(388131.0, 16777180.0) == 16781669.0
    assert f32_bits(hypotf(3 * 2.0 ** -149, 4 * 2.0 ** -149)) == 5
    assert side("log", (2.0,), 0.6931471805599453) == 1 and side("hypot", (3.0, 4.0), 5.0) == 0
    try:
        expf(0.1)
        raise AssertionError("expf accepted a binary64 argument")
    except ValueError:
        pass


if __name__ == "__main__":
    self_checks()
    print(f"mpfr_ref: MPFR {VERSION}: self-checks pass")
    sys.exit(0)

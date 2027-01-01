"""Vendors ganita's correctly rounded (CR) tier into src/crmath_data.cyr and src/crmath.cyr, from verified sibling
code at its git tags (docs/development/issues/archived/2026-11-09-correctly-rounded-exp-sin-cos-hypot.md). Nothing
here is typed by hand: every function, table and constant is copied, with its doc comment, from a tagged sibling
file and renamed.

The sources, all GPL-3.0-only, as ganita is:
- kimiya 2.0.1 src/mathx.cyr and src/mathx_data.cyr: exp, expm1, ln, log10, pow, sin, cos, sincos, atan2 and acos,
  two-phase (Ziv) on MPFR-generated tables (generator: kimiya's scripts/oracle/mathx_tables.py), with the accurate-path
  internals the binary32 tie-break reads. The root of the family.
- pramana 2.0.1 src/crmath_ext.cyr: log1p, tan and log2, written on kimiya's helpers.
- ushma 2.0.0 src/mathx.cyr and src/mathx_data.cyr: tanh (`_us_cr_tanh`, `_us_expm1_dd`, `_us_expm1_td`, TANH_ONE).
- impetus 2.0.0 src/crmath.cyr: hypot only (`_im_cr_hypot` and its closure: a different family, whose slow path forms
  x² + y² exactly in 364-bit fixed point).
- sharira 2.1.1 src/crf32.cyr: the binary32 narrowing and its accurate-path tie-break for exp, ln, sin, cos, sincos,
  acos, atan2 and pow (soorat's method); jantu 2.0.1 src/crf32.cyr: the same for log1p.

After bodh's and sharira's scripts/vendor_crmath.py (pramana's, jantu's and soorat's before them): the dependency
closure of the roots is copied from each sibling's **git tag** (`git show <tag>:<path>`), never a working tree. Every
prefix is renamed to ganita's private `_gcr_` / `_GCR_` (impetus's `_im_cr_` to `_gcr_im_`, a family of its own). Where
a sibling's code reaches a name through its own copy of another sibling's function or table (pramana's `_pmn_km_*`,
ushma's `_us_*`, sharira's `_shar_km_*`, jantu's `_jnt_km_*` and `_jnt_pmn_*`, impetus's TwoSum and TwoProduct), the
script asserts that copy is text-identical to the original after renaming, and keeps one copy. The one asserted
exception is jantu's `_jnt_f32_is_mid`, which sharira's bit-only `_shar_f32_is_mid` replaced (sharira 2.1.1's comment:
the same answer for every y); sharira's is the one kept.

The output order: crmath_data.cyr holds the tables (kimiya's, then ushma's TANH_ONE); crmath.cyr the code, by origin
(kimiya, pramana, ushma, impetus, sharira, jantu), each in its source order, with the section comments (the error
analyses) that precede the vendored items. Usage, from the repo root:

    python3 -I -B scripts/vendor_crmath.py .            # write src/crmath_data.cyr and src/crmath.cyr
    python3 -I -B scripts/vendor_crmath.py . --check    # exit 1 when either differs from what the tags give

Every write also records the two files' sha256 in GENERATED_SHA256 below (this script rewrites those two lines),
and `--check` verifies that record first, and then that ROOTS has every name ganita's own files read, each under its
sibling (1.6.1). So a hand edit of either file fails `--check` everywhere, including
without the sibling checkouts beside this one (CI checks out ganita alone; 1.3.1). There `--check` says the tags
were not re-read and exits 0 once the record matches; with the siblings it also regenerates both files from the
tags and compares them byte for byte. tests/crmath.tcyr and scripts/oracle/cr_verify.py, which need only MPFR,
prove the values. Stdlib only.

From 1.3.2 (roadmap G-14) a data file's untyped one-line scalar, `var NAME = 0x...;`, is written as `const`: none is
written or address-taken, so nothing in the vendored code could tell, and no consumer can overwrite one. The tables
stay `var`s (a const has no storage, and the kernels index the tables through their addresses), and so do code
files' typed scalars (`var _GCR_CR_INVLN2_H: f64 = ...`): a const takes no type annotation.
"""
import hashlib
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else ".")
CHECK = "--check" in sys.argv
REPOS = os.path.dirname(ROOT)

# (repo, tag, code files, data files), in priority order: a name several siblings define is the first one's.
SOURCES = [
    ("kimiya", "2.0.1", ["src/mathx.cyr"], ["src/mathx_data.cyr"]),
    ("pramana", "2.0.1", ["src/crmath_ext.cyr", "src/crmath.cyr"], ["src/crmath_data.cyr"]),
    ("ushma", "2.0.0", ["src/mathx.cyr"], ["src/mathx_data.cyr"]),
    ("impetus", "2.0.0", ["src/crmath.cyr"], ["src/crmath_data.cyr"]),
    ("sharira", "2.1.1", ["src/crf32.cyr", "src/crmath.cyr"], ["src/crmath_data.cyr"]),
    ("jantu", "2.0.1", ["src/crf32.cyr", "src/crmath.cyr"], ["src/crmath_data.cyr"]),
]

# The roots, in ganita's names, each with the sibling whose code it is: every name that ganita's own files read, so
# that a new tag which has lost one is refused here, and no name goes because a sibling no longer needs it itself
# (misplaced_roots holds the list to this).
ROOTS = [
    ("kimiya", [
        "_gcr_cr_exp", "_gcr_cr_exp_fast", "_gcr_cr_exp_acc",
        "_gcr_cr_expm1", "_gcr_cr_expm1_fast", "_gcr_cr_expm1_acc",
        "_gcr_cr_ln", "_gcr_cr_ln_fast", "_gcr_cr_ln_acc",
        "_gcr_cr_log10", "_gcr_cr_log10_fast", "_gcr_cr_log10_acc",
        "_gcr_cr_pow", "_gcr_cr_pow_fast", "_gcr_cr_pow_acc",
        "_gcr_cr_sin", "_gcr_cr_sin_fast", "_gcr_cr_sin_acc",
        "_gcr_cr_cos", "_gcr_cr_cos_fast", "_gcr_cr_cos_acc",
        "_gcr_cr_sincos", "_gcr_cr_sincos_fast", "_gcr_cr_sincos_acc",
        "_gcr_cr_atan2", "_gcr_cr_atan2_fast", "_gcr_cr_atan2_acc",
        "_gcr_cr_acos", "_gcr_cr_acos_fast", "_gcr_cr_acos_acc",
        # the accurate-path internals the binary32 tie-breaks read (src/crmath_api.cyr's too)
        "_gcr_exp_acc_core", "_gcr_ln_acc_td", "_gcr_sc_reduce_acc", "_gcr_sc_acc_td", "_gcr_acos_acc_td",
        "_gcr_atan_acc_td", "_gcr_frexp", "_gcr_cr_pow2", "_gcr_pow_exact", "_gcr_two_sum", "_gcr_two_prod",
        "_gcr_fast_two_sum", "_gcr_td_add", "_gcr_td_add_d", "_gcr_td_mul", "_gcr_td_mul_d", "_gcr_td_div",
        "_gcr_rn3",
        # what src/crmath_wide.cyr gives public names to beside those (1.6.1), and what its guards read
        "_gcr_ro_sum", "_gcr_td_norm", "_gcr_td_sqrt", "_gcr_ln_core", "_gcr_ln_special", "_gcr_exp_core",
        "_gcr_sc_eval", "_gcr_ph_reduce", "_gcr_nan", "_GCR_INF", "_GCR_CR_EXP_OVF", "_GCR_CR_EXP_UNF",
        "_GCR_CR_SC_INVPIO2", "_GCR_CR_SC_P1", "_GCR_CR_SC_P2", "_GCR_CR_SC_P3",
        # asin's and its tie-break's (src/crmath_api.cyr)
        "_gcr_atan_core", "_GCR_CR_SC_PIO2H", "_GCR_CR_LN_IVH", "_GCR_CR_LN_IVM", "_GCR_CR_LN_IVL",
    ]),
    ("pramana", [
        "_gcr_cr_log1p", "_gcr_cr_log1p_fast", "_gcr_cr_log1p_acc", "_gcr_log1p_td",
        "_gcr_cr_tan", "_gcr_cr_tan_fast", "_gcr_cr_tan_acc",
        "_gcr_cr_log2", "_gcr_cr_log2_fast", "_gcr_cr_log2_acc", "_gcr_log2_split",
        "_GCR_CR_INVLN2_H", "_GCR_CR_INVLN2_M", "_GCR_CR_INVLN2_L",
    ]),
    ("ushma", ["_gcr_cr_tanh", "_gcr_cr_tanh_fast", "_gcr_cr_tanh_acc", "_gcr_expm1_td"]),
    ("impetus", ["_gcr_im_hypot", "_gcr_im_hypot_slow"]),
    ("sharira", [
        "_gcr_cr_expf", "_gcr_cr_logf", "_gcr_cr_sinf", "_gcr_cr_cosf", "_gcr_cr_sincosf", "_gcr_cr_acosf",
        "_gcr_cr_atan2f", "_gcr_cr_powf",
        # the machinery src/crmath_api.cyr's own binary32 functions use
        "_gcr_f32_is_mid", "_gcr_f32_pick", "_gcr_sign", "_gcr_td_side", "_gcr_td_side0",
    ]),
    ("jantu", ["_gcr_cr_log1pf_exact"]),
]

# A sibling's copy that may differ from the kept one, with the reason (checked by the script, quoted in the header).
ALLOWED_DIFF = {
    ("jantu", "_gcr_f32_is_mid"): "sharira 2.1.1's bit-only test replaced it, with the same answer for every y",
}

# Renaming, longest prefix first. impetus's TwoSum, FastTwoSum and TwoProduct are kimiya's (asserted below).
RENAMES = [
    ("_im_cr_two_sum", "_gcr_two_sum"), ("_im_cr_fast_two_sum", "_gcr_fast_two_sum"),
    ("_im_cr_two_prod", "_gcr_two_prod"),
    ("_shar_km_", "_gcr_"), ("_SHAR_KM_", "_GCR_"), ("_jnt_km_", "_gcr_"), ("_JNT_KM_", "_GCR_"),
    ("_jnt_pmn_", "_gcr_"), ("_JNT_PMN_", "_GCR_"), ("_pmn_km_", "_gcr_"), ("_PMN_KM_", "_GCR_"),
    ("_im_cr_", "_gcr_im_"), ("_IM_CR_", "_GCR_IM_"),
    ("_shar_", "_gcr_"), ("_SHAR_", "_GCR_"), ("_jnt_", "_gcr_"), ("_JNT_", "_GCR_"),
    ("_pmn_", "_gcr_"), ("_PMN_", "_GCR_"), ("_us_", "_gcr_"), ("_US_", "_GCR_"), ("_km_", "_gcr_"),
    ("_KM_", "_GCR_"),
]
RENAME_RE = re.compile(r"\b(" + "|".join(re.escape(a) for a, _ in RENAMES) + r")")
RENAME_MAP = dict(RENAMES)
NAME_RE = re.compile(r"\b(_gcr_\w+|_GCR_\w+)\b")

OUT_DATA = os.path.join(ROOT, "src", "crmath_data.cyr")
OUT_FNS = os.path.join(ROOT, "src", "crmath.cyr")

# The sha256 of each generated file as this script last wrote it. Rewritten by record() on every write; --check
# verifies it before anything else, with or without the sibling repos.
GENERATED_SHA256 = {
    "src/crmath_data.cyr": "3cbcdabc527db51c718e8cce0c6d449dd7c8b181c5e41a6d18fc4cb4316db1c1",
    "src/crmath.cyr": "33022d4b687c5acc802ecc8aa99d4b6766eb5dcfaa6e65e79653ab5a69cbc1c1",
}


def rename(text):
    """Every sibling prefix to ganita's (one pass, longest match first)."""
    return RENAME_RE.sub(lambda m: RENAME_MAP[m.group(1)], text)


def git(repo, *args):
    return subprocess.run(["git", "-C", os.path.join(REPOS, repo)] + list(args), capture_output=True, text=True,
                          check=True).stdout


def parse(text):
    """The file as a list of segments: ("item", kind, name, text) for each top-level fn / var / const with its doc
    comment and attributes, and ("free", None, None, text) for each comment block not attached to an item."""
    lines = text.split("\n")
    item_re = re.compile(r"^(fn|var|const) (\w+)")
    spans = []
    i = 0
    while i < len(lines):
        m = item_re.match(lines[i])
        if not m:
            i += 1
            continue
        kind, name = m.group(1), m.group(2)
        j = i
        while j > 0 and lines[j - 1].startswith("#"):
            j -= 1
        k = i
        ln = lines[i]
        if kind == "fn":
            if not (ln.rstrip().endswith("}") and ln.count("{") == ln.count("}")):
                while lines[k] != "}":
                    k += 1
        elif "{" in ln and "}" not in ln:
            while not lines[k].startswith("}"):
                k += 1
        spans.append((j, k, kind, name))
        i = k + 1
    segs = []
    prev_end = 0
    for j, k, kind, name in spans:
        # free comment blocks between the previous item and this one (the file's header, its first lines, is not kept)
        block = []
        start = prev_end
        for no, ln in enumerate(lines[prev_end:j] + [""], prev_end):
            if ln.startswith("#"):
                if not block:
                    start = no
                block.append(ln)
            elif block:
                if start != 0:
                    segs.append(("free", None, None, "\n".join(block) + "\n"))
                block = []
        segs.append(("item", kind, name, "\n".join(lines[j:k + 1]) + "\n"))
        prev_end = k + 1
    return segs


def bare(item_text):
    """An item without its doc comment and attributes: from its fn / var / const line on."""
    m = re.search(r"^(fn|var|const) ", item_text, re.M)
    return item_text[m.start():]


def code_refs(item_text):
    """The ganita-namespace names an item's code (not its comments) mentions, its own excepted."""
    body = bare(item_text)
    head = re.match(r"(fn|var|const) (\w+)", body).group(2)
    code = "\n".join(ln.split("#", 1)[0] for ln in body.split("\n"))
    return [n for n in NAME_RE.findall(code) if n != head]


def load():
    """{repo: {"tag", "commit", "files": [(path, is_data, segs)], "defs": {name: (path, is_data, index)}}}."""
    out = {}
    for repo, tag, code_files, data_files in SOURCES:
        files = []
        defs = {}
        for path, is_data in [(p, False) for p in code_files] + [(p, True) for p in data_files]:
            segs = parse(rename(git(repo, "show", f"{tag}:{path}")))
            for idx, (typ, kind, name, _) in enumerate(segs):
                if typ == "item":
                    assert name not in defs, f"{repo} {tag} defines {name} twice"
                    defs[name] = (path, is_data, idx)
            files.append((path, is_data, segs))
        out[repo] = {"tag": tag, "commit": git(repo, "rev-parse", "--short", tag).strip(), "files": files,
                     "defs": defs}
    return out


def item(src, repo, name):
    path, _, idx = src[repo]["defs"][name]
    segs = next(s for p, _, s in src[repo]["files"] if p == path)
    return segs[idx][3]


def generate():
    src = load()
    order = [r for r, *_ in SOURCES]
    owner = {}          # name -> repo whose definition is kept
    checked = []        # (repo, name) copies asserted identical to the kept one
    allowed = []
    stack = []
    for repo, names in ROOTS:
        for n in names:
            assert n in src[repo]["defs"], f"{repo} {src[repo]['tag']} has no {n}"
            stack.append((repo, n))
    while stack:
        repo, name = stack.pop()
        prim = next((r for r in order if name in src[r]["defs"]), None)
        assert prim is not None, f"{name} (reached from {repo}) is defined nowhere"
        if repo != prim and name in src[repo]["defs"]:
            mine, kept = bare(item(src, repo, name)), bare(item(src, prim, name))
            if mine != kept:
                assert (repo, name) in ALLOWED_DIFF, f"{repo}'s {name} differs from {prim}'s"
                if (repo, name) not in allowed:
                    allowed.append((repo, name))
            elif (repo, name) not in checked:
                checked.append((repo, name))
        if name in owner:
            continue
        owner[name] = prim
        for ref in code_refs(item(src, prim, name)):
            stack.append((prim, ref))

    data_parts, code_parts, nfn, nvar, ncon = [], [], {}, 0, 0
    scalar_re = re.compile(r"^var (_GCR_\w+) = (0x[0-9A-Fa-f_]+;)", re.M)
    for repo in order:
        chunks_code, chunks_data = [], []
        for path, is_data, segs in src[repo]["files"]:
            keep = {i for i, s in enumerate(segs) if s[0] == "item" and owner.get(s[2]) == repo
                    and src[repo]["defs"][s[2]][0] == path}
            for i, seg in enumerate(segs):
                if i in keep:
                    # the free comment blocks right before a kept item (its section's analysis) come with it
                    j = i - 1
                    pre = []
                    while j >= 0 and segs[j][0] == "free":
                        pre.insert(0, segs[j][3])
                        j -= 1
                    item_text = seg[3]
                    if is_data and seg[1] == "var" and scalar_re.search(item_text):
                        item_text = scalar_re.sub(r"const \1 = \2", item_text, count=1)   # G-14
                        ncon += 1
                    text = "".join(p + "\n" for p in pre) + item_text
                    (chunks_data if is_data else chunks_code).append(text)
                    if seg[1] == "fn":
                        nfn[repo] = nfn.get(repo, 0) + 1
                    else:
                        nvar += seg[1] == "var" and is_data
        if chunks_code:
            info = src[repo]
            code_parts.append(f"# ════ from {repo} {info['tag']} (tag {info['tag']}, {info['commit']}) ════\n\n"
                              + "\n".join(chunks_code))
        if chunks_data:
            info = src[repo]
            data_parts.append(f"# ════ from {repo} {info['tag']} (tag {info['tag']}, {info['commit']}) ════\n\n"
                              + "\n".join(chunks_data))
    origin = {r: f"{r} {src[r]['tag']} ({src[r]['commit']})" for r in order}
    total_fn = sum(nfn.values())
    note = "; ".join(f"{repo} {nfn.get(repo, 0)}" for repo in order)
    regen = "# GENERATED by scripts/vendor_crmath.py: do not edit. Regenerate: python3 -I -B scripts/vendor_crmath.py ."
    data_head = [
        "# crmath_data.cyr — the tables of ganita's correctly rounded tier (src/crmath.cyr, src/crmath_api.cyr).",
        regen,
        "# (--check verifies it against the sibling tags)",
        "#",
        f"# From {origin['kimiya']} src/mathx_data.cyr, generated there by kimiya's scripts/oracle/mathx_tables.py",
        "# from MPFR 4.2.2 (400-bit values) and exact rationals, with the bit-count properties its code relies on",
        f"# asserted; and {origin['ushma']} src/mathx_data.cyr's TANH_ONE (MPFR's last double whose tanh rounds",
        f"# below 1). {nvar - ncon} tables and {ncon} constants (`const`), renamed `_KM_` / `_US_` → `_GCR_`. Every value",
        "# is a binary64 bit pattern. scripts/oracle/cr_verify.py re-derives EXP_OVF, EXP_UNF, EXPM1_OVF, EXPM1_M1",
        "# and TANH_ONE by bisection on MPFR and checks them against this file. kimiya and ushma are GPL-3.0-only, as",
        "# ganita is.",
        "", "",
    ]
    fns_head = [
        "# crmath.cyr — the vendored core of ganita's correctly rounded tier; the public names are src/crmath_api.cyr.",
        regen,
        "# (--check verifies it against the sibling tags)",
        "#",
        "# Each function returns round-to-nearest-even of the exact value, for every argument, from + − × ÷, f64_sqrt,",
        "# f64_floor and integer operations only: the same bits on every target (no x87, no stdlib polyfill). From:",
        f"# - exp, expm1, ln, log10, pow, sin, cos, sincos, atan2, acos: {origin['kimiya']} src/mathx.cyr;",
        f"# - log1p, tan, log2: {origin['pramana']} src/crmath_ext.cyr, on kimiya's helpers;",
        f"# - tanh: {origin['ushma']} src/mathx.cyr (`_us_cr_tanh`), on kimiya's exp and expm1 cores;",
        f"# - hypot: {origin['impetus']} src/crmath.cyr (`_im_cr_hypot` → `_gcr_im_hypot`);",
        f"# - the binary32 narrowing and tie-break: {origin['sharira']} src/crf32.cyr (exp, ln, sin, cos, sincos,",
        f"#   acos, atan2, pow) and {origin['jantu']} src/crf32.cyr (log1p).",
        "# kimiya's, pramana's and ushma's are two-phase (Ziv): `_gcr_cr_<f>_fast` → (RN(f), 1) after a proven",
        "# rounding test, or (0, 0); `_gcr_cr_<f>_acc` is the triple-double accurate path alone (error below 2^-135,",
        "# measured 2^-150: past the hardest known or expected cases); `_gcr_cr_<f>` is the function. impetus's hypot",
        "# is phase 1 in double-double, then x² + y² exactly in 364-bit fixed point against the candidate's midpoints.",
        "# Accuracy evidence: each sibling's MPFR sweeps on x86_64, PE and aarch64 (kimiya, ushma, pramana and bodh",
        "# about 10^6 arguments per function, the accurate path forced on 10^5 more; impetus 404,234 hypot pairs with",
        "# 4,134 exact midpoints; sharira and jantu every binary32 argument of their one-argument functions); and",
        "# ganita's own: scripts/oracle/cr_verify.py on x86_64 and aarch64, scripts/oracle/f32_midpoints.py and",
        "# tests/crmath.tcyr.",
        "# The script copies each item with its doc comment and the section analysis before it, renamed to `_gcr_` /",
        "# `_GCR_`; where a sibling reaches another's function through its own copy, it asserts the copy is identical",
        f"# and keeps one ({len(checked)} copies checked; {len(allowed)} allowed difference: jantu's",
        "# `_jnt_f32_is_mid`, replaced by sharira's bit-only test, which gives the same answer for every y).",
        f"# {total_fn} functions: {note}.",
        "# The ADR, section, probe and file names in the comments below are their origins'. The tables are",
        "# src/crmath_data.cyr. Every origin is GPL-3.0-only, as ganita is.",
        "", "",
    ]
    data_text = wrap("\n".join(data_head)) + wrap("\n".join(data_parts))
    fns_text = wrap("\n".join(fns_head)) + wrap("\n".join(code_parts))
    data_text = re.sub(r"\n{3,}", "\n\n", data_text).rstrip("\n") + "\n"
    fns_text = re.sub(r"\n{3,}", "\n\n", fns_text).rstrip("\n") + "\n"
    for path, text in ((OUT_DATA, data_text), (OUT_FNS, fns_text)):
        for no, ln in enumerate(text.split("\n"), 1):
            assert len(ln) <= 120, f"{os.path.basename(path)}:{no} is {len(ln)} columns after renaming"
    return data_text, fns_text, (f"{total_fn} functions ({note}), {nvar - ncon} tables and {ncon} constants, "
                                 f"{len(checked)} copies checked")


def wrap(text):
    """A comment line the renaming pushed past 120 columns is wrapped at its last space before them (lint's limit)."""
    out = []
    for line in text.split("\n"):
        stripped = line.lstrip()
        if len(line) <= 120 or "#" not in line:
            out.append(line)
            continue
        if not stripped.startswith("#"):
            out.append(line)        # a code line: the length assertion reports it
            continue
        lead = line[: len(line) - len(stripped)] + "# "
        cut = line.rfind(" ", 0, 121)
        out.append(line[:cut])
        out.append(lead + line[cut + 1:])
    return "\n".join(out)


def sha256_of(path):
    """The file's sha256 as hex, or None when it does not exist."""
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except FileNotFoundError:
        return None


def record_mismatches():
    """The generated files (paths relative to ROOT) whose sha256 differs from GENERATED_SHA256."""
    return [rel for rel, want in GENERATED_SHA256.items() if sha256_of(os.path.join(ROOT, rel)) != want]


def misplaced_roots():
    """What is wrong with ROOTS, in words: a root that the generated files do not hold under its sibling, or a vendored
    name that one of ganita's own files reads and that is no root."""
    found = {}
    for path in (OUT_DATA, OUT_FNS):
        repo = None
        with open(path, encoding="utf-8") as f:
            for line in f:
                m = re.match(r"# ════ from (\w+) |(?:fn|var|const) (\w+)", line)
                if m and m.group(1):
                    repo = m.group(1)
                elif m:
                    found[m.group(2)] = repo
    roots = {n: repo for repo, names in ROOTS for n in names}
    bad = [f"{n} is not {repo}'s in the generated files" for n, repo in roots.items() if found.get(n) != repo]
    for rel in ("src/crmath_api.cyr", "src/crmath_wide.cyr"):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            code = "\n".join(ln.split("#", 1)[0] for ln in f.read().split("\n"))
        bad += [f"{rel} reads {n}, which is no root" for n in sorted(set(NAME_RE.findall(code)))
                if n in found and n not in roots]
    return bad


def record(script=__file__):
    """Rewrite GENERATED_SHA256's two lines in this script with the generated files' current sha256."""
    with open(script, encoding="utf-8") as f:
        text = f.read()
    for rel in GENERATED_SHA256:
        digest = sha256_of(os.path.join(ROOT, rel))
        line = re.compile(r'^(    "' + re.escape(rel) + r'": ")[0-9a-f]{64}(",)$', re.M)
        text, n = line.subn(lambda m: m.group(1) + digest + m.group(2), text)
        assert n == 1, f"GENERATED_SHA256 has no single line for {rel}"
    with open(script, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    if CHECK:
        bad = record_mismatches()
        if bad:
            print(f"vendor_crmath: {', '.join(bad)} differ(s) from what this script last wrote (the sha256 record);"
                  " regenerate: python3 -I -B scripts/vendor_crmath.py . (needs the sibling repos)")
            return 1
        bad = misplaced_roots()
        if bad:
            print("vendor_crmath: ROOTS: " + "; ".join(bad))
            return 1
    missing = [r for r, *_ in SOURCES if not os.path.isdir(os.path.join(REPOS, r, ".git"))]
    if missing:
        if CHECK:
            print(f"vendor_crmath: ok (both files match the sha256 record; the tags were not re-read: "
                  f"{', '.join(missing)} not checked out beside ganita)")
            return 0
        print(f"vendor_crmath: {', '.join(missing)} not found beside ganita", file=sys.stderr)
        return 1
    try:
        data_text, fns_text, summary = generate()
    except (OSError, subprocess.CalledProcessError, AssertionError) as e:
        print(f"vendor_crmath: {e}", file=sys.stderr)
        return 1
    if CHECK:
        stale = []
        for path, text in ((OUT_DATA, data_text), (OUT_FNS, fns_text)):
            try:
                with open(path, encoding="utf-8") as f:
                    if f.read() != text:
                        stale.append(os.path.relpath(path, ROOT))
            except FileNotFoundError:
                stale.append(os.path.relpath(path, ROOT))
        if stale:
            print(f"vendor_crmath: {', '.join(stale)} stale (regenerate: python3 -I -B scripts/vendor_crmath.py .)")
            return 1
        print(f"vendor_crmath: ok ({summary})")
        return 0
    for path, text in ((OUT_DATA, data_text), (OUT_FNS, fns_text)):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"wrote {os.path.relpath(path, ROOT)}: {text.count(chr(10))} lines")
    record()
    print(f"recorded both files' sha256 in {os.path.relpath(os.path.abspath(__file__), ROOT)}")
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())

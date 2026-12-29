# Exact running sums: adding a million small numbers without losing any of it (feature request)

**Status:** ✅ **RESOLVED in 1.6.0.** `src/exact_sum.cyr` has the three sums, `GanitaSum32`, `GanitaSumProducts` and
`GanitaSum64`, with everything asked for of each: `_clear`, `_add`, `_sub`, `_cmp`, `_f32` and `_f64`
([ADR 0009](../../../adr/0009-exact-sums-are-fixed-width-integers.md)). It began as kiran's file and holds the same words
for the same numbers. For whoever converts:
- `_take` is `_sub`, and the products sum has it too. `reaches(s, x)` is `_cmp(s, x) >= 0`.
- The answer to an infinity or a NaN is `-2` where kiran's is 0, and `0` is success where kiran's is 1 (ADR 0001).
- `ganita_sum64_add_times` takes any i64 count, and a negative one takes away; kiran's refuses a count below 0 or from
  2^31 on.
- The binary32 reads are bit patterns in an i64, as in ganita's f32 tier: bind them to an `f32`.
- The products sum has room for 2^85 of the largest, not 2^100 as kiran's header says; the other two have more.
- A read in kiran's `_kiran_fixed_nearest` takes `c[many]`, which was never written, when the sum is within 64 bits of
  its room. No program gets there by adding, so no answer of kiran's is wrong for it; here that word is not read.

Checked against Python's whole numbers by `scripts/oracle/sum_verify.py`: 3,000,005 calls on each of x86_64, aarch64,
riscv64 (qemu) and Windows PE (wine), none wrong. Regression group in `tests/ganita.tcyr` (1.6.0). The repro gained
ganita's column and its verdict; kiran's code and output in it are as filed.
**Originally:** 🟡 OPEN (feature request), filed 2026-12-29 against ganita 1.5.3. kiran found the need on ganita 1.5.1 and cyrius 6.7.24.
**Placement:** Unplaced. The maintainer asked for it to be filed: deeper mathematics is ganita's, and ganita has wide routes already.
**Discovered:** 2026-12-29, porting kiran, the game engine, from Rust to Cyrius (its ADR 008, `src/sum.cyr`, and L19 of its port plan).
**Severity:** Low. Nothing in ganita is wrong, and kiran has a working version of its own.

## Summary

A game adds a small time to a large one, many times a second, for hours. Each addition rounds, and mostly in the same direction. ganita has nothing for this: a sum that is kept, added to, compared and read again and again without any error.

kiran wrote one, and it is tested. It is mathematics that knows nothing about games, so it belongs here, where every library can use it. kiran drops its own once a toolchain that it is pinned to carries ganita's.

## What goes wrong without it

From [the repro](../repros/2026-12-29-exact-running-sums.cyr), in f64:

| Sum | Plain f64 | Exact, rounded once |
|---|---|---|
| 0.1, 10 times: is 1 reached? | 0.9999999999999999, no | 1.0, **yes** |
| 1/144, 518,400 times: an hour at 144 frames a second | 3599.999999964119 (78,414 ulp off) | 3600.0 |
| 1e300 + 1 + 1e-300 − 1e300 − 1 | −1.0 | 1e-300 |

In kiran's Rust version, which adds in f32, a one-second blend at 60 frames a second ends on frame 61 and not on frame 60.

## Ask

Three sums, by what goes in. The names are ganita's to choose.

| Goes in | Size in kiran | Used for |
|---|---|---|
| f32 | 6 words, units of 2^-149 | clocks and blends in f32 |
| products of two f32 | 10 words, units of 2^-298 | time × speed |
| f64, also n times at once | 35 words, units of 2^-1074 | clocks in f64 |

Each with:

- **clear, add, take away.** An infinity or a NaN is refused and changes nothing.
- **compare with a number, exactly.** This is what decides whether a step is due or a blend is over.
- **read as the nearest f64 or f32**, rounded once, ties to even.

A sum has a fixed size and allocates nothing, all bits 0 is the sum 0, and it has room for more numbers than a program can add. The bits are the same on every target, because it is all whole-number arithmetic.

This is not arbitrary precision, which the roadmap keeps out: f32 and f64 go in, f32 and f64 come out, and the width is fixed.

## What ganita has that is close

- **`_gn_grow`** (`src/math_advanced.cyr`, private to `hypot`'s rare path) adds a double to an expansion exactly: Shewchuk's Grow-Expansion. It is one step of another way to do this. The expansion gets longer by one with every number, so a running sum also needs a step that compresses it and one that rounds it to nearest. kiran timed an expansion of its own against fixed point: about a third faster, but how many parts it needs isn't known beforehand, and a fixed size won.
- **Triple-doubles** (`_gcr_td_add`) lose far less than an f64 but still round, so a comparison right at the edge can go wrong.
- **Payne–Hanek's limbs and the 14 limbs of 28 bits** in `src/crmath.cyr` are fixed-point numbers of other sizes, each for one function.

## A place to begin

The repro holds kiran's `src/sum.cyr` whole, 330 lines, under the same licence as ganita (GPL-3.0-only). What it has been through:

- **95,046 calls against exact fractions and MPFR, none wrong.** That count includes kiran's triple-double routines, which were checked in the same run. A smaller set runs in kiran's gate on x86_64, aarch64 (qemu) and Windows (wine), and gives the same bits. The references are `sum.*` in kiran's `scripts/oracle/refs.py` and `second.cpp`.
- A million even frames and a million uneven ones, read a thousand times on the way.
- Small mistakes put in on purpose, to see that its tests notice them.

Cost on x86_64, for a frame of one animated object (add, take away, compare, read): **0.11 µs with f32, 0.16 µs with f64.** Most of it is the rounding when the sum is read.

# 0009 — An exact running sum is a fixed-width whole number, not an expansion

**Status**: Accepted
**Date**: 2026-12-29
**Version**: 1.6.0

## Context

A program that adds a small time to a large one, many times a second, for hours, rounds at every
addition, mostly the same way. kiran, a game engine being ported to Cyrius, met it in its clocks and
blends and wrote three sums that lose nothing
([`2026-12-29-exact-running-sums`](../development/issues/archived/2026-12-29-exact-running-sums.md)).
They know nothing about games, so they belong here. ganita had pieces close to it (`_gn_grow`, one step
of Shewchuk's expansion arithmetic, and the correctly rounded tier's triple-doubles) and no sum that can
be kept, added to, compared and read again and again without error.

What has to hold:
- adding, taking away and comparing are exact, so that "is this step due" has one answer;
- a read rounds once, to nearest, ties to even;
- a sum has a fixed size and allocates nothing, because a game holds many of them, in structs;
- the bits are the same on every target.

## Decision

**A sum is one whole number in two's complement, in units of the smallest bit that any input can have,
wide enough for the largest input with room to spare.**

| Struct | Goes in | Words | Unit | Room, of the largest input |
|---|---|---|---|---|
| `GanitaSum32` | binary32 | 6 | 2^-149 | 2^106 |
| `GanitaSumProducts` | products of two binary32 | 10 | 2^-298 | 2^85 |
| `GanitaSum64` | binary64, n at a time | 35 | 2^-1074 | 2^141 |

- **`_clear`, `_add`, `_sub`, `_cmp`, `_f32`, `_f64`** for each, and `ganita_sum64_add_times`, whose
  count is any i64 (below 0 it takes away).
- **`_cmp` answers -1, 0, 1, or -2 for a NaN.** One three-way comparison, not a `reaches`: `>= 0` asks
  whether a number is reached and is never true of a NaN, and `== 0` and `> 0` come with it.
- **The failure vocabulary is [ADR 0001](0001-failure-vocabulary.md)'s**: `0`, or `-2` for an infinity,
  a NaN or a null sum, with nothing changed. An infinity has no place in a whole number, so a sum
  refuses what the matrix carriers of [ADR 0004](0004-non-finite-input.md) propagate.
- **The code is `src/exact_sum.cyr`**, integer operations only, and needs nothing in ganita or stdlib. It
  began as kiran's `src/sum.cyr` (GPL-3.0-only, as ganita) and holds the same words for the same numbers.

## Consequences

- **Positive.** A caller compares the sum, not a rounded copy of it, and what is added and taken away
  leaves exactly nothing. A clock's frame (add, compare, read) costs about 65 to 100 ns.
- **Negative.** That is tens of times a plain f64 addition and comparison, and a `GanitaSum64` is 280 bytes. The
  room is not checked: a sum past it wraps, which no program reaches by adding.
- **Negative.** The three are structs, the first in ganita, whose words are fields of their own
  (`w0` … `w34`) because the bundle builds from cyrius 6.7.8 on and arrays in structs came with 6.7.22.
- **Neutral.** The binary32 reads are bit patterns in an i64, as in the rest of the f32 tier, where
  kiran's are typed f32s; a consumer that converts binds them to an `f32`.

## Alternatives considered

- **An expansion** (Shewchuk: a sum of doubles that do not overlap). kiran timed one about a third
  faster, but how many parts it needs is not known beforehand, so it is either not of a fixed size or not
  exact, and it needs a step that compresses it.
- **A triple-double.** It loses far less than an f64 and still rounds, so a comparison right at the edge
  can go wrong, which is the case the sum exists for.
- **Compensated summation** (Kahan, Neumaier). The same objection.
- **One width for all.** A `GanitaSum64` takes every binary32 value and product, at six times the size and
  one and a half times the cost of a `GanitaSum32`.
- **Arbitrary precision.** Out of scope for ganita (the roadmap). This is not that: the widths are fixed,
  and binary32 and binary64 go in and come out.

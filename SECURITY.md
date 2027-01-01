# Security Policy

## Scope

ganita is a pure-computation library. It opens no files, binds no sockets, spawns no
processes, parses no argv, and issues no syscall other than `write(2)` to stdout from
`ganita_mat_print`. There is no path traversal surface and no command-injection surface
here, and a finding that claims one has misread the library.

**The entire attack surface is the arguments a caller passes to a public function.**
Concretely:

- **Dimensions** — `rows`, `cols`, `n`, and the `r0/c0/r1/c1` of `ganita_mat_submatrix`.
  `ganita_mat_new` carries the CWE-190 guard that keeps `16 + rows*cols*8` from wrapping
  i64 (see `GANITA_MAT_MAX_ELEMS` in `src/matrix.cyr`, a `const` since 1.3.1, so no
  assignment or redeclaration can lift it), and every internal allocation checks its
  result. Dimensions that reach the library from untrusted input should still be
  validated by the caller, because legal dimensions can still name a result far larger
  than the inputs — `ganita_mat_mul` of an `N × 1` by a `1 × N` is `2N` elements of input
  for an `N²` result (refused past the cap, but about 200 MB at `N = 5000`).
- **Indices** — `ganita_mat_get` and `ganita_mat_set` are the raw accessors. They compute
  `m + 16 + (r * cols + c) * 8` and dereference it. **They do not bounds-check**, by
  design: they are the per-element accessors a caller's loop calls (ganita's own factor and
  solve loops walk row pointers instead as of 1.3.1, after checking every shape), and the
  library's own calls have already established the bounds. A caller that indexes from
  untrusted input must check `0 <= r < rows` and `0 <= c < cols` first. The header accessors
  `ganita_mat_rows` and `ganita_mat_cols` are unchecked the same way: they load a word
  from `m` and nothing else, so a null `m` is a read of address 0. Every other public
  function tests its pointer arguments for null and refuses in its own failure shape
  (docs/adr/0001-failure-vocabulary.md).
- **Pointers** — the out-params and input arrays are raw heap pointers the caller
  allocates.
  - A **matrix** out-param (`out_lu`, `out_l`, `out_q`, `out_r`, `out_vecs`, `out_u`,
    `out_vt`, the `out` of `ganita_mat_inv_into`, `ganita_mat_pseudo_inv_into` and
    `ganita_mat_mul_into`) carries its `{rows, cols}` header, and every
    function that writes one checks that header against the shape it needs before it
    writes anything (as of 1.3.1: through 1.3.0 `ganita_mat_lu` and `ganita_mat_cholesky`
    did not, and an undersized `out_lu` / `out_l` was a heap overwrite returned as
    success).
  - A **flat** array — `out_piv`, `b`, `out_x`, `out_vals`, `out_sigma`, the `scratch` of
    every `_into` form (sized by its `_scratch_bytes` function, 1.5.0), the `data` of
    `ganita_mat_from` / `ganita_mat_set_row` / `ganita_mat_set_col`,
    `ganita_mat_dot`'s arrays, and the six words of `ganita_f64_sincos_td`'s `out` (1.6.1) —
    carries no length. ganita writes or reads the number of
    elements its doc comment states and cannot tell whether the buffer is that large:
    **the caller guarantees the length**.
  - An **exact running sum** (1.6.0) is a struct, or any memory of the struct's size
    (`sizeof(GanitaSum64)`: 280 bytes) that the caller gives by its address. It carries no
    header: a pointer to less memory is written past.
  - **Out-params must not overlap one another or a scratch buffer.** The functions that
    take more than one refuse an overlap they can see (1.3.1: `ganita_mat_qr` with
    `out_q` over `out_r`, `ganita_mat_svd` with any two of `out_u`, `out_sigma`,
    `out_vt`, `ganita_mat_eigen_sym` with `out_vals` over `out_vecs`, `ganita_mat_lu`
    with `out_piv` over `out_lu`, `ganita_mat_inv_into` with `scratch` over `out` or
    `m`, `ganita_mat_det_into` (1.3.1) with `scratch` over `m`, `ganita_mat_cholesky`
    with `out_l` partly over `m`; from 1.5.0 every `_into` form with its `scratch` over an
    input or an out-param, and `ganita_mat_mul_into` with `out` over `a` or `b`). The
    exceptions are the documented in-place forms,
    where an out-param may be the input itself: `ganita_mat_lu`'s `out_lu`,
    `ganita_mat_cholesky`'s `out_l`, `ganita_mat_inv_into`'s `out`, `ganita_mat_qr`'s
    `out_q` or `out_r`, `ganita_mat_eigen_sym`'s `out_vecs`, `ganita_mat_svd`'s `out_u`
    (or `out_vt` for a square input), `ganita_mat_pseudo_inv_into`'s `out` (1.5.0), and the
    solvers' `out_x` == `b` (the `_into` forms keep each of these). Any other partial
    overlap with an input is not supported.
- **Global tunables** — `LINALG_EPS` (src/linalg.cyr) is the one writable public global.
  Its valid range is finite, `>= 0` and `< 1`; every function that reads it refuses a
  value outside that range at entry, before writing or allocating (1.3.1).

## Thread safety

ganita takes no locks and starts no threads. Its functions are reentrant: each call works
on its own arguments and its own allocations (the stdlib allocator serialises
`alloc` itself), with three caveats a multi-threaded caller owns:

- **`LINALG_EPS` is one process-wide variable**, read without synchronisation by every
  call that uses it. Set it once, before any thread that decomposes starts, and never
  write it while another thread may be inside ganita: a thread that saves, changes and
  restores it changes the singularity verdicts of every other thread's calls in between.
- **A scratch buffer or an out-param belongs to one call at a time.** Two threads that
  share a held scratch (`ganita_mat_inv_into`'s, or any 1.5.0 `_into` form's), or one out
  matrix, get wrong answers with a success status. Each thread holds its own.
- **Matrices are not internally locked.** A thread must not write a matrix another
  thread is reading. The same holds for an exact running sum (1.6.0).

One piece of hidden mutable state exists, outside the linear algebra: the correctly
rounded tier's hypot slow path, behind `ganita_f64_hypot_cr` and `ganita_f32_hypot_cr`,
increments a plain global counter, `_gcr_im_hypot_slow_calls` in the generated
`src/crmath.cyr`, which the tests use as instrumentation. The increment is not atomic,
so concurrent calls can lose counts; no result depends on it.

## Contract violations are not vulnerabilities in the library

Functions document their contracts (`m >= n` and full column rank for
`ganita_mat_least_squares`, `m >= n` for `ganita_mat_svd` — `pseudo_inv`, `rank`,
`condition` and `singular_values` take any shape since 1.3.1 — symmetric input for
`ganita_mat_eigen_sym`, positive-definite for `ganita_mat_cholesky`). A contract
violation a function can see is refused in its own failure shape (least_squares' rank
deficiency is -2 since 1.3.1). Passing input outside a stated contract is a caller
defect. A *silently wrong result* where the contract says the input is supported **is**
a ganita defect, and is what the audit sweeps look for.

## Reporting

Report vulnerabilities to robert.maccracken@gmail.com. Please include a minimal
Cyrius program that reproduces the issue, the `cyrius` version, and the ganita `VERSION`.

## Audit history

Security sweeps are filed in [`docs/audit/`](docs/audit/) as
`YYYY-MM-DD-vX.Y.Z-audit.md`, per the AGNOS first-party standards' P(-1) process.
Resolved defect filings live in
[`docs/development/issues/archived/`](docs/development/issues/archived/) with their
repros in [`repros/`](docs/development/issues/repros/).

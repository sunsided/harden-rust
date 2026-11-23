# Assurance profiles (MISRA-inspired)

MISRA C's lasting lesson for Rust is not memory safety, which safe Rust already gives. It is
that every potentially dangerous behavior is **eliminated, explicitly controlled, or
justified with evidence**. Safe Rust still lets you truncate with `as`, overflow differently
in debug and release, panic on input, recurse without a bound and grow memory without a
limit.

`rust-style` rules 9 and 10 describe how code is written in every repo. The profile chosen
here decides what CI **enforces** and what **verification evidence** the repo must produce.

## Choose a profile (AskUserQuestion)

| Profile | Use for | Signals in the repo |
|---|---|---|
| **Standard** (default) | Web services, CLIs, general libraries | None of the below |
| **High-assurance** | Numerics, state estimation, path planning, solvers, parsers and validators of untrusted data | Matrix/filter/solver/search code, `&[u8]` decoders, crates other systems trust for correctness |
| **Safety-critical** | Embedded control, robotics, flight or vehicle software | `#![no_std]`, `thumbv*`/`riscv*` targets, `embedded-hal`, RTIC or Embassy, control loops |

Ask once per repository; the default is Standard. Recommend from the signals and put that
option first. Show the extra lint findings per
profile from Phase 1, so the user sees the cost. MISRA's own process applies: a stricter
profile is only worth it with the evidence that goes with it.

**Workspaces.** The repo's profile goes into the workspace table. If one crate needs a
stricter profile than the rest (a numeric core inside a CLI workspace), ask about that
crate as an override. Cargo rejects a member that combines
`[lints] workspace = true` with its own `[lints.*]` entries ("cannot override
`workspace.lints`"). So:

- the workspace table holds the profile most crates share;
- a crate that is stricter adds the profile's deltas as crate-root attributes
  (`#![deny(clippy::unwrap_used, ...)]`, block in `templates/Cargo.lints.assurance.toml`);
- if a crate must be *looser* than the workspace table, it drops `workspace = true` and
  copies the full table, as `fuzz/` does.

## Lint deltas

Merge `templates/Cargo.lints.assurance.toml` over the base table. Lint names were checked
against clippy 0.1.100; restriction lints unless noted. Never enable the whole
`clippy::restriction` group: its lints are opinionated and some contradict each other.

The pedantic `cast_*` lints (`cast_possible_truncation`, `cast_sign_loss`,
`cast_possible_wrap`, `cast_precision_loss`) are already active in every profile, and CI's
`-D warnings` makes them errors. The profiles add:

| Lint | High | Safety-critical | Contract it backs |
|---|---|---|---|
| `unwrap_used`, `panic`, `todo`, `unimplemented` | deny | deny | No panics on input paths |
| `indexing_slicing` | deny | deny | No out-of-bounds panics |
| `arithmetic_side_effects` | deny | deny | Overflow semantics chosen per op |
| `as_conversions` | deny | deny | Conversions via `From`/`TryFrom` |
| `let_underscore_must_use` | deny | deny | No silently dropped results |
| `unwrap_in_result`, `panic_in_result_fn` | deny | deny | Fallible fns fail via `Err` only |
| `missing_assert_message` | deny | deny | Every assertion states its invariant |
| `lossy_float_literal` | deny | deny | Float constants are exact |
| `float_cmp` (pedantic, already warn) | — | — | Tolerance-based float comparison |
| rustc `unsafe_op_in_unsafe_fn` | deny | deny | Already warn in edition 2024; set it for older editions |
| `expect_used` | — | deny | High keeps `expect("<invariant>")` as the sanctioned form |
| `exit` | — | deny | No process exit from library code |
| `mem_forget` | — | deny | No leaked resources |
| `infinite_loop` | — | deny | Main loops are explicit about divergence (`-> !`) |
| `default_numeric_fallback` | — | deny | Every literal has an explicit type |
| `std_instead_of_core`, `alloc_instead_of_core` | — | deny (`no_std`-capable crates) | Minimal runtime dependencies |
| `large_stack_arrays` (pedantic) | — | deny | Stack use is visible |
| `large_stack_frames` (nursery) | — | warn | Stack frames under `stack-size-threshold`; renamed `large_unopt_stack_frames` on newer clippy, so check `cargo clippy --explain` first |

No lint bans recursion in general (`unconditional_recursion` only catches the trivial
case). Recursion and resource limits stay review rules (`templates/review/rust.md`) and
evidence items below.

`clippy.toml` carve-outs for tests: `allow-unwrap-in-tests`, `allow-expect-in-tests`,
`allow-panic-in-tests`, `allow-indexing-slicing-in-tests`. Checked with `--all-targets` on
clippy 0.1.100:

- They cover `#[test]` functions and `#[cfg(test)]` modules, helpers inside them included.
  `arithmetic_side_effects` and `missing_assert_message` also stay quiet there.
- They do **not** cover `as_conversions` (use `From`/`TryFrom` in tests too) or
  `default_numeric_fallback`.
- Helper functions at the top level of an integration-test crate (`tests/it/*.rs`) are not
  test code to clippy. Put them in a `#[cfg(test)] mod common` (integration tests are built
  with `cfg(test)`, so the attribute changes nothing else), or write them with `?` and `get`.
- `fuzz/` is a separate workspace with a copy of the base table. Fuzz targets index and
  unwrap freely on purpose; leave the profile deltas out of `fuzz/Cargo.toml`. For user-defined numeric types
whose operators are checked internally, list them in `arithmetic-side-effects-allowed`
instead of scattering `#[expect]`. Safety-critical sets `stack-size-threshold` to the
target's budget.

## Deviations

A deviation is a scoped `#[expect(lint, reason = "...")]`. The reason states why the
behavior is safe at that spot: the invariant, the bound, or the evidence ("index < len:
loop runs over 0..len", "wrapping is the FNV hash definition"). `#[expect]` turns an
allow-by-default lint on for that item, so the record stays valid if the profile changes.
Where no lint applies (recursion depth, resource limits), the record is the doc comment.

Audit them with `git grep -n 'expect(clippy::' -- '*.rs'`. In Phase 4, review every
`reason`: "clippy is wrong" or "needed" is not a justification.

## Evidence

Each contract needs a tool that can show it. No single tool proves correctness: fuzzing and
Miri find bugs, they do not prove their absence.

| Contract | Evidence |
|---|---|
| No unsafe code in designated crates | rustc (`forbid(unsafe_code)`) |
| No unchecked casts, no panics on input paths | clippy (profile lints) |
| Unsafe operations are memory-valid | Miri (`cargo +nightly miri test`) plus review |
| Parsers never panic on arbitrary bytes | fuzzing (`docs/testing.md`) |
| Algorithms preserve their invariants | proptest; Kani for bounded proofs |
| Search and queues respect their limits | boundary tests at and past each limit; Kani |
| Numerical stability | tests against a reference model or known solutions, with stated tolerances |
| A function cannot panic | `no-panic` crate (`#[no_panic]`, link-time; needs optimized builds) |
| Worst-case stack and timing | target measurement; `cargo-call-stack` (nightly, little maintenance) |

Required per profile:

- **Standard:** the existing baseline (clippy, tests, fuzz/proptest where `testing.md` finds
  candidates). Miri if any crate uses unsafe.
- **High-assurance:** every parser of untrusted input has a fuzz target; core algorithms
  have proptest properties (against an oracle where one exists); Miri for unsafe crates;
  numeric code has reference-model tests with documented tolerances. Kani harnesses are
  recommended for small, critical functions.
- **Safety-critical:** everything in High, plus Kani harnesses for the core invariants,
  restricted dependencies (cargo-deny `[bans]` with an explicit allow list, no proc-macro
  crates without review), and stack and timing analysis on the real target. Traceability
  (requirement → code → test) and tool qualification are process work: list them in the
  Phase 6 checklist; the skill does not automate them.

## Miri and Kani (opt-in snippets)

Add these only when the profile requires them. Resolve versions at apply time.

```yaml
# Taskfile
  miri:
    desc: Run the tests under Miri (detects undefined behavior in unsafe code)
    cmds:
      - cargo +nightly miri test --workspace
    preconditions:
      - sh: cargo +nightly miri --version
        msg: "install with: rustup +nightly component add miri"

  kani:
    desc: Run the Kani proof harnesses (#[kani::proof])
    preconditions:
      - sh: command -v cargo-kani
        msg: "install with: cargo install --locked kani-verifier && cargo kani setup"
    cmds:
      - cargo kani
```

CI: one `miri` job on nightly that runs `task miri`. Kani in CI via the
`model-checking/kani-github-action` action (pin it with `pin-actions.py`). Kani harnesses live
behind `#[cfg(kani)]`, are documented like any other item (`rust-style`), and need
`unexpected_cfgs` configured: `[lints.rust] unexpected_cfgs = { level = "warn",
check-cfg = ['cfg(kani)'] }`.

## Bundled references

- `docs/misra/misra-c-2025.md`: MISRA C:2025 guidelines classified for Rust (applies to
  safe Rust / only with unsafe / not applicable), with the matching SCRC guideline. Follows
  MISRA C:2025 Addendum 6.
- `docs/misra/misra-cpp-2023.md`: the same for MISRA C++:2023, merged with the MISRust
  classification and its per-rule assessments for the rules that still apply.
- `rust-style/docs/scrc-guidelines.md` (in the rust-style skill): index of the
  Safety-Critical Rust Consortium guidelines.

They carry guideline numbers only, no MISRA text (copyrighted). Use them to answer "which
MISRA rules still matter for this crate" and to name the rule a deviation relates to. They
are regenerated with `scripts/sync-misra-refs.py` in the skill repository.

Further reading (not bundled):

- [MISRA C:2025 Addendum 6](https://misra.org.uk/app/uploads/2025/03/MISRA-C-2025-ADD6.pdf),
  the applicability of MISRA C:2025 to Rust (free download, MISRA copyright).
- [Safety-Critical Rust coding guidelines](https://coding-guidelines.arewesafetycriticalyet.org)
  (draft, v0.1).
- [High Assurance Rust](https://highassurance.rs): a book on building robust Rust with
  fuzzing, differential testing and verification.
- [MISRust](https://arxiv.org/abs/2605.23490): MISRA C++:2023 mapped to Rust (arXiv
  2605.23490).
- SAE JA1020_202603, "Safety and Cybersecurity Recommendations for the Use of the Rust
  Language in Critical Systems" (paywalled).
- Rust project goal:
  [safety-critical lints in Clippy](https://goals.rust-lang.org/2026/safety-critical-lints-in-clippy.html).

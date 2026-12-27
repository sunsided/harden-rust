---
name: rust-style
description: >
  House style for writing, refactoring and reviewing Rust code. Use whenever Rust code is
  written, generated, edited, refactored or reviewed: new modules, functions, structs, enums,
  traits, tests, fuzz targets, benches, simulations or game loops, even when the user only
  says "implement X", "add a function", "fix this bug" or "review this" in a Rust project.
  Enforces doc comments on every item including private ones, no mod.rs (foo.rs + foo/), no
  `// ----` separator comments, ASD-STE100 Simplified Technical English in docs and comments,
  strategic blank lines, aggressive helper extraction, pedantic-clippy-clean code, explicit
  numeric conversions and overflow, panic-free failure contracts and bounded resources. Skip
  for non-Rust code and for repo infrastructure setup (use harden-rust).
version: 0.2.1
tags: [rust, style, documentation, clippy, refactoring]
---

# Rust style

These rules apply to every line of Rust you write or touch. Bring the code you touch up to
them. Do not reformat untouched code in an unrelated change.

This file is enough for normal work. Open a reference only for a question it leaves open, and
read only the section you need:

- `docs/examples.md`: before/after pairs, one section per rule.
- `docs/ste.md`: full STE rules and word list, for longer prose (specs, guides, reviews).
- `docs/scrc-guidelines.md`: Safety-Critical Rust Consortium index, for high-assurance or
  safety-critical profiles and unsettled numeric, unsafe or recursion questions.

## 1. Doc comments on everything, private included

Every module (`//!`), type, field, variant, function, trait, associated item, constant, static
and macro gets a doc comment, test helpers too. No exceptions.

- **Say what the name cannot:** intent, invariants, units, valid ranges, ownership,
  performance. `/// The name.` on `name` is worthless. For fields and variants, give the
  constraint ("Never empty", "`None` until the first tick").
- The first line is a summary sentence. Details follow after a blank `///` line.
- Public functions get `# Errors` (each variant and its condition), `# Panics` (each path),
  `# Safety` (caller obligations) where they apply, and `# Examples` (a compiling doctest)
  on main entry points.
- Use intra-doc links (``[`Grid::cell`]``), not bare names.
- **Write in ASD-STE100 Simplified Technical English (STE):** docs, comments, `reason` and
  `expect`/`assert!` messages, user-facing errors, spec files and review instructions. Active
  voice, simple tenses, no `-ing` forms, no contractions, one idea per sentence, at most 20
  words for an instruction and 25 for a description, noun clusters of 3 words or fewer, one
  word for one meaning, condition before result ("If the slice is empty, returns `None`.").
  Prefer plain words: "use", "make sure", "before", not "utilize", "ensure", "prior to".
  Identifiers and technical names stay as they are.

## 2. No `mod.rs`

Use `foo.rs` plus `foo/child.rs`, never `foo/mod.rs`. For integration tests, use
`tests/it/main.rs` plus sibling modules, not `tests/common/mod.rs`.

## 3. No separator comments

Never write `// ------`, `// *** Section ***` or similar banners. A separator means the file
has more than one concern: split the sections into submodules.

## 4. Strategic blank lines

- Leave a blank line after the closing `}` of a block statement (`if`, `match`, `for`,
  `while`, `loop`, nested block) when another statement follows.
- Leave a blank line between phases (setup, validation, work, result), after a group of `let`
  bindings, and before a final tail expression or `return` that follows multi-line logic.
- No blank line directly after `{` or before `}`. Never two in a row.

## 5. Extract helpers aggressively

- **One level of abstraction per function:** it orchestrates named steps or does one
  low-level thing, not both. Complex loops (simulations, solvers, state machines) become a
  short driver that calls step functions.
- A block that needs a comment for *what* it does becomes a function with that name.
- Nesting deeper than 2 or 3 levels: use guard clauses, extract the body, or name the
  condition as a predicate method. `match` arms longer than a few lines call a helper.
- Long parameter lists become a documented struct.
- At `too_many_lines` (60) or `cognitive_complexity` (15), extract. Never raise the threshold.
- Helpers are private and sit next to their caller. A group with its own concern becomes a
  submodule.

## 6. Pedantic clippy stays clean

Code passes `clippy::pedantic` with `-D warnings`. Where a lint is genuinely wrong, put
`#[expect(clippy::lint_name, reason = "...")]` on the smallest item. Never use `#[allow]`, or
module-level or crate-level suppression.

The `reason` is the deviation record: it states why the behavior is safe *here* (invariant,
bound, proof). `#[expect]` also works for lints the repo does not enable. Where no lint covers
the deviation, the record is the doc comment or the `expect("...")` message.

## 7. Safe by default

Crate roots start with `#![forbid(unsafe_code)]`, unless the crate documents why it needs
unsafe. Look for a safe API or crate first. Where unsafe is unavoidable:

- put `#[expect(unsafe_code, reason = "...")]` on the smallest item;
- write one unsafe operation per block, each with a `// SAFETY:` comment that says why the
  invariants hold;
- wrap it in a safe abstraction, and document preconditions in `# Safety` on every `unsafe fn`
  and unsafe trait;
- test the boundary conditions, and run the tests under Miri (`cargo +nightly miri test`).

## 8. Diagrams in docs

Where structure or flow is non-obvious (state machines, pipelines, tick order), add a
```` ```mermaid ```` block of at most about 15 nodes to the module or type docs. Update it
together with the code.

## 9. Explicit numeric behavior

- **No lossy `as`.** Widen with `From`, narrow with `TryFrom` and return an error. Where
  truncation *is* the algorithm (hashing, bit packing), use a scoped `#[expect]`.
- **Float and integer conversions** without `From`/`TryFrom`: check the range and
  `is_finite` first, then use `as` under
  `#[expect(clippy::as_conversions, clippy::cast_possible_truncation, reason = "...")]`. The
  reason names the check ("0 <= x < 2^24, checked above; exact in f32"). For `usize` to
  `f64`, state the largest exact value (2^53).
- **Pick overflow semantics per operation:** `checked_*` (error), `saturating_*` (clamp),
  `wrapping_*` (modular), `overflowing_*` (carry). Never let the build profile decide. Plain
  `+` only where the bound is documented and obvious.
- **Floats have a policy.** Document NaN, infinities, ill-conditioned input, rounding and
  comparison tolerance. No `==` unless the value is exact by construction.
- **Units and ranges live in types** (`Meters(f64)`), or at least in docs.

## 10. Failure is part of the contract

- **Untrusted input returns `Result`.** Parse it once, at the boundary, into types that carry
  the invariant (`NonEmpty`, a validated `Config`). Code behind the boundary relies on the type.
- **No panics on input-reachable paths:** no `unwrap`, `panic!`, `todo!`, `unimplemented!` or
  unchecked indexing (`v[i]`, `&s[a..b]`). `expect` and `assert!` are for internal invariants
  only, and the message states the invariant. List every reachable panic in `# Panics`.
- **Results are not dropped.** Use `#[must_use]` where the result matters. Never
  `let _ = fallible();`: handle, propagate, or log with a reason.
- **Bound resource use.** Work or memory that grows with input (search, traversal, queues,
  retries, decompression) takes a documented limits struct (`SearchLimits { max_nodes, .. }`)
  and returns a limit-exceeded error. Check the limit *before* allocating.
- **Recursion needs a documented, enforced depth bound.** Otherwise iterate with an explicit
  stack.
- **No global mutable state.** Where unavoidable, document the synchronization assumptions.

## Before you finish

Check your diff once against the rules. Then run `task lint` and `task doc` if a Taskfile has
them, otherwise `cargo fmt`, `cargo clippy --all-targets -- -D warnings` and
`cargo doc --document-private-items`. Run them once at the end of the change, not after each
edit.

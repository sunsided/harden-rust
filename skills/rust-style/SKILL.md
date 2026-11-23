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
version: 0.2.0
tags: [rust, style, documentation, clippy, refactoring]
---

# Rust style

These rules apply to every line of Rust you write or touch. Each rule says what to do and
why. `docs/examples.md` has before/after pairs for each one. Rules 9 and 10 carry the
MISRA lesson into Rust: make wrong behavior hard to write, easy to spot, and justified where
it stays. `docs/scrc-guidelines.md` indexes the Safety-Critical Rust Consortium guidelines
those rules draw on; read it when a repo runs a high-assurance or safety-critical profile,
or when a rule here does not settle a numeric, unsafe or recursion question. When you edit an existing file,
bring the code you touch up to these rules. Do not reformat untouched code in an unrelated
change.

## 1. Doc comments on everything, private included

Every module (`//!`), type, field, enum variant, function, method, trait, associated item,
constant, static and macro gets a doc comment. Private and `pub(crate)` items too. Test
helpers too. No exceptions.

Write docs that make other developers envious:

- **Say what the name cannot.** Cover intent, invariants, units (`/// Elapsed time in
  milliseconds since the simulation started.`), valid ranges, ownership and lifetime
  expectations, and performance characteristics when they matter. `/// The name.` on a
  `name` field is worthless.
- **The first line is a summary sentence.** It shows in listings. Put details after a blank
  `///` line.
- **Sections** for public functions, where they apply: `# Errors` (every error variant and
  when it occurs), `# Panics` (every panic path), `# Safety` (on `unsafe fn`: the caller's
  obligations), and `# Examples` (a compiling doctest for the main entry points).
- **Fields and variants:** what the value means, plus any constraint ("Never empty",
  "Sorted ascending", "`None` until the first tick").
- **Intra-doc links** (``[`Grid::cell`]``) instead of bare names. They are checked by
  `rustdoc::broken_intra_doc_links`.
- `unsafe` blocks get a `// SAFETY:` comment that explains why the invariants hold.
- **Write in ASD-STE100 Simplified Technical English (STE).** This applies to doc comments,
  code comments, `// SAFETY:` comments, `#[expect]` reasons, `expect`/`assert!` messages,
  user-facing error messages, and the project's spec files and review instructions. Active
  voice, simple tenses, no `-ing` forms, one idea per sentence, at most 20 words for an
  instruction and 25 for a description, noun clusters of 3 words or fewer, one word for one
  meaning. Identifiers, code and technical names stay as they are. `docs/ste.md` has the
  rules, Rust-specific patterns and a word list.

Lints back this up: `missing_docs`, `clippy::missing_docs_in_private_items`,
`clippy::missing_errors_doc` and `clippy::missing_panics_doc` (pedantic).

## 2. No `mod.rs`

A module with children is `foo.rs` plus `foo/child.rs`, never `foo/mod.rs`. When you create a
submodule of a single-file module, keep `foo.rs` and add the `foo/` directory next to it.
`clippy::mod_module_files` denies `mod.rs`.

For integration tests, use `tests/it/main.rs` plus sibling modules, not `tests/common/mod.rs`.

## 3. No separator comments

Never write `// ------`, `// ======`, `// *** Section ***`, `//////` or similar banners. A
separator means the file has more than one concern. Split it instead: each section becomes a
submodule (`foo.rs` + `foo/section.rs`), or the section's items move to the module where they
belong. `task lint:separators` fails on them.

## 4. Strategic blank lines

Code is read in paragraphs. Separate the paragraphs:

- **Leave a blank line after the closing `}` of a block statement** (`if`, `match`, `for`,
  `while`, `loop`, a nested block) when another statement follows. Exceptions: `} else {`,
  a closing brace directly followed by another closing brace, and a tail expression that
  belongs to the block.
- **Blank lines between phases**: setup, then validation, then the main work, then building
  the result.
- **A blank line before a final tail expression or `return`** that follows multi-line logic.
- **A blank line after a group of `let` bindings** before the code that uses them.
- No blank line directly after an opening `{` or before a closing `}`. Never two blank lines
  in a row.

rustfmt keeps single blank lines and collapses doubles. Run `cargo fmt` after editing.

## 5. Extract helpers aggressively

- **One level of abstraction per function.** A function either orchestrates named steps, or
  does one low-level thing. Not both.
- If a block needs a comment to explain *what* it does, make it a function named after that
  comment, with the comment as its doc.
- **Complex loops become named steps.** Simulations, game loops, solvers and state machines are
  written as a short driver that calls documented step functions:
  `fn tick(&mut self) { self.apply_input(); self.integrate(dt); self.resolve_collisions(); self.emit_events(); }`.
- Deep nesting (more than 2 or 3 levels) is a signal: return early with guard clauses, extract
  the inner body, or turn the condition into a predicate method (`fn is_blocked(&self, ..) -> bool`).
- `match` arms longer than a few lines call a helper.
- Long parameter lists (`clippy::too_many_arguments`) become a documented struct.
- Thresholds: `too_many_lines` at 60 and `cognitive_complexity` at 15 (from `clippy.toml`).
  Hitting a threshold means: extract. Never raise the threshold.
- Helpers are private by default, documented like everything else, and placed next to their
  caller. When a group of helpers grows its own concern, it becomes a submodule (rule 2).

## 6. Pedantic clippy stays clean

Write code that passes `clippy::pedantic` with `-D warnings`. When a lint is genuinely wrong
in one spot, use a scoped `#[expect(clippy::lint_name, reason = "why this is fine here")]`
on the smallest item. Never use `#[allow]` (it never reports when it goes stale), and never
use module-level or crate-level suppression.

Common pedantic fixes:

- `must_use_candidate`: add `#[must_use]`.
- `module_name_repetitions`: rename `parser::ParserConfig` to `parser::Config`.
- Casts: use `From`/`TryFrom`, or `expect` with the invariant spelled out.
- `missing_errors_doc`: add `# Errors`.
- `needless_pass_by_value`: borrow.

The `reason` is the deviation record: it states why the behavior is safe *here* (the
invariant, the bound, the proof), not that the lint is annoying. `#[expect]` also works for
lints the repo does not enable: it turns the lint on for that item, so the record stays valid
when the repo later tightens its profile. Where no lint covers the deviation (a recursion
bound, a resource limit), the record is the doc comment or the `expect("...")` message.

## 7. Safe by default

Crate roots start with `#![forbid(unsafe_code)]`, unless the crate has a documented reason
to use unsafe. Reach for a safe API or crate first. Where unsafe is unavoidable:

- put `#[expect(unsafe_code, reason = "...")]` on the smallest item;
- write one unsafe operation per block;
- give each block a `// SAFETY:` comment;
- wrap it in a safe abstraction with documented invariants;
- state the caller's preconditions in `# Safety` on every `unsafe fn` and unsafe trait;
- test the boundary conditions, and run the tests under Miri (`cargo +nightly miri test`).

## 8. Diagrams in docs

Where structure or flow is non-obvious, add a ```` ```mermaid ```` block to the module or type
docs: state machines, pipelines, the step order of a simulation tick, a module graph. Keep it
under about 15 nodes, and update it in the same change as the code it describes.

## 9. Explicit numeric behavior

Memory safety does not make arithmetic correct. A silent truncation or wraparound is a logic
error that safe Rust compiles happily. Make every numeric choice visible:

- **No lossy `as`.** Widen with `From` (`u64::from(x)`). Narrow with `TryFrom` and turn the
  failure into an error: `u16::try_from(position).map_err(|_| Error::PositionOutOfRange)?`.
  Where truncation or wrapping *is* the algorithm (hashing, bit packing), say so with a
  scoped `#[expect(clippy::cast_possible_truncation, reason = "...")]`.
- **Float and integer conversions** have no `From`/`TryFrom`. Check the range (and
  `is_finite`) first, then convert with `as` under a scoped
  `#[expect(clippy::as_conversions, clippy::cast_possible_truncation, reason = "...")]`
  whose reason names the check (`"0 <= x < 2^24, checked above; exact in f32"`). For
  `usize` to `f64`, state the largest value that stays exact (2^53).
- **Pick the overflow semantics per operation.** `checked_*` when overflow is an error,
  `saturating_*` when clamping is the meaning, `wrapping_*` for modular arithmetic,
  `overflowing_*` when the carry matters. Never let the build profile decide (debug panics,
  release wraps). Plain `+` is fine only where the bound is documented and obvious.
- **Floats have a policy.** Document how NaN, infinities, ill-conditioned input and
  rounding are handled, and which tolerance a comparison uses. No `==` on floats unless the
  value is exact by construction (a sentinel, a constant you assigned).
- **Units and ranges live in types or docs.** A newtype (`Meters(f64)`, `Index(u32)`) beats a
  doc comment, and a doc comment beats nothing.

## 10. Failure is part of the contract

Every way a function can fail is part of its API. The caller must be able to see it in the
signature or in the docs, and it must not depend on luck.

- **Untrusted input returns `Result`.** Parse it into types that carry the invariant
  (`NonEmpty`, `Bounded<0, 100>`, a validated `Config`), once, at the boundary. Code behind
  the boundary relies on the type, not on re-checks.
- **No panics on input-reachable paths.** No `unwrap`, `panic!`, `todo!`, `unimplemented!`
  or unchecked indexing (`v[i]`, `&s[a..b]`) where the value comes from outside. Use `get`,
  `?`, iterators, or an error variant. `expect("...")` is for internal invariants only, and
  its message states the invariant (`expect("queue is non-empty: checked by is_empty above")`).
- **`assert!` guards internal invariants,** never input validation, and carries a message.
  Every panic path a caller can reach is listed in `# Panics`.
- **Results are not dropped.** `#[must_use]` on functions and types whose result matters.
  Never `let _ = fallible();` - handle, propagate, or log with a reason.
- **Bound resource use.** An algorithm whose work or memory grows with input (search, graph
  traversal, queues, retries, decompression) takes a documented limits struct
  (`SearchLimits { max_nodes, max_expansions, max_depth }`) and returns a limit-exceeded
  error. Check the limit *before* allocating, not after.
- **Recursion needs a bound.** Recurse only when the maximum depth is documented and
  enforced (a depth parameter, a balanced structure). Otherwise iterate with an explicit
  stack.
- **No hidden global state.** Avoid global mutable state. Where it is unavoidable, document
  the synchronization assumptions on the item.

## Before you finish

- Do all items you added or changed have doc comments, private ones included?
- Are the docs and comments you wrote in STE (`docs/ste.md` self-check)?
- No `mod.rs`, no separator comments, no new unsafe without `// SAFETY:`?
- Blank lines after block statements and between phases?
- Does any function mix abstraction levels, or need a "what" comment? Extract.
- Any lossy `as`, overflow left to the build profile, or float `==`?
- Any `unwrap`, panic or unchecked index reachable from input? Unbounded loop, allocation or
  recursion on input-sized data? Every `reason` and `expect` message states the invariant?
- Do `cargo fmt`, `cargo clippy --all-targets -- -D warnings` and `cargo doc --document-private-items`
  pass? (Use `task lint` and `task doc` if a Taskfile exists.)

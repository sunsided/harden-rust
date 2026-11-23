# Simplified Technical English for Rust documentation

ASD-STE100 Simplified Technical English (STE) is a controlled language. The aerospace
industry made it so that a reader cannot misread a maintenance instruction. Documentation
for Rust code has the same reader: a person or an agent who has no author to ask.

This guide gives the STE writing rules as they apply to Rust projects. It does not contain
the STE dictionary. For strict compliance, get the specification from the ASD-STE100 site
(<https://www.asd-ste100.org>, free after registration) and check each word.

## What the rules apply to

Write these texts in STE:

- doc comments (`///`, `//!`), including the `# Errors`, `# Panics` and `# Safety` sections;
- code comments (`//`), including `// SAFETY:` comments;
- the `reason` of `#[expect]` and the message of `expect("...")` and `assert!`;
- error messages and log messages that a user reads;
- spec files, design documents, review instructions (`REVIEW.md`, `docs/review/`,
  `.github/instructions/`), CONTRIBUTING.md and README prose.

Do not change these:

- identifiers, code, and code in backticks;
- quoted text from a standard, a log or a user;
- technical names (`BinaryHeap`, "Kalman filter", "open set") and technical verbs of the
  domain (`parse`, `serialize`, `allocate`, `panic`, `compile`). STE permits them. Use each
  one with one meaning only.

## The rules

| Rule | Do | Do not |
|---|---|---|
| One meaning per word | Use one verb for one action, every time. | Use "check", "verify" and "validate" for the same action. |
| One part of speech per word | "Do a check of the input." | "Input validation" in one place and "validates the input" in the next, for the same action. |
| Active voice | "The parser rejects empty input." | "Empty input is rejected." |
| Simple tenses | "Returns the index." "The function returned `None`." | "Has been returning", "will have been sorted". |
| No `-ing` forms | "Returns the value. The sign does not change." | "Returns the value, keeping its sign." |
| One idea per sentence | "Sorts the list. Then removes duplicates." | "Sorts the list and removes duplicates, which makes lookups faster." |
| Sentence length | 20 words or fewer for instructions, 25 or fewer for descriptions. | Chains of subordinate clauses. |
| Noun clusters | 3 words or fewer: "open set limit". | "maximum open set node count limit value". |
| No missing words | Keep the subject, the verb and the article. | "Panics if empty." in descriptive text. Write "Panics if the slice is empty." |
| Conditions first | "If the matrix is singular, returns `Err`." | "Returns `Err`, if it so happens that the matrix is singular." |
| Instructions are commands | "Call [`Grid::resize`] before the first tick." | "You may want to call `resize` before the first tick." |
| Paragraphs | One topic, 6 sentences or fewer. | Several topics in one paragraph. |
| Lists | Use a list for 3 or more steps or conditions. | A sequence in one long sentence. |
| No contractions | "does not", "cannot". | "doesn't", "can't". |
| Hedges | One at most, and only if it is true. | "This may possibly cause...". |

## Rust specifics

- **The summary line.** A doc comment starts with one sentence in the present tense, with
  the item as the subject: "Returns the cell at `pos`." "A rigid body in the physics step."
  The sentence ends with a full stop.
- **Sections.** Each `# Errors` entry is one sentence: the condition, then the result. "If
  `position` does not fit in a `u16`, returns [`Error::PositionOutOfRange`]."
- **`# Safety`.** Write each precondition as a command to the caller: "Make sure that `ptr`
  is not null." "Make sure that `len` elements after `ptr` are initialized."
- **`// SAFETY:`.** Write each reason as a statement of fact: "`idx` is less than
  `self.len()`. The loop condition makes sure of this."
- **`#[expect]` reasons and `expect` messages.** Give the invariant as a statement: "The
  queue is not empty. The `is_empty` check above makes sure of this."
- **Units and ranges.** Give the unit with each value: "Time in milliseconds after the
  start of the simulation." Give ranges with "from ... to ...": "Values from 0 to 1."
- **TODO comments.** Use a command: `// TODO: Remove this path after the 2.0 release.`

## Preferred words

These substitutions agree with STE practice. They are not the full dictionary. If a word
is not in this table, use the simplest common word and use it with one meaning.

| Use | Not |
|---|---|
| use | utilize, leverage, employ |
| do | perform, carry out, execute (except "execute" for code) |
| start, stop | initiate, commence, terminate, abort (except technical names) |
| get | obtain, acquire, retrieve (except technical names) |
| make sure | ensure, guarantee |
| before, after | prior to, subsequent to |
| to | in order to |
| about | approximately, around |
| enough | sufficient |
| more than, less than | exceeds, below, above (for values) |
| show | indicate, display (except technical names) |
| if | in the event that, in case |
| because | due to the fact that, since (for a reason) |
| also | additionally, furthermore |
| but | however (at the start of a sentence) |

## Examples

Before:

```rust
/// Utilizes the cached grid, recomputing neighbors if the dirty flag has been set,
/// and returns them, which avoids allocating on every tick.
```

After:

```rust
/// Returns the neighbors of `cell` from the cached grid.
///
/// If the dirty flag is set, this function calculates the neighbors again first. The
/// cache prevents an allocation on each tick.
```

Before:

```rust
// SAFETY: idx is always in bounds here since we checked it above
```

After:

```rust
// SAFETY: `idx` is less than `self.len()`. The guard above makes sure of this.
```

## Self-check

- Does a sentence have more than 20 words (instruction) or 25 words (description)?
- Does a sentence contain two instructions or two ideas?
- Is there a passive sentence that can name its actor?
- Is there an `-ing` form that is not part of a technical name?
- Does one action have two different verbs in the same document?

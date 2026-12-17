# CI (GitHub Actions)

Templates: `templates/.github/workflows/ci.yml`, `templates/.github/workflows/actions-lint.yml`
and `templates/.github/workflows/security.yml`.

## Layout

There is one job per check: `branch`, `fmt`, `clippy`, `style` (separators, README links,
typos, review index, mermaid), `doc`, `test` (OS matrix), `coverage`, `deny`, `msrv`,
`semver`, `fuzz` (build, fmt and clippy of the fuzz crate). CI deliberately does not run plain `task ci`. Separate jobs
fail separately, run in parallel, and each can be a required status check. The Taskfile
`ci` task mirrors the same steps for local use. Edit both together.

Adjust the template to the repo:

- No `fuzz/` directory: remove the `fuzz` job.
- Unpublished crates: semver-checks has no baseline for them. The `semver` job looks up each
  publishable library crate in the crates.io sparse index and checks only those with a
  release. It skips the check when none has one, so keep the job from the start.
- Binary-only crates: semver-checks only checks libraries, so drop the job.
- Platform-specific code: keep the OS matrix. Otherwise shrinking it to `ubuntu-latest` is fine.
- **Existing workflows:** add `ci.yml` next to them. Do not fold the template into a
  differently named file. Harden the existing workflows in place (permissions, pinning,
  `persist-credentials`), and keep every job, trigger and secret.
  - If an existing job duplicates a template job (for example `cargo test`), ask whether to
    drop the duplicate.
  - Keep user-specific test flags (for example `-- --test-threads=1`) in every test
    invocation: the Taskfile, the CI `test` and `coverage` jobs, and `publish-crates-io.yml`'s `verify`.
    nextest takes `--test-threads 1` directly.
  - Map an existing job to an existing task (a `docker` job to `task docker`). A job that
    has no task stays CI-only. Name it in the ci review topic.
  - The badge in `docs/readme.md` and the required checks use the real workflow file and
    job names.
- Binary-only crates: drop the `cargo test --doc` step (no library, no doctests).
- Tests: `NEXTEST_NO_TESTS: warn` keeps crates without tests from failing newer nextest.
- Remove the `style` steps that do not apply (review index, mermaid). `__MERMAID_CLI_VERSION__`:
  see `docs/automation.md`.

## Hardening rules (zizmor-clean)

- `permissions: {}` at the top, then the least privilege each job needs.
- Every `actions/checkout` sets `persist-credentials: false` (zizmor `artipacked`).
- **Pin every action to a full commit SHA** with the tag as a comment:
  `uses: actions/checkout@<40-hex> # v6.0.1`. Never write a SHA from memory. Run:

  ```sh
  python3 <skill>/scripts/pin-actions.py .github/workflows/*.yml
  ```

  The script (needs an authenticated `gh`) resolves each `owner/repo@ref` through `gh api` and rewrites it in place.
  It turns floating refs such as `@v6` into the most specific matching tag (`# v6.0.1`).
  It prints a note when a newer **major** exists. Read that release's notes, bump the
  template ref when it is safe, and re-pin.
- **`dtolnay/rust-toolchain` always uses `@master` with an explicit `toolchain:` input**
  (`stable`, `nightly`, or the MSRV). Its toolchain branches (`@stable`, `@1.85`) break
  Dependabot once pinned to a SHA, so never pin to them. The script rewrites
  `@stable` and older `@<sha> # stable` pins to `@<sha> # master` and moves the toolchain
  into `toolchain:`. An inline `with: { ... }` mapping is left alone, with a warning to add
  `toolchain:` by hand. `master` is a branch, not a tag, so zizmor's `ref-version-mismatch`
  flags the pin. The script appends `# zizmor: ignore[ref-version-mismatch]` to each
  rust-toolchain pin, and adds it to existing `# master` pins that lack it.
- Dependabot (`docs/supply-chain.md`) keeps the pinned SHAs current, and updates the comment too.
- No `pull_request_target` and no `${{ github.event.* }}` interpolation inside `run:`.
  Pass such values through `env:` instead.
- `concurrency` cancels superseded PR runs. It never cancels pushes to the main branch.

## actionlint and zizmor

`actions-lint.yml` runs both on every PR. It has no path filter, so both jobs can be
required checks. Locally: `task lint:actions`. It runs both through `uvx`
(`uvx --from actionlint-py actionlint`, `uvx zizmor`), so neither needs an install. Do not
install actionlint from snap: that build cannot read paths outside `$HOME` and fails with
`No project was found in any parent directories of "/var/lib/snapd/void"`.
The zizmor action runs in blocking mode (`advanced-security: false`), so findings fail the
job. `security.yml` runs it a second time in its default mode, which uploads SARIF to the
Security tab and does not fail. Keep both: one gates the merge, the other tracks alerts.

Fix zizmor findings; do not ignore them. If a finding is a genuine false positive, add an
inline `# zizmor: ignore[audit-name]` comment with a reason.

## Code scanning (`security.yml`)

Reporting, not gating. None of its jobs is a required status check, and the Taskfile has no
mirror for them (name them in the ci review topic as CI-only).

- `codeql`: CodeQL for `rust` and `actions`, both with `build-mode: none`.
- `clippy-sarif`: clippy without `-D warnings`, through `clippy-sarif` into the Security tab.
  The blocking clippy job stays in `ci.yml`. `shell: bash` gives the pipe `pipefail`, so a
  compile error still fails the step.
- `zizmor-sarif`: see above.
- `dependencies`: the SBOM and dependency submission (`docs/supply-chain.md`).
- Every `upload-sarif` call has its own `category`. Two uploads with one category overwrite
  each other.
- Code scanning needs a public repo, or GitHub Code Security on a private one. The scanning
  jobs skip private repos and fork PRs (no `security-events: write` token there). If the
  private repo has Code Security, drop the `private` condition. Without it, keep only the
  `dependencies` job.
- CodeQL **default setup** blocks uploads from an advanced workflow. Phase 6 turns it off
  when it is on: `gh api repos/__OWNER__/__REPO__/code-scanning/default-setup`.
- Existing `codeql.yml`: keep it, and drop the `codeql` job here instead.

Sources: https://docs.zizmor.sh/integrations/, https://github.com/zizmorcore/zizmor-action,
https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/uploading-a-sarif-file-to-github,
https://github.com/psastras/sarif-rs

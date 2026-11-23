#!/usr/bin/env python3
"""Regenerate the bundled MISRA-to-Rust reference docs from their open upstream sources.

Sources (clone them first, then pass the paths):

- Safety-Critical Rust Consortium coding guidelines, MIT OR Apache-2.0:
  https://github.com/rustfoundation/safety-critical-rust-coding-guidelines
- MISRust (MISRA C++:2023 to Rust classification), CC-BY-4.0:
  https://github.com/embedded-software-laboratory/MISRust

MISRA documents themselves are copyrighted and are never bundled; the outputs carry only
guideline numbers, categories and the upstream projects' own Rust assessments.

Usage:
    python3 scripts/sync-misra-refs.py --scrc <clone> --misrust <clone>
"""

import argparse
import csv
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://coding-guidelines.arewesafetycriticalyet.org"
SCRC_REPO = "https://github.com/rustfoundation/safety-critical-rust-coding-guidelines"
MISRUST_REPO = "https://github.com/embedded-software-laboratory/MISRust"
ADD6 = "https://misra.org.uk/app/uploads/2025/03/MISRA-C-2025-ADD6.pdf"

MISRUST_CLASSES = {
    "C1": "Not applicable: C++ standard library usage restriction",
    "C2": "Not applicable: C++ feature does not exist in Rust",
    "C3": "Can be dropped completely",
    "C4": "Still required (unsafe Rust)",
    "C5": "Rust-specific adaptation potentially required",
    "C6": "Still required (safe Rust)",
}


def head_sha(repo: Path) -> str:
    """Return the checked-out commit of `repo`, so outputs name the exact source revision."""
    return subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()


def inline_rst(text: str) -> str:
    """Convert the inline reStructuredText used upstream into Markdown."""
    text = re.sub(r"\s*:cite:`[^`]*`", "", text)
    text = re.sub(r"`([^`<]+?)\s*<([^>]+)>`__?", r"[\1](\2)", text)
    text = re.sub(r":(?:std|need|ref):`([^`]*)`", r"`\1`", text)
    return text.replace("``", "`").replace("\\_", "_").replace("<TODO>", "").strip()


def parse_guidelines(scrc: Path) -> dict[str, dict]:
    """Collect every guideline directive keyed by id, skipping upstream's example entries."""
    guidelines = {}
    for path in sorted((scrc / "src" / "coding-guidelines").rglob("*.rst*")):
        lines = path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            match = re.match(r"\.\. guideline:: (.+)", line)
            if not match or match.group(1).startswith("Example guideline"):
                continue

            entry = {"title": inline_rst(match.group(1)), "chapter": path.parent.name}
            j = i + 1
            while j < len(lines) and (opt := re.match(r"\s+:(\w+): ?(.*)", lines[j])):
                entry[opt.group(1)] = opt.group(2).strip()
                j += 1

            entry["summary"] = first_paragraph(lines, j)
            entry["url"] = f"{SITE}/coding-guidelines/{path.parent.name}/{path.stem}.html"
            if path.stem == "index" or path.name.endswith(".rst.inc"):
                entry["url"] = f"{SITE}/coding-guidelines/{path.parent.name}/index.html#{entry['id']}"
            guidelines[entry["id"]] = entry

    return guidelines


def first_paragraph(lines: list[str], start: int) -> str:
    """Return the first body paragraph after a directive's options, joined to one line."""
    i = start
    while i < len(lines) and not lines[i].strip():
        i += 1

    para = []
    while i < len(lines) and lines[i].strip() and not lines[i].strip().startswith(".."):
        para.append(lines[i].strip())
        i += 1

    return inline_rst(" ".join(para))


def parse_list_tables(path: Path) -> list[tuple[str, list[list[str]]]]:
    """Parse each titled `list-table` in an rst file into (title, rows) with the header row."""
    lines = path.read_text(encoding="utf-8").splitlines()
    tables, title, rows = [], None, None
    for i, line in enumerate(lines):
        if re.match(r"^-{5,}$", line) and i > 0 and lines[i - 1].startswith("Table"):
            title = lines[i - 1].strip()
        elif line.startswith(".. list-table::"):
            rows = []
            tables.append((title, rows))
        elif rows is not None and (cell := re.match(r"^   ([* ]) - ?(.*)$", line)):
            if cell.group(1) == "*":
                rows.append([])
            rows[-1].append(cell.group(2).strip())

    return tables


def resolve_need(cell: str, guidelines: dict[str, dict]) -> str:
    """Replace `:need:` references with a linked guideline title."""

    def link(match: re.Match) -> str:
        gid = match.group(1)
        g = guidelines.get(gid)
        return f"[{g['title']}]({g['url']})" if g else f"`{gid}`"

    return re.sub(r":need:`([^`]+)`", link, cell)


def md_cell(text: str) -> str:
    """Escape a value for a Markdown table cell."""
    return text.replace("|", "\\|").replace("<TODO>", "").replace("\n", " ")


def render_table(rows: list[list[str]], guidelines: dict[str, dict]) -> list[str]:
    """Render list-table rows as a Markdown table, keeping section rows as bold lines."""
    header, *body = rows
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for row in body:
        row = [md_cell(inline_rst(resolve_need(c, guidelines))) for c in row]
        row += [""] * (len(header) - len(row))
        out.append("| " + " | ".join(row) + " |")

    return out


def frontmatter_note(source_lines: list[str]) -> list[str]:
    """Header shared by the generated files: provenance and licensing."""
    return [
        "<!-- Generated by scripts/sync-misra-refs.py. Do not edit by hand. -->",
        "",
        *source_lines,
        "",
        "MISRA guideline texts are copyrighted by The MISRA Consortium and are not reproduced",
        "here: rows carry only guideline numbers and categories. Read the headline in the",
        f"standard, or in [MISRA C:2025 Addendum 6]({ADD6}) (free download).",
        "",
    ]


def write_guidelines(scrc: Path, sha: str, guidelines: dict[str, dict], out: Path) -> None:
    """Write the rust-style index of SCRC guidelines grouped by chapter."""
    lines = [
        "<!-- Generated by scripts/sync-misra-refs.py. Do not edit by hand. -->",
        "",
        "# Safety-Critical Rust coding guidelines (index)",
        "",
        f"Snapshot of the [Safety-Critical Rust Consortium coding guidelines]({SITE})",
        f"([source]({SCRC_REPO}/tree/{sha}), commit `{sha[:12]}`, {date.today()}),",
        "licensed MIT OR Apache-2.0, (c) The Coding Guidelines Subcommittee Contributors.",
        "Upstream is a draft (v0.1); follow the link for rationale and compliant examples.",
        "Several of these are stricter than this house style (the macro bans, for example):",
        "apply them only where the repository's assurance profile asks for them.",
        "",
    ]
    by_chapter: dict[str, list[dict]] = {}
    for g in guidelines.values():
        by_chapter.setdefault(g["chapter"], []).append(g)

    for chapter in sorted(by_chapter):
        lines += [f"## {chapter.replace('-', ' ').capitalize()}", ""]
        for g in sorted(by_chapter[chapter], key=lambda g: g["title"]):
            fields = (g.get("category"), g.get("decidability"), g.get("tags"))
            meta = ", ".join(v for v in fields if v and v != "<TODO>")
            lines += [f"- **[{g['title']}]({g['url']})** (`{g['id']}`; {meta})", ""]
            if g["summary"]:
                lines += [f"  {g['summary']}", ""]

    out.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def write_misra_c(scrc: Path, sha: str, guidelines: dict[str, dict], out: Path) -> None:
    """Write the MISRA C:2025 cross reference (SCRC's rendering of Addendum 6)."""
    src = scrc / "src/appendices/standards-matrices/misra-c-2025-mapping.rst"
    lines = ["# MISRA C:2025 applicability to Rust", ""] + frontmatter_note([
        f"Source: the SCRC [MISRA C:2025 cross reference]({SITE}/appendices/standards-matrices/misra-c-2025-mapping.html)",
        f"([source]({SCRC_REPO}/tree/{sha}), commit `{sha[:12]}`, {date.today()}), which follows",
        f"MISRA C:2025 Addendum 6. Licensed MIT OR Apache-2.0, (c) The Coding Guidelines",
        "Subcommittee Contributors.",
    ])
    for title, rows in parse_list_tables(src):
        lines += [f"## {title}", ""] + render_table(rows, guidelines) + [""]

    out.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def load_misrust(misrust: Path) -> dict[str, tuple[str, str]]:
    """Load MISRust's classification per MISRA C++ rule number: (class, assessment)."""
    rows = {}
    with open(misrust / "misra_cpp_rust_comparison_rules.csv", encoding="utf-8") as f:
        for rule, cls, note, *_ in csv.reader(f, delimiter=";"):
            rows[rule.strip()] = (cls.strip(), latex_to_md(note))

    return rows


def latex_to_md(text: str) -> str:
    """Strip the LaTeX markup MISRust uses in its assessments."""
    text = re.sub(r"\\url\{([^}]*)\}", r"<\1>", text)
    text = re.sub(r"\\texttt\{((?:[^{}]|\\[{}])*)\}", r"`\1`", text)
    text = re.sub(r"\\(?=[_#&%$])", "", text)
    text = re.sub(r"\\(?:textit|emph|textbf)\{([^}]*)\}", r"*\1*", text)
    text = text.replace("\\Cpp", "C++")
    return " ".join(text.split())


def write_misra_cpp(
    scrc: Path, sha: str, misrust: Path, msha: str, guidelines: dict[str, dict], out: Path
) -> None:
    """Write the MISRA C++:2023 cross reference with MISRust's classification merged in."""
    src = scrc / "src/appendices/standards-matrices/misra-cpp-2023-mapping.rst"
    classes = load_misrust(misrust)
    lines = ["# MISRA C++:2023 applicability to Rust", ""] + frontmatter_note([
        f"Sources: the SCRC [MISRA C++:2023 cross reference]({SITE}/appendices/standards-matrices/misra-cpp-2023-mapping.html)",
        f"([source]({SCRC_REPO}/tree/{sha}), commit `{sha[:12]}`), MIT OR Apache-2.0, (c) The",
        "Coding Guidelines Subcommittee Contributors; and the MISRust classification",
        f"([source]({MISRUST_REPO}/tree/{msha}), commit `{msha[:12]}`; Molz et al.,",
        "[arXiv:2605.23490](https://arxiv.org/abs/2605.23490)), CC-BY-4.0. Generated",
        f"{date.today()}. The MISRust column is added; the assessments below the tables are",
        "MISRust's own words with LaTeX markup removed.",
        "",
        "MISRust classes: " + "; ".join(f"{k} = {v}" for k, v in MISRUST_CLASSES.items()) + ".",
    ])
    for title, rows in parse_list_tables(src):
        rows = [rows[0] + ["MISRust"]] + [
            r + [classes.get(r[0].removeprefix("Rule ").removeprefix("Dir ").strip(), ("", ""))[0]] for r in rows[1:]
        ]
        lines += [f"## {title}", ""] + render_table(rows, guidelines) + [""]

    lines += ["## MISRust assessments for rules that still apply (C4, C5, C6)", ""]
    for rule, (cls, note) in sorted(classes.items(), key=lambda kv: [int(p) for p in kv[0].split(".")]):
        if cls in ("C4", "C5", "C6"):
            lines += [f"- **Rule {rule}** ({cls}): {note}", ""]

    out.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> None:
    """Parse arguments and regenerate all bundled reference files."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scrc", type=Path, required=True, help="clone of the SCRC guidelines")
    parser.add_argument("--misrust", type=Path, required=True, help="clone of MISRust")
    args = parser.parse_args()

    sha, msha = head_sha(args.scrc), head_sha(args.misrust)
    guidelines = parse_guidelines(args.scrc)
    if not guidelines:
        sys.exit("error: no guidelines found; is --scrc a clone of the SCRC repository?")

    misra = ROOT / "skills/harden-rust/docs/misra"
    misra.mkdir(exist_ok=True)
    write_guidelines(args.scrc, sha, guidelines, ROOT / "skills/rust-style/docs/scrc-guidelines.md")
    write_misra_c(args.scrc, sha, guidelines, misra / "misra-c-2025.md")
    write_misra_cpp(args.scrc, sha, args.misrust, msha, guidelines, misra / "misra-cpp-2023.md")
    print(f"{len(guidelines)} guidelines; SCRC {sha[:12]}, MISRust {msha[:12]}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Check README claims and optionally report actual bytes, hashes and pages.

PDF pagination and size depend on fonts. Use the intended CI artifacts for
full checks or explicit --update-readme; --sizes-only measures HTML locally.
Reports survive mismatches, and checks never rewrite README without the flag.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# doc, how the PDF sheet count is claimed, how the HTML size is claimed
CLAIMS = [
    ("README.md",
     re.compile(r"PDF（(\d+) 页 / [\d.]+ MB）"),
     re.compile(r"单文件 HTML（([\d.]+) MB）")),
]


def pages(pdf: Path) -> int:
    import fitz  # PyMuPDF, already a book-build dependency
    doc = fitz.open(str(pdf))
    try:
        return doc.page_count
    finally:
        doc.close()


def main(dist: Path, sizes_only: bool = False, *, report_dir: Path | None = None,
         summary: Path | None = None, update_readme: bool = False) -> int:
    """Compare the README to `dist`.

    `sizes_only` drops the page counts, which follow the installed CJK face: a
    Windows build with Microsoft YaHei runs longer than CI's Noto CJK, so a
    local runner can only hold the HTML sizes, the one claim that is the same
    on every machine.
    """
    if sizes_only and update_readme:
        raise ValueError("--update-readme requires full PDF and HTML measurements")
    bad, missing, measured, replacements = [], [], {}, []
    for doc, pdf_rx, html_rx in CLAIMS:
        readme = (ROOT / doc).read_text(encoding="utf-8")
        updated = readme

        m = pdf_rx.search(readme)
        if not m or len(pdf_rx.findall(readme)) != 1:
            missing.append(f"{doc}: expected exactly one PDF claim; "
                           "check the wording and duplicate claims")
        elif sizes_only:
            print(f"  {doc}: page counts not measured (font-dependent)")
        else:
            claimed = int(m.group(1))
            pdf = dist / "yuyu-agent-harness-zh.pdf"
            if not pdf.exists():
                missing.append(f"{pdf.name}: no PDF here — run "
                               "`python scripts/bookctl.py build --lang zh --pdf` "
                               "or point this script at the CI artifact dir")
            else:
                try:
                    got = pages(pdf)
                    if got < 1:
                        raise ValueError("PDF has no pages")
                    measured[pdf.name] = file_measurement(pdf) | {"pages": got}
                except (OSError, RuntimeError, ValueError) as exc:
                    missing.append(f"{pdf.name}: cannot measure PDF: {exc}")
                else:
                    actual = f"PDF（{got} 页 / {measured[pdf.name]['mb']} MB）"
                    print(f"  {doc}: {pdf.name} has {got} pages, README says "
                          f"{claimed}  [{'ok' if got == claimed else 'STALE'}]")
                    if got != claimed:
                        bad.append(f"{doc}: the book prints {got} pages, "
                                   f"the README says {claimed}")
                    if actual != m.group(0) and got == claimed:
                        bad.append(f"{doc}: PDF size differs; measured {actual}")
                    updated = pdf_rx.sub(lambda _m: actual, updated)

        m = html_rx.search(readme)
        if not m or len(html_rx.findall(readme)) != 1:
            missing.append(f"{doc}: expected exactly one HTML size claim; "
                           "check the wording and duplicate claims")
        else:
            claimed = m.group(1)
            html = dist / "yuyu-agent-harness-zh.html"
            if not html.exists():
                missing.append(f"{html.name}: no HTML here — build the "
                               "book first")
            else:
                try:
                    measured[html.name] = file_measurement(html)
                    if not measured[html.name]["bytes"]:
                        raise ValueError("HTML is empty")
                except (OSError, ValueError) as exc:
                    missing.append(f"{html.name}: cannot measure HTML: {exc}")
                else:
                    got = measured[html.name]["mb"]
                    print(f"  {doc}: {html.name} is {got} MB, README says "
                          f"{claimed}  [{'ok' if got == claimed else 'STALE'}]")
                    if got != claimed:
                        bad.append(f"{doc}: the reader HTML is {got} MB, "
                                   f"the README says {claimed}")
                    updated = html_rx.sub(lambda _m: f"单文件 HTML（{got} MB）", updated)
        replacements.append((doc, readme, updated))

    changed = []
    if update_readme and not missing:
        for doc, original, updated in replacements:
            if original != updated:
                path = ROOT / doc
                # Keep the checkout's newline convention, including on Windows.
                newline = "\r\n" if b"\r\n" in path.read_bytes() else "\n"
                path.write_bytes(updated.replace("\n", newline).encode("utf-8"))
                changed.append(doc)
        bad = []

    report = {"schema_version": 1, "status": "failed" if missing or bad else "passed",
              "mode": "sizes-only" if sizes_only else "full", "artifacts": measured,
              "errors": missing + bad, "updated": changed,
              "suggested_claims": [] if missing else [
                  {"document": doc, "pdf": pdf_rx.search(updated).group(0),
                   "html": html_rx.search(updated).group(0)}
                  for (doc, _original, updated), (_doc, pdf_rx, html_rx)
                  in zip(replacements, CLAIMS) if not sizes_only]}
    markdown = report_markdown(report)
    if report_dir:
        report_dir.mkdir(parents=True, exist_ok=True)
        (report_dir / "artifact-claims.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (report_dir / "artifact-claims.md").write_text(markdown, encoding="utf-8")
    if summary:
        with summary.open("a", encoding="utf-8") as stream:
            stream.write(markdown)

    if missing:
        print("\n".join(["cannot check README's artifact claims:"] + missing))
        return 1
    if bad:
        print("\n".join(["README's artifact claims are stale:"] + bad))
        return 1
    print("README matches measured HTML size (PDF not measured)" if sizes_only else
          "README matches the build: page counts and file sizes")
    return 0


def file_measurement(path: Path) -> dict:
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    size = path.stat().st_size
    return {"bytes": size, "mb": f"{size / 1e6:.1f}", "sha256": digest}


def report_markdown(report: dict) -> str:
    lines = ["## Book artifact measurements", "", f"Status: **{report['status']}** "
             f"({report['mode']}; measured files, not a release approval).", "",
             "| File | Bytes | MB | Pages |", "| --- | ---: | ---: | ---: |"]
    for name, value in report["artifacts"].items():
        lines.append(f"| {name} | {value['bytes']} | {value['mb']} | {value.get('pages', 'unmeasured')} |")
    lines += ["", "### README replacements", ""]
    for item in report["suggested_claims"]:
        lines.append(f"- `{item['document']}`: {item['html']} · {item['pdf']}")
    if not report["suggested_claims"]:
        lines.append("No complete replacement: a measurement or claim is missing, or PDF was skipped.")
    if report["errors"]:
        lines += ["", "### Validation errors", "", "```text", *report["errors"], "```"]
    if report["updated"]:
        lines += ["", "Updated: " + ", ".join(report["updated"])]
    lines += ["", "Use the intended CI artifact directory to update the README without rendering again:",
              "", "```bash", "python scripts/check_artifact_claims.py <CI-artifact-dir> --update-readme",
              "```", "", "Page count and PDF size depend on the build fonts; review the diff before committing.", ""]
    return "\n".join(lines)


def cli(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path, nargs="?", default=ROOT / "yuyu-book/dist")
    parser.add_argument("--sizes-only", action="store_true")
    parser.add_argument("--report-dir", type=Path)
    parser.add_argument("--summary", type=Path, help="append Markdown to GITHUB_STEP_SUMMARY")
    parser.add_argument("--update-readme", action="store_true",
                        help="explicitly replace README claims using complete measurements")
    args = parser.parse_args(argv)
    if args.sizes_only and args.update_readme:
        parser.error("--update-readme cannot be combined with --sizes-only")
    return main(args.dist, args.sizes_only, report_dir=args.report_dir,
                summary=args.summary, update_readme=args.update_readme)


if __name__ == "__main__":
    sys.exit(cli())

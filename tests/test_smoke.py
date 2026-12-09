#!/usr/bin/env python3
"""Automated repository, manifest, privacy, and end-to-end script smoke test suite."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "ai-book-speedrun"
SCRIPTS_DIR = SKILL_DIR / "scripts"

ALLOWED_PLUGIN_KEYS = {
    "name",
    "displayName",
    "version",
    "description",
    "logo",
    "author",
    "homepage",
    "repository",
    "suggestedPrompts",
    "disabled",
}


def run_checked(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if proc.returncode != 0:
        raise AssertionError(
            f"Command failed ({proc.returncode}): {' '.join(cmd)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc.stdout


def test_manifests_and_skill_frontmatter() -> None:
    plugin = json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))
    unknown = set(plugin.keys()) - ALLOWED_PLUGIN_KEYS
    assert not unknown, f"Unknown top-level plugin.json keys: {unknown}"
    assert plugin["name"] == "ai-reading-kit-zh"
    assert (REPO_ROOT / plugin["logo"]).is_file(), "Missing plugin logo file"
    assert len(plugin.get("suggestedPrompts", [])) == 3, "Expected exactly 3 suggestedPrompts"

    for eval_file in ("evals/evals.json", "evals/trigger-eval.json"):
        data = json.loads((REPO_ROOT / eval_file).read_text(encoding="utf-8"))
        assert data, f"Empty eval file: {eval_file}"

    skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---", skill_md, re.S)
    assert m, "Missing YAML frontmatter in SKILL.md"
    fm = m.group(1)
    assert "name: ai-book-speedrun" in fm
    m_desc = re.search(r"description:\s*>-\n((?:  .*(?:\n|$))+)", fm)
    assert m_desc, "Missing folded description in SKILL.md"
    desc = " ".join(line.strip() for line in m_desc.group(1).splitlines())
    assert desc.startswith("Use when"), f"Description should start with 'Use when': {desc}"
    assert len(desc) <= 500, f"Description too long ({len(desc)} chars)"
    assert len(skill_md.splitlines()) <= 500, "SKILL.md exceeds 500 lines"
    print("[PASS] Manifests, evals JSON, and SKILL.md frontmatter")


def test_privacy_and_placeholders() -> None:
    forbidden = [
        (re.compile(r"/home/[a-zA-Z0-9_-]+/"), "hardcoded /home/<user>/ path"),
        (re.compile(r"<your-github-"), "unreplaced GitHub placeholder"),
    ]
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in {".git", "__pycache__"} for part in path.parts):
            continue
        if path == Path(__file__).resolve():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern, label in forbidden:
            assert not pattern.search(text), f"Found {label} in {path.relative_to(REPO_ROOT)}"
    print("[PASS] Zero hardcoded user paths or unresolved placeholders")


def _write_sample_pdf(path: Path) -> None:
    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 6 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 7 0 R >>\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]
    s1 = b"BT /F1 14 Tf 72 720 Td (Contents) Tj 0 -24 Td (Chapter 1 Systems Thinking ...... 2) Tj ET"
    s2 = b"BT /F1 12 Tf 72 720 Td (Chapter 1 Systems Thinking: elements, interconnections, purpose.) Tj ET"
    objs.append(f"6 0 obj\n<< /Length {len(s1)} >>\nstream\n".encode() + s1 + b"\nendstream\nendobj\n")
    objs.append(f"7 0 obj\n<< /Length {len(s2)} >>\nstream\n".encode() + s2 + b"\nendstream\nendobj\n")

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(pdf))
        pdf.extend(obj)
    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode())
    pdf.extend(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode())
    path.write_bytes(bytes(pdf))


def _write_sample_epub(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(
            "META-INF/container.xml",
            '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
            '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>',
        )
        zf.writestr(
            "OEBPS/content.opf",
            '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="2.0">'
            '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Demo EPUB</dc:title><dc:creator>Author</dc:creator></metadata>'
            '<manifest><item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>'
            '<item id="c1" href="ch1.xhtml" media-type="application/xhtml+xml"/></manifest>'
            '<spine toc="ncx"><itemref idref="c1"/></spine></package>',
        )
        zf.writestr(
            "OEBPS/toc.ncx",
            '<?xml version="1.0"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/">'
            '<navMap><navPoint id="p1"><navLabel><text>Chapter 1 Overview</text></navLabel>'
            '<content src="ch1.xhtml"/></navPoint></navMap></ncx>',
        )
        zf.writestr("OEBPS/ch1.xhtml", "<html><body><h1>Chapter 1 Overview</h1><p>Body text.</p></body></html>")


def test_scripts_end_to_end() -> None:
    with tempfile.TemporaryDirectory(prefix="ai-reading-kit-test-") as td:
        tmp = Path(td)
        pdf_file = tmp / "demo.pdf"
        epub_file = tmp / "demo.epub"
        md_file = tmp / "demo.md"
        _write_sample_pdf(pdf_file)
        _write_sample_epub(epub_file)
        md_file.write_text("# Demo Book\n## 第一章 导论\n内容段落。\n", encoding="utf-8")

        out_pdf = run_checked([sys.executable, str(SCRIPTS_DIR / "extract_book.py"), "inspect", str(pdf_file)])
        assert "Chapter 1 Systems Thinking" in out_pdf
        chunk_pdf = run_checked(
            [sys.executable, str(SCRIPTS_DIR / "extract_book.py"), "chunk", str(pdf_file), "--start", "2", "--end", "2"]
        )
        assert "interconnections" in chunk_pdf

        out_epub = run_checked([sys.executable, str(SCRIPTS_DIR / "extract_book.py"), "inspect", str(epub_file)])
        assert "Demo EPUB" in out_epub
        chunk_epub = run_checked(
            [sys.executable, str(SCRIPTS_DIR / "extract_book.py"), "chunk", str(epub_file), "--start", "1", "--end", "1"]
        )
        assert "Body text." in chunk_epub

        out_md = run_checked([sys.executable, str(SCRIPTS_DIR / "extract_book.py"), "inspect", str(md_file)])
        assert "第一章 导论" in out_md

        book_dir = tmp / "archive" / "demo-book"
        book_dir.mkdir(parents=True)
        mm_md = book_dir / "02-mindmap.md"
        mm_md.write_text(
            "---\ntitle: 测试导图\nmarkmap:\n  colorFreezeLevel: 2\n  maxWidth: 300\n---\n"
            "# 测试书籍 :: 核心命题\n## 第一章 概念\n- 要点一 :: 详细解释\n",
            encoding="utf-8",
        )
        mm_html = book_dir / "02-mindmap.html"
        run_checked([sys.executable, str(SCRIPTS_DIR / "build_mindmap.py"), str(mm_md), "-o", str(mm_html)])
        mm_text = mm_html.read_text(encoding="utf-8")
        assert "svg" in mm_text and "详细解释" in mm_text
        assert not re.search(r'<script[^>]+src=["\']https?://', mm_text)
        assert not re.search(r'<link[^>]+href=["\']https?://', mm_text)

        (book_dir / "01-handbook.html").write_text("<!DOCTYPE html><html><body>Handbook</body></html>", encoding="utf-8")
        (book_dir / "03-quest-game.html").write_text("<!DOCTYPE html><html><body>Game</body></html>", encoding="utf-8")

        run_checked(
            [
                sys.executable,
                str(SCRIPTS_DIR / "archive_index.py"),
                "--archive-root",
                str(tmp / "archive"),
                "--slug",
                "demo-book",
                "--title",
                "测试书籍",
                "--author",
                "测试作者",
                "--subtitle",
                "副标题",
                "--takeaway",
                "核心结论",
                "--tags",
                "测试,思维",
            ]
        )
        for rel in ("bookshelf.html", "metadata.json", "demo-book/index.html"):
            p = tmp / "archive" / rel
            assert p.is_file() and p.stat().st_size > 100, f"Missing or tiny output: {rel}"

    print("[PASS] extract_book.py (PDF/EPUB/MD), build_mindmap.py, and archive_index.py")


def main() -> int:
    test_manifests_and_skill_frontmatter()
    test_privacy_and_placeholders()
    test_scripts_end_to_end()
    print("ALL SMOKE TESTS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

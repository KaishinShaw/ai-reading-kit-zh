#!/usr/bin/env python3
"""Extract metadata, table of contents (TOC), and paginated/chapter chunks from books.

Supports PDF (via pdfinfo/pdftotext), EPUB (via stdlib zipfile + XML), and Markdown/TXT.
Zero third-party Python dependencies.
"""

from __future__ import annotations

import argparse
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._chunks: list[str] = []
        self._skip = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self._skip = True
        elif tag in {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr"}:
            self._chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self._skip = False
        elif tag in {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6"}:
            self._chunks.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self._chunks.append(data)

    def get_text(self) -> str:
        raw = html.unescape("".join(self._chunks))
        raw = re.sub(r"[ \t]+\n", "\n", raw)
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        return raw.strip()


TOC_LINE_RE = re.compile(
    r"^\s*(?:"
    r"第[一二三四五六七八九十百零0-9]+[篇部卷章节回讲课].*|"
    r"(?:Part|PART|Chapter|CHAPTER|Section|SECTION|Appendix|APPENDIX)\s+[0-9IVXivx]+.*|"
    r"(?:序言|前言|导言|引言|目录|结语|尾声|后记|附录|致谢|Preface|Foreword|Introduction|Contents|Conclusion|Epilogue).*|"
    r"[0-9]+(?:\.[0-9]+){0,2}\s+\S+.*|"
    r".{2,48}?[\.·…\s]{3,}[0-9]{1,4}\s*$"
    r")"
)


def _run_cmd(cmd: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.returncode, proc.stdout, proc.stderr


def inspect_pdf(path: Path, toc_pages: int = 20) -> dict:
    if not shutil.which("pdfinfo") or not shutil.which("pdftotext"):
        raise RuntimeError(
            "Missing `pdfinfo` or `pdftotext` (poppler-utils). "
            "Install poppler-utils or use Antigravity read_file / python pypdf."
        )

    rc, out, err = _run_cmd(["pdfinfo", str(path)])
    if rc != 0:
        raise RuntimeError(f"pdfinfo failed: {err.strip()}")

    meta: dict[str, str | int] = {"format": "pdf", "path": str(path.resolve())}
    for line in out.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            key = k.strip().lower().replace(" ", "_")
            val = v.strip()
            if key in {"title", "author", "subject", "creator", "producer", "pages"}:
                meta[key] = int(val) if key == "pages" and val.isdigit() else val

    pages = int(meta.get("pages", 0) or 0)
    scan_end = min(pages, toc_pages) if pages else toc_pages
    rc2, front_text, _ = _run_cmd(["pdftotext", "-f", "1", "-l", str(scan_end), str(path), "-"])
    toc_candidates: list[str] = []
    if rc2 == 0 and front_text:
        seen: set[str] = set()
        for raw_line in front_text.splitlines():
            line = re.sub(r"\s+", " ", raw_line).strip()
            if 2 <= len(line) <= 100 and TOC_LINE_RE.match(line):
                if line not in seen:
                    seen.add(line)
                    toc_candidates.append(line)
                    if len(toc_candidates) >= 120:
                        break

    # Detect whether PDF is scanned (very little extractable text)
    sample_len = len(re.sub(r"\s+", "", front_text or ""))
    meta["scanned_warning"] = sample_len < 150 and pages > 2
    meta["toc_candidates"] = toc_candidates
    meta["front_preview"] = (front_text or "")[:3000].strip()
    return meta


def chunk_pdf(path: Path, start_page: int, end_page: int) -> str:
    if not shutil.which("pdftotext"):
        raise RuntimeError("Missing `pdftotext` (poppler-utils).")
    rc, out, err = _run_cmd(
        ["pdftotext", "-f", str(start_page), "-l", str(end_page), str(path), "-"]
    )
    if rc != 0:
        raise RuntimeError(f"pdftotext failed: {err.strip()}")
    return out.strip()


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _read_epub_structure(path: Path) -> tuple[dict, list[tuple[str, str]], list[str]]:
    meta: dict = {"format": "epub", "path": str(path.resolve())}
    toc_items: list[tuple[str, str]] = []
    spine_files: list[str] = []

    with zipfile.ZipFile(path, "r") as zf:
        container_xml = zf.read("META-INF/container.xml")
        c_root = ET.fromstring(container_xml)
        opf_path = ""
        for elem in c_root.iter():
            if _strip_ns(elem.tag) == "rootfile" and elem.attrib.get("full-path"):
                opf_path = elem.attrib["full-path"]
                break
        if not opf_path:
            raise RuntimeError("Invalid EPUB: missing rootfile in META-INF/container.xml")

        opf_dir = os.path.dirname(opf_path)
        opf_root = ET.fromstring(zf.read(opf_path))

        manifest: dict[str, tuple[str, str]] = {}
        nav_href = ""
        ncx_href = ""
        for elem in opf_root.iter():
            t = _strip_ns(elem.tag)
            if t == "title" and elem.text and "title" not in meta:
                meta["title"] = elem.text.strip()
            elif t == "creator" and elem.text and "author" not in meta:
                meta["author"] = elem.text.strip()
            elif t == "language" and elem.text and "language" not in meta:
                meta["language"] = elem.text.strip()
            elif t == "item":
                item_id = elem.attrib.get("id", "")
                href = elem.attrib.get("href", "")
                props = elem.attrib.get("properties", "")
                mtype = elem.attrib.get("media-type", "")
                full = os.path.normpath(os.path.join(opf_dir, href)).replace("\\", "/")
                manifest[item_id] = (full, mtype)
                if "nav" in props.split():
                    nav_href = full
                if mtype == "application/x-dtbncx+xml":
                    ncx_href = full

        for elem in opf_root.iter():
            if _strip_ns(elem.tag) == "itemref":
                idref = elem.attrib.get("idref", "")
                if idref in manifest:
                    spine_files.append(manifest[idref][0])

        if ncx_href and ncx_href in zf.namelist():
            ncx_root = ET.fromstring(zf.read(ncx_href))
            for np in ncx_root.iter():
                if _strip_ns(np.tag) == "navPoint":
                    label = ""
                    src = ""
                    for child in np:
                        ct = _strip_ns(child.tag)
                        if ct == "navLabel":
                            for sub in child.iter():
                                if _strip_ns(sub.tag) == "text" and sub.text:
                                    label = sub.text.strip()
                        elif ct == "content":
                            src = child.attrib.get("src", "")
                    if label:
                        toc_items.append((label, src))
        elif nav_href and nav_href in zf.namelist():
            nav_text = zf.read(nav_href).decode("utf-8", errors="replace")
            for m in re.finditer(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", nav_text, re.S):
                label = re.sub(r"<[^>]+>", "", m.group(2)).strip()
                if label:
                    toc_items.append((html.unescape(label), m.group(1)))

    meta["chapters_count"] = len(spine_files)
    meta["toc"] = [label for label, _ in toc_items[:150]]
    return meta, toc_items, spine_files


def inspect_text(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    headings: list[str] = []
    for idx, line in enumerate(lines, 1):
        s = line.strip()
        if s.startswith("#") or TOC_LINE_RE.match(s):
            headings.append(f"L{idx}: {s[:100]}")
            if len(headings) >= 120:
                break
    return {
        "format": path.suffix.lstrip(".").lower() or "text",
        "path": str(path.resolve()),
        "chars": len(text),
        "lines": len(lines),
        "toc_candidates": headings,
        "preview": text[:2500].strip(),
    }


def chunk_epub(path: Path, start_idx: int, end_idx: int) -> str:
    _, _, spine_files = _read_epub_structure(path)
    out_parts: list[str] = []
    with zipfile.ZipFile(path, "r") as zf:
        for i in range(max(1, start_idx), min(len(spine_files), end_idx) + 1):
            fname = spine_files[i - 1]
            if fname in zf.namelist():
                parser = _TextExtractor()
                parser.feed(zf.read(fname).decode("utf-8", errors="replace"))
                out_parts.append(f"=== Spine #{i}: {fname} ===\n{parser.get_text()}")
    return "\n\n".join(out_parts)


def chunk_text(path: Path, start_line: int, end_line: int) -> str:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    sliced = lines[max(0, start_line - 1) : end_line]
    return "\n".join(sliced)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inspect book metadata/TOC and extract clean slices from PDF, EPUB, or TXT/MD."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_inspect = sub.add_parser("inspect", help="Inspect book metadata, TOC candidates, and preview")
    p_inspect.add_argument("file", help="Path to PDF, EPUB, MD, or TXT book file")
    p_inspect.add_argument("--toc-pages", type=int, default=20, help="Front pages to scan for PDF TOC")
    p_inspect.add_argument("--json", action="store_true", help="Output machine-readable JSON")

    p_chunk = sub.add_parser("chunk", help="Extract a page/chapter/line slice of text")
    p_chunk.add_argument("file", help="Path to PDF, EPUB, MD, or TXT book file")
    p_chunk.add_argument("--start", type=int, default=1, help="Start page (PDF), spine index (EPUB), or line (TXT)")
    p_chunk.add_argument("--end", type=int, default=20, help="End page (PDF), spine index (EPUB), or line (TXT)")
    p_chunk.add_argument("--max-chars", type=int, default=35000, help="Maximum characters to print")

    args = parser.parse_args()
    path = Path(args.file).expanduser()
    if not path.is_file():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 2

    ext = path.suffix.lower()
    try:
        if args.cmd == "inspect":
            if ext == ".pdf":
                info = inspect_pdf(path, toc_pages=args.toc_pages)
            elif ext == ".epub":
                info, _, _ = _read_epub_structure(path)
            else:
                info = inspect_text(path)

            if args.json:
                print(json.dumps(info, ensure_ascii=False, indent=2))
            else:
                print(f"# Book Inspect: {path.name}")
                for k in ("format", "title", "author", "pages", "chapters_count", "chars", "lines", "scanned_warning"):
                    if k in info:
                        print(f"- {k}: {info[k]}")
                toc = info.get("toc") or info.get("toc_candidates") or []
                print(f"\n## TOC / Structure Candidates ({len(toc)})")
                for item in toc[:80]:
                    print(f"- {item}")
                preview = info.get("front_preview") or info.get("preview") or ""
                if preview:
                    print("\n## Front Preview (first 1200 chars)")
                    print(preview[:1200])
            return 0

        if args.cmd == "chunk":
            if ext == ".pdf":
                text = chunk_pdf(path, args.start, args.end)
            elif ext == ".epub":
                text = chunk_epub(path, args.start, args.end)
            else:
                text = chunk_text(path, args.start, args.end)
            if len(text) > args.max_chars:
                text = text[: args.max_chars] + f"\n\n... [truncated at {args.max_chars} chars]"
            print(text)
            return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

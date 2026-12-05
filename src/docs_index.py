"""Read FCA reports, meeting minutes and rules docs; simple keyword search (Phase 5).

All three folders hold PDFs (plus one .md in rules/). Text is extracted with pypdf
and cached in cache/docs_text.json (re-extracted when a file's size or mtime changes).
Used to check Grok Bot output against the source text (quotes, ratings).

  python -m src.docs_index               -> list documents
  python -m src.docs_index "boiler"      -> keyword search
"""
from __future__ import annotations

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

from pypdf import PdfReader

from src.db import REPO_ROOT, data_dir

FOLDERS = {
    "fca_reports": "docs/SIMULATED_fca_reports",
    "meeting_minutes": "docs/SIMULATED_meeting_minutes",
    "rules": "rules",
}
CACHE_FILE = REPO_ROOT / "cache" / "docs_text.json"


def list_docs() -> dict[str, list[Path]]:
    base = data_dir()
    return {k: sorted(p for p in (base / v).glob("*") if p.suffix.lower() in (".pdf", ".md", ".txt"))
            for k, v in FOLDERS.items()}


def _extract(path: Path) -> list[str]:
    """Text per page."""
    if path.suffix.lower() == ".pdf":
        return [(p.extract_text() or "") for p in PdfReader(path).pages]
    return [path.read_text(encoding="utf-8")]


@lru_cache(maxsize=None)
def all_text() -> dict[str, dict]:
    """{file name: {"folder", "pages": [...]}} for every document, using the on-disk cache."""
    cached = {}
    if CACHE_FILE.exists():
        try:
            cached = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            cached = {}
    out, changed = {}, False
    for folder, paths in list_docs().items():
        for p in paths:
            st = p.stat()
            stamp = f"{st.st_size}:{int(st.st_mtime)}"
            hit = cached.get(p.name)
            if hit and hit.get("stamp") == stamp:
                out[p.name] = hit
            else:
                out[p.name] = {"folder": folder, "stamp": stamp, "pages": _extract(p)}
                changed = True
    if changed:
        CACHE_FILE.parent.mkdir(exist_ok=True)
        CACHE_FILE.write_text(json.dumps(out), encoding="utf-8")
    return out


def doc_text(file_name: str) -> str | None:
    d = all_text().get(file_name)
    return "\n".join(d["pages"]) if d else None


def normalize(s: str) -> str:
    """Lower-case, straight quotes, single spaces: for 'does this quote appear in the source' checks."""
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    return re.sub(r"\s+", " ", s).strip().lower()


def search(query: str, folder: str | None = None, max_hits: int = 20) -> list[dict]:
    """Case-insensitive keyword search. Every word must appear on the page."""
    words = [w.lower() for w in query.split() if w]
    hits = []
    for name, d in all_text().items():
        if folder and d["folder"] != folder:
            continue
        for i, page in enumerate(d["pages"], 1):
            low = page.lower()
            if all(w in low for w in words):
                pos = low.find(words[0])
                snippet = re.sub(r"\s+", " ", page[max(0, pos - 80): pos + 160]).strip()
                hits.append({"file": name, "folder": d["folder"], "page": i, "snippet": snippet})
                if len(hits) >= max_hits:
                    return hits
    return hits


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 1:
        for h in search(" ".join(sys.argv[1:])):
            print(f"{h['file']} p.{h['page']}: ...{h['snippet']}...")
    else:
        for folder, paths in list_docs().items():
            texts = all_text()
            chars = sum(len(doc_text(p.name) or "") for p in paths)
            print(f"{folder}: {len(paths)} files, {chars:,} chars extracted")

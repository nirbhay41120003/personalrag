"""Document loaders for .txt, .md, .pdf, .csv, .json with preprocessing."""

import json
import csv
import re
import logging
from pathlib import Path
from typing import List, Dict

from pypdf import PdfReader

logger = logging.getLogger(__name__)


# ── Text Cleaning ─────────────────────────────────────────────────────────────

def clean_text(text: str) -> str:
    """Normalize whitespace, fix encoding artifacts, remove junk."""
    text = text.replace("\x00", "")
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# ── File Loaders ──────────────────────────────────────────────────────────────

def _load_text_file(path: Path) -> str:
    return clean_text(path.read_text(encoding="utf-8", errors="ignore"))


def _load_pdf_file(path: Path) -> str:
    parts: list[str] = []
    try:
        reader = PdfReader(str(path))
        for page_num, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            if text.strip():
                parts.append(f"[Page {page_num + 1}]\n{text}")
    except Exception as e:
        logger.exception("Failed to read PDF %s: %s", path, e)
    return clean_text("\n".join(parts))


def _load_csv_file(path: Path) -> str:
    rows: list[str] = []
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames:
                return ""
            rows.append(" | ".join(reader.fieldnames))
            rows.append("-" * 80)
            for row in reader:
                rows.append(" | ".join(str(v or "") for v in row.values()))
    except Exception as e:
        logger.exception("Failed to read CSV %s: %s", path, e)
    return clean_text("\n".join(rows))


def _load_json_file(path: Path) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            data = json.load(f)
        if isinstance(data, list):
            parts = []
            for i, item in enumerate(data):
                if isinstance(item, dict):
                    parts.append(
                        f"Item {i + 1}: "
                        + ", ".join(f"{k}: {v}" for k, v in item.items())
                    )
                else:
                    parts.append(f"Item {i + 1}: {item}")
            return clean_text("\n".join(parts))
        elif isinstance(data, dict):
            return clean_text("\n".join(_format_dict_lines(data)))
        return str(data)
    except Exception as e:
        logger.exception("Failed to read JSON %s: %s", path, e)
        return ""


def _format_dict_lines(d: dict, indent: int = 0) -> list[str]:
    lines: list[str] = []
    for k, v in d.items():
        prefix = "  " * indent
        if isinstance(v, dict):
            lines.append(f"{prefix}{k}:")
            lines.extend(_format_dict_lines(v, indent + 1))
        elif isinstance(v, list):
            preview = ", ".join(str(x) for x in v[:5])
            suffix = "..." if len(v) > 5 else ""
            lines.append(f"{prefix}{k}: [{preview}{suffix}]")
        else:
            lines.append(f"{prefix}{k}: {v}")
    return lines


# ── Public API ────────────────────────────────────────────────────────────────

_LOADERS = {
    ".txt": _load_text_file,
    ".md": _load_text_file,
    ".pdf": _load_pdf_file,
    ".csv": _load_csv_file,
    ".json": _load_json_file,
}


def load_documents(source: str) -> List[Dict]:
    """Load documents from a file or directory.

    Returns list of {'text': str, 'metadata': {'source', 'filename', 'file_type'}}.
    """
    p = Path(source)
    if p.is_file():
        files = [p]
    elif p.is_dir():
        files = sorted(x for x in p.rglob("*") if x.is_file())
    else:
        raise ValueError(f"Source path not found: {source}")

    results: List[Dict] = []
    for f in files:
        suffix = f.suffix.lower()
        loader = _LOADERS.get(suffix)
        if loader is None:
            logger.debug("Skipping unsupported file type: %s", f)
            continue
        try:
            text = loader(f)
            if not text:
                logger.debug("No text extracted from %s; skipping", f)
                continue
            results.append({
                "text": text,
                "metadata": {
                    "source": str(f),
                    "filename": f.name,
                    "file_type": suffix.lstrip("."),
                },
            })
            logger.info("Loaded %s (%d chars)", f.name, len(text))
        except Exception:
            logger.exception("Failed to load %s", f)

    return results


if __name__ == "__main__":
    import argparse

    logging.basicConfig(level=logging.INFO)
    ap = argparse.ArgumentParser()
    ap.add_argument("source", help="File or directory to load")
    args = ap.parse_args()
    docs = load_documents(args.source)
    print(f"Loaded {len(docs)} documents")

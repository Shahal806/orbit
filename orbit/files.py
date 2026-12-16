"""Versioned file interchange shared with prior Orbit exports."""

import json
import os
import re
import tempfile
from pathlib import Path

ACCENT = "#F56A32"


def read_text(path, limit=5_000_000):
    with open(path, "rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("File too large.")
    return data.decode("utf-8-sig")


def document(text):
    try:
        data = json.loads(text)
        if type(data) is not dict or type(data.get("version")) is not int or data["version"] != 1:
            raise ValueError
        return data
    except (ValueError, RecursionError):
        raise ValueError("Expected a version 1 Orbit JSON file.") from None


def palette(text):
    color = document(text).get("accent")
    if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise ValueError("Expected an accent in #RRGGBB format.")
    return color.upper()


def note_texts(text):
    notes = document(text).get("notes")
    if not isinstance(notes, list) or not all(isinstance(t, str) for t in notes):
        raise ValueError("Select a notes backup.")
    return notes


def write_text(path, text):
    path = Path(path)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def pretty(**fields):
    return json.dumps({"version": 1, **fields}, indent=2, ensure_ascii=False, allow_nan=False) + "\n"

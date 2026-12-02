from __future__ import annotations

from pathlib import Path


def _phrase(*codes: int) -> str:
    return "".join(chr(code) for code in codes)


def test_prohibited_user_facing_phrases_are_absent() -> None:
    root = Path(__file__).resolve().parents[1]
    blocked = [
        _phrase(49688, 51061, 32, 48372, 51109),
        _phrase(47588, 49688, 32, 52628, 52380),
        _phrase(51088, 46041, 32, 47588, 47588, 32, 49688, 51061, 54868),
    ]
    checked_suffixes = {".py", ".html", ".css", ".js", ".md", ".txt", ".example"}
    for path in root.rglob("*"):
        if any(part in {".venv", "__pycache__", ".pytest_cache", ".tmp"} for part in path.parts):
            continue
        if path.is_dir() or path.suffix not in checked_suffixes:
            continue
        text = path.read_text(encoding="utf-8")
        for phrase in blocked:
            assert phrase not in text, f"blocked phrase found in {path}"

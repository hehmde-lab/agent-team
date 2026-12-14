"""A command with its owning directory and verification stage."""

from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path


@dataclass(frozen=True)
class Check:
    component: Path
    profile: str
    stage: str
    argv: tuple[str, ...]
    reason: str = field(default="", kw_only=True)
    env: dict[str, str] = field(default_factory=dict, kw_only=True)


def baseline(root: Path) -> set[Path]:
    """A legacy format exemption expires as soon as the content changes."""
    path = root / ".lab-format-baseline.json"
    if not path.is_file():
        return set()
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, dict):
        raise ValueError("Invalid format baseline")
    unchanged = set()
    for key, digest in entries.items():
        src = root / key
        if Path(key).is_absolute() or not src.resolve().is_relative_to(root):
            raise ValueError("Format baseline paths must be repository relative")
        if src.is_file() and hashlib.sha256(src.read_bytes()).hexdigest() == digest:
            unchanged.add(Path(key))
    return unchanged

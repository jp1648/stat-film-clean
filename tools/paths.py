"""Resolve optional external files without evaluating shell expressions."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def local_file(key, override=None, *, directory=False):
    value = override or os.environ.get(key)
    config = ROOT / ".env.local"
    if not value and config.is_file():
        for line in config.read_text(encoding="utf-8").splitlines():
            name, sep, raw = line.partition("=")
            if sep and name.strip() == key:
                value = raw.strip()
                break
    if not value:
        raise SystemExit(f"Pass a file path or set {key} in the environment or .env.local")
    path = Path(value).expanduser()
    if not path.is_absolute() and not override:
        path = ROOT / path
    if not (path.is_dir() if directory else path.is_file()):
        raise SystemExit(f"Cannot find the file configured for {key}")
    return path.resolve()

"""Package-relative paths for bundled images and data tables."""

from pathlib import Path

_ROOT = Path(__file__).resolve().parent
DATA = _ROOT / "data"
ICONS = _ROOT / "icons"
IMAGES = _ROOT / "images"

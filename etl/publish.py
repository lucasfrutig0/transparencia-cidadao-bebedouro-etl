import shutil
from pathlib import Path


def publish(source: Path, destination: Path) -> bool:
    """Copy JSON files that differ from the published set; report whether anything changed."""
    destination.mkdir(parents=True, exist_ok=True)
    changed = False
    for path in sorted(source.glob("*.json")):
        target = destination / path.name
        if not target.exists() or target.read_bytes() != path.read_bytes():
            shutil.copyfile(path, target)
            changed = True
    return changed

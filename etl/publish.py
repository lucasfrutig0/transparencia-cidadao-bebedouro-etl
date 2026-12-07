import json
import shutil
from pathlib import Path


def _data_without_processed_at(path: Path) -> object:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data.pop("processed_at", None)
    return data


def publish(source: Path, destination: Path) -> bool:
    """Copy JSON files whose data changed; a top-level processed_at alone does not count."""
    destination.mkdir(parents=True, exist_ok=True)
    changed = False
    # shortcut: only top-level processed_at is normalized; revisit if timestamps get nested.
    for path in sorted(source.glob("*.json")):
        target = destination / path.name
        if not target.exists() or (
            _data_without_processed_at(target) != _data_without_processed_at(path)
        ):
            shutil.copyfile(path, target)
            changed = True
    return changed

import plistlib
from datetime import datetime
from pathlib import Path

import pandas as pd


def _extract_play_counts(xml_path: Path) -> pd.DataFrame:
    """Extract Name, Artist, Album, Play Count from iTunes XML."""
    with open(xml_path, "rb") as f:
        plist = plistlib.load(f)
    tracks = plist.get("Tracks", {})
    df = pd.DataFrame(tracks).T
    cols = ["Name", "Artist", "Album", "Play Count"]
    for c in cols:
        if c not in df.columns:
            df[c] = None
    df["Play Count"] = pd.to_numeric(df["Play Count"], errors="coerce").fillna(0).astype(int)
    return df[cols]


def get_latest_snapshot(snapshot_dir: Path) -> Path | None:
    """Return the most recent snapshot file, or None."""
    files = sorted(snapshot_dir.glob("*.csv"))
    return files[-1] if files else None


def should_snapshot(xml_path: Path, snapshot_dir: Path) -> bool:
    """Return True if XML is newer than the latest snapshot."""
    if not xml_path.exists():
        return False
    latest = get_latest_snapshot(snapshot_dir)
    if latest is None:
        return True
    xml_mtime = xml_path.stat().st_mtime
    snapshot_mtime = latest.stat().st_mtime
    return xml_mtime > snapshot_mtime


def save_snapshot(xml_path: Path, snapshot_dir: Path) -> Path:
    """Save a play count snapshot and return the file path."""
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    df = _extract_play_counts(xml_path)
    filename = datetime.now().strftime("%Y-%m-%d") + ".csv"
    out_path = snapshot_dir / filename
    df.to_csv(out_path, index=False)
    return out_path

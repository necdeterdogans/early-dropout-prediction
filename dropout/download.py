"""Get the raw OULAD files onto disk. No parsing or cleaning here."""

from __future__ import annotations

import shutil
import urllib.request
import zipfile
from pathlib import Path

OULAD_URL = (
    "https://archive.ics.uci.edu/static/public/349/"
    "open+university+learning+analytics+dataset.zip"
)
DATA_DIR = Path("data")
ZIP_PATH = DATA_DIR / "oulad.zip"
DOWNLOAD_TIMEOUT_SECONDS = 60


def download_zip(url: str, dest_path: Path) -> None:
    """Download url to dest_path. Skip if dest_path already exists.

    The connection is opened first. Only once it succeeds is a ".part"
    file next to dest_path created and written to; it is renamed to
    dest_path only after the download finishes. This way a failed
    connection never leaves behind an open or half-written file, and a
    crash mid-download cannot leave behind a file that looks complete.
    """
    if dest_path.exists():
        return

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_name(dest_path.name + ".part")
    with urllib.request.urlopen(url, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response:
        try:
            with open(tmp_path, "wb") as tmp_file:
                shutil.copyfileobj(response, tmp_file)
            tmp_path.rename(dest_path)
        except BaseException:
            tmp_path.unlink(missing_ok=True)
            raise


def extract_csvs(zip_path: Path, dest_dir: Path) -> list[Path]:
    """Extract every CSV in zip_path directly into dest_dir.

    Any subfolder structure inside the zip is flattened: only the file
    name is kept.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    extracted = []
    with zipfile.ZipFile(zip_path) as archive:
        for member in archive.infolist():
            if member.is_dir() or not member.filename.lower().endswith(".csv"):
                continue
            target = dest_dir / Path(member.filename).name
            with archive.open(member) as source, open(target, "wb") as out_file:
                shutil.copyfileobj(source, out_file)
            extracted.append(target)
    return extracted


def main() -> None:
    download_zip(OULAD_URL, ZIP_PATH)
    extracted = extract_csvs(ZIP_PATH, DATA_DIR)
    for path in sorted(extracted):
        print(path)


if __name__ == "__main__":
    main()

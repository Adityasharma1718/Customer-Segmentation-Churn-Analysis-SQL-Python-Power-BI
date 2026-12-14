"""Download and verify the official UCI Online Retail II workbook."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
SHA256 = "bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980"
ROOT = Path(__file__).resolve().parents[1]


def checksum(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download(destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and checksum(destination) == SHA256:
        print(f"Verified existing workbook: {destination.name}")
        return destination
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        temp = Path(temporary)
        archive = temp / "source.zip"
        print("Downloading UCI Online Retail II (approximately 46 MB)...")
        with urlopen(URL, timeout=120) as source, archive.open("wb") as target:
            shutil.copyfileobj(source, target)
        with ZipFile(archive) as bundle:
            matches = [name for name in bundle.namelist() if name.endswith(".xlsx")]
            if len(matches) != 1:
                raise ValueError("Unexpected UCI archive layout; inspect the source before continuing.")
            staged = temp / "workbook.xlsx"
            with bundle.open(matches[0]) as source, staged.open("wb") as target:
                shutil.copyfileobj(source, target)
        actual = checksum(staged)
        if actual != SHA256:
            raise ValueError(f"Workbook checksum changed: {actual}. Verify the UCI version before using it.")
        staged.replace(destination)
    print(f"Workbook verified and saved to {destination}")
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data/raw/online_retail_II.xlsx")
    args = parser.parse_args()
    download(args.output)


if __name__ == "__main__":
    main()

from __future__ import annotations

import hashlib
import json
import shutil
import urllib.request
import zipfile
from pathlib import Path

DOWNLOADS = {
    "brfss_2024_xpt_zip": {
        "url": "https://www.cdc.gov/brfss/annual_data/2024/files/LLCP2024XPT.zip",
        "file": "data/raw/LLCP2024XPT.zip",
        "expected_sha256": "d33de91a584e866f657d29b1d5b51b5672467286ed22d021e36ee3c7b4d712a4",
    },
    "census_2024_age_sex_civilian": {
        "url": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/state/asrh/sc-est2024-agesex-civ.csv",
        "file": "data/raw/sc-est2024-agesex-civ.csv",
        "expected_sha256": "46e3881e3bcfa92a58d595ddde127e12cba556235c2afee2b72bcb7f02d5f73d",
    },
}


def sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_all(root: str | Path = ".") -> dict[str, dict[str, str]]:
    root = Path(root)
    manifest = {}
    for name, spec in DOWNLOADS.items():
        destination = root / spec["file"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(spec["url"]) as response, destination.open("wb") as output:
            shutil.copyfileobj(response, output)
        observed_sha256 = sha256(destination)
        if observed_sha256 != spec["expected_sha256"]:
            destination.unlink(missing_ok=True)
            raise ValueError(
                f"Checksum mismatch for {name}: expected {spec['expected_sha256']}, "
                f"received {observed_sha256}"
            )
        manifest[name] = {**spec, "sha256": observed_sha256, "checksum_verified": True}
        if destination.suffix == ".zip":
            with zipfile.ZipFile(destination) as archive:
                archive.extractall(destination.parent)
    manifest_path = root / "data/reference/download_manifest.generated.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest

from io import BytesIO

import pytest

from crc_model import download


def test_download_rejects_checksum_mismatch(tmp_path, monkeypatch):
    monkeypatch.setattr(
        download,
        "DOWNLOADS",
        {
            "test": {
                "url": "https://example.invalid/test.csv",
                "file": "data/raw/test.csv",
                "expected_sha256": "0" * 64,
            }
        },
    )
    monkeypatch.setattr(download.urllib.request, "urlopen", lambda _: BytesIO(b"changed"))

    with pytest.raises(ValueError, match="Checksum mismatch"):
        download.download_all(tmp_path)

    assert not (tmp_path / "data/raw/test.csv").exists()

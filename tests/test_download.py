"""Tests for dropout.download. Use a tiny made-up zip, never the internet."""

import urllib.error
import zipfile

import pytest

from dropout import download


def test_extract_csvs_flattens_subfolder(tmp_path):
    zip_path = tmp_path / "oulad.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr("anonymisedData/studentInfo.csv", "id_student\n1\n")

    dest_dir = tmp_path / "data"
    extracted = download.extract_csvs(zip_path, dest_dir)

    assert extracted == [dest_dir / "studentInfo.csv"]
    assert (dest_dir / "studentInfo.csv").read_text() == "id_student\n1\n"


def test_download_zip_skips_existing_file(tmp_path, monkeypatch):
    dest_path = tmp_path / "oulad.zip"
    dest_path.write_bytes(b"already here")

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("download_zip should not open a network connection")

    monkeypatch.setattr(download.urllib.request, "urlopen", fail_if_called)

    download.download_zip("http://example.invalid/data.zip", dest_path)

    assert dest_path.read_bytes() == b"already here"


def test_download_zip_raises_url_error_and_leaves_no_temp_file(tmp_path):
    dest_path = tmp_path / "oulad.zip"
    missing_file_url = (tmp_path / "missing.zip").as_uri()

    with pytest.raises(urllib.error.URLError):
        download.download_zip(missing_file_url, dest_path)

    assert list(tmp_path.iterdir()) == []

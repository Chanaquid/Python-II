import os
import time
import subprocess
from pathlib import Path
from urllib.parse import urlparse
import requests
import wget


def _safe_filename_from_url(url: str) -> str:
    parsed = urlparse(url)
    name = os.path.basename(parsed.path)
    if not name.lower().endswith(".csv"):
        raise ValueError("Unexpected filename (expected .csv).")
    return name


def extract_with_requests(url: str, input_dir: str, retries: int = 3) -> str:
    Path(input_dir).mkdir(parents=True, exist_ok=True)
    filename = _safe_filename_from_url(url)
    out_path = os.path.join(input_dir, filename)

    for attempt in range(1, retries + 1):
        try:
            headers = {}
            mode = "wb"
            if os.path.exists(out_path):
                existing = os.path.getsize(out_path)
                if existing > 0:
                    headers["Range"] = f"bytes={existing}-"
                    mode = "ab"

            with requests.get(url, stream=True, timeout=20, headers=headers) as r:
                if r.status_code == 416:
                    if os.path.exists(out_path):
                        os.remove(out_path)
                    with requests.get(url, stream=True, timeout=20) as r2:
                        r2.raise_for_status()
                        with open(out_path, "wb") as f:
                            for chunk in r2.iter_content(chunk_size=64 * 1024):
                                if chunk:
                                    f.write(chunk)
                    return out_path

                r.raise_for_status()

                with open(out_path, mode) as f:
                    for chunk in r.iter_content(chunk_size=64 * 1024):
                        if chunk:
                            f.write(chunk)

            return out_path

        except Exception:
            if attempt == retries:
                raise
            time.sleep(attempt * 1.5)

    return out_path


def extract_with_wget(url: str, input_dir: str) -> str:
    Path(input_dir).mkdir(parents=True, exist_ok=True)
    filename = _safe_filename_from_url(url)
    out_path = os.path.join(input_dir, filename)

    if os.path.exists(out_path):
        os.remove(out_path)

    wget.download(url, out=out_path)
    print()
    return out_path


def extract_with_curl_subprocess(url: str, input_dir: str) -> str:
    Path(input_dir).mkdir(parents=True, exist_ok=True)
    filename = _safe_filename_from_url(url)
    out_path = os.path.join(input_dir, filename)

    cmd = [
        "curl",
        "--fail",
        "--location",
        "--show-error",
        "--retry", "5",
        "--retry-delay", "1",
        "--continue-at", "-",
        "--output", out_path,
        url
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"curl failed: {result.stderr.strip()}")

    return out_path

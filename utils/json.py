from utils.debug_print import debug_print
from utils.version import get_os_code, WINDOWS, LINUX, MACOS
def load_from_json(file, manifest, string):
    try:
        if get_os_code() == WINDOWS:
            return manifest["windows"]["files"][file][string]
        if get_os_code() == LINUX:
            return manifest["linux"]["files"][file][string]
    except KeyError:
        return None 

from pathlib import Path
def download_file(url, target: Path, chunk_size=8192):
    import requests

    with requests.get(url, stream=True) as r:
        r.raise_for_status()
        total_size = int(r.headers.get("Content-Length", 0))
        downloaded = 0

        with open(target, "wb") as f:
            for chunk in r.iter_content(chunk_size=chunk_size):
                if not chunk:
                    continue
                f.write(chunk)
                downloaded += len(chunk)

                yield downloaded, total_size
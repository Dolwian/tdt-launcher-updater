import requests
from utils.debug_print import debug_print
import subprocess
import json
from utils.config import SERVER


def valid_java():
    try:
        r = requests.get(f"https://{SERVER}/java.json", allow_redirects=True)
        java_manifest = r.json()
        valid_java_version = java_manifest["version"]
        debug_print(f"Valid Java version: {valid_java_version}")
        return valid_java_version
    except json.JSONDecodeError:
        debug_print("Failed to decode JSON from manifest.")
        return None
    except requests.ConnectionError:
        debug_print("Failed to connect to the server.")
        return None
 
def client_java(java_path):
    try:
        result = subprocess.run(
            [java_path, "-version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        # Parse version from stderr (Java outputs version to stderr)
        version_line = result.stderr.split('\n')[0]
        debug_print(f"Installed Launcher Java version: {version_line}")

        return version_line
    except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError):
        debug_print(f"Installed Launcher Java version: None")
        return "none", None
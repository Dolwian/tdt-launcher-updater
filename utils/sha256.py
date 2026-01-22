import hashlib
from utils.debug_print import debug_print

def compute_sha256(file_path):
    try:
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    except FileNotFoundError:
        return None

def validation_sha256(path, file, manifest):
    from utils.json import load_from_json

    debug_print(f"Is {path / file} valid?")
    file_hash = compute_sha256(path / file)
    debug_print(f"File checksum: {file_hash}")
    valid_hash = load_from_json(file, manifest, "sha256")
    debug_print(f"Valid checksum: {valid_hash}")
    if file_hash == None and valid_hash != None:
        return 2
    if file_hash == valid_hash: return 0
    return 1
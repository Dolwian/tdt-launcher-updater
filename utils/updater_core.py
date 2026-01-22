import requests
import json
from utils.json import download_file, load_from_json
from utils.debug_print import debug_print
from utils.config import SERVER
from utils.version import get_os_code, WINDOWS, LINUX, VERSION
from utils.java import valid_java, client_java
from utils.sha256 import validation_sha256
from pathlib import Path
import tarfile
import zipfile

def get_manifest(SERVER):
    r = requests.get(f"https://{SERVER}/manifest.json", allow_redirects=True)
    manifest = r.json()
    if get_os_code() == WINDOWS:
        return list(manifest["windows"]["files"]), manifest
    elif get_os_code() == LINUX:
        return list(manifest["linux"]["files"]), manifest
    else:
        raise RuntimeError(f"Unsupported OS: {VERSION}")

def download_from_manifest(file, manifest, download_path):
    url = load_from_json(file, manifest, "url")
    filename = load_from_json(file, manifest, "filename")
    #if get_os_code() == WINDOWS and file == "updater.exe":
    #    temp_filename = f"temp_{filename}"
    #    filename = temp_filename
    target = download_path / filename

    try:
        for downloaded, total in download_file(url, target):
            percent = downloaded / total * 100
            yield ("downloading_progress", filename, percent)
        debug_print(f"Downloaded to {target}")
#        if get_os_code() == WINDOWS and file == "updater.exe":
#            import subprocess
#            final_path = Path(filename)
#            
#            # Создаем bat-файл для отложенной замены
#            bat_content = f"""@echo off
#timeout /t 1 /nobreak >nul
#del "{final_path}"
#move "{filename}" "{final_path}"
#del "%~f0"
#"""
#            
#            bat_path = Path("replace_updater.bat")
#            with open(bat_path, "w") as bat_file:
#                bat_file.write(bat_content)
#            
#            # Запускаем bat-файл
#            subprocess.Popen(['cmd', '/c', str(bat_path)], 
#                           creationflags=subprocess.CREATE_NO_WINDOW)
    except requests.ConnectionError:
        debug_print("Failed to connect to the server.")
        yield ("error", f"Не удалось скачать {filename}")
    except Exception as e:
        debug_print(f"Download failed: {e}")
        yield ("error", f"Ошибка скачивания: {filename}")


def check_and_update_core(destination):
    if destination:
        destination.mkdir(parents=True, exist_ok=True)
    debug_print(f"Download path: {destination}")
    
    try:
        files_to_check, manifest = get_manifest(SERVER)
    except requests.ConnectionError:
        debug_print("Failed to connect to the server.")
        yield ("error", "Не удалось подключиться к серверу.")
        # if progress_callback:
            # progress_callback("error", "Failed to connect to the server.")
        return
    except json.JSONDecodeError:
        debug_print("Failed to decode JSON from manifest.")
        yield ("error", "Не удалось декодировать JSON из манифеста.")
        # if progress_callback:
            # progress_callback("error", "Failed to decode JSON from manifest.")
        return
    except RuntimeError as e:
        yield ("error", str(e))
        # if progress_callback:
        #     progress_callback("error", str(e))
        return

    files_to_unpack = []
    java_files_to_download = []
    files_to_download = []
    java_manifest = {}
    if valid_java() != client_java(destination / "jdk-21.0.8-full" / "bin" / ("java.exe" if get_os_code() == WINDOWS else "java")): 
        java_files_to_download.append("jdk21-windows-amd64.zip" if get_os_code() == WINDOWS else "jdk21-linux-amd64.tar.gz")
        files_to_unpack.append("jdk21-windows-amd64.zip" if get_os_code() == WINDOWS else "jdk21-linux-amd64.tar.gz")
        r = requests.get(f"https://{SERVER}/java.json", allow_redirects=True)
        java_manifest = r.json()

    debug_print(f"Files to check: {files_to_check}")

    yield ("total_files", len(files_to_check))

    for index, file in enumerate(files_to_check):
        file_path = file
        status = validation_sha256(destination, file_path, manifest)

        yield ("checking", index + 1, file)

        if status == 1:
            debug_print(f"{file} is outdated or corrupted. Will be re-downloaded.")
            files_to_download.append(file)
        elif status == 2:
            debug_print(f"{file} is missing. Will be downloaded.")
            files_to_download.append(file)
        elif status == 0:
            debug_print(f"{file} is up to date.")
        if status != 0:
            filename = load_from_json(file, manifest, "filename")

            if filename.endswith('.zip') or filename.endswith('.tar.gz'): files_to_unpack.append(filename)
    
    if not files_to_download and not java_files_to_download:
        debug_print("All files are up to date. No update needed.")
        yield ("up_to_date", "Все файлы последней версии")
        return

    total = len(files_to_download) + len(java_files_to_download)

    yield ("total_downloads", total)

    debug_print(f"Total files to download: {total}")

    debug_print("Downloading...")
    for i, file in enumerate(files_to_download):
        yield ("downloading", i + 1, file, total)

        for event, *args in download_from_manifest(file, manifest, destination):
            yield (event, *args)

    for j, file in enumerate(java_files_to_download):
        yield ("downloading", len(files_to_download) + j + 1, file, total)

        for event, *args in download_from_manifest(file, java_manifest, destination):
            yield (event, *args)

    if files_to_unpack:
        debug_print(f"Files to unpack: {files_to_unpack}")
        debug_print("Unpacking...")
        for j, i in enumerate(files_to_unpack):
            file_path = Path(destination) / i

            yield ("unpacking", j + 1, i, len(files_to_unpack))

            # Unpack .tar.gz files
            if file_path.suffixes[-2:] == ['.tar', '.gz']:
                try:
                    with tarfile.open(file_path, "r:gz") as tar:
                        tar.extractall(path=destination, filter='data')
                    debug_print(f"Unpacked {i} to {file_path}")
                except Exception as e:
                    debug_print(f"Failed to unpack {file_path}: {e}")

            # Unpack .zip files
            elif file_path.suffix == '.zip':
                try:
                    with zipfile.ZipFile(file_path, 'r') as zip_ref:
                        zip_ref.extractall(path=destination)
                    debug_print(f"Unpacked {i} to {file_path}")
                except Exception as e:
                    debug_print(f"Failed to unpack {file_path}: {e}")

            else:
                debug_print(f"Unknown archive format for {file_path}, skipping.")

            debug_print("Unpacking complete.")

    # CLEANING UP
    debug_print("Cleaning up...")
    remove_files = files_to_unpack
    for i in remove_files:
        file_path = destination / i
        if file_path.exists():
            file_path.unlink()
            debug_print(f"Removed {file_path}")
        else:
            debug_print(f"File {file_path} does not exist, cannot remove.")
    else:
        debug_print("No files to clean up.")


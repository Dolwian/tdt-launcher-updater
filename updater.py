import tkinter as tk
from tkinter import ttk
from tkinter import PhotoImage
from tkinter import Tk
import requests
from pathlib import Path
import os
import sys
import subprocess
import base64
import tempfile
import platform
import threading
import shutil

from utils.debug_print import debug_print
from utils.common import has_internet_connection
from utils.gui import make_progress_callback
from utils.version import get_os_code, WINDOWS, LINUX
from utils.updater_core import check_and_update_core
from utils.config import SERVER
from utils.sha256 import validation_sha256

debug_print("Hello, RPRail!")
debug_print(f"OS: {platform.system()}")

destination = Path.cwd()
launcher_path = Path("Launcher.jar")
start_args = "-jar"
java_path = Path("jdk-21.0.8-full") / "bin"
if get_os_code() == WINDOWS:
    java_path = java_path / "java.exe"
elif get_os_code() == LINUX:
    java_path = java_path / "java"
else:
    debug_print(f"Unsupported OS: {platform.system()}")
    raise SystemExit("the program support only Windows and Linux")

def get_updater_path():
    """Get the path to the actual updater executable (not Python interpreter)"""
    return Path(sys.executable)

def get_updater_filename(manifest):
    """Get the updater filename from manifest"""
    if get_os_code() == WINDOWS:
        return manifest["windows"]["run"]
    elif get_os_code() == LINUX:
        return manifest["linux"]["run"]
    else:
        return None

def check_self():
    try:
        r = requests.get(f"https://{SERVER}/updater.json")
    except Exception as e:
        debug_print(f"Failed to check self: {e}")
        
    manifest = r.json()

    # updater_path = get_updater_path(manifest)
    updater_filename = get_updater_filename(manifest)
    
    # Проверяем хеш текущего файла обновления
    if validation_sha256(destination, updater_filename, manifest) == 0: 
        return

    # FOR DEBUG

    update_self(manifest)

def update_self(manifest):
    updater_path = get_updater_path()
    updater_filename = get_updater_filename(manifest)
    debug_print(f"Updater path: {updater_path}")
    debug_print(f"Updater filename: {updater_filename}")
    
    # Download new updater
    if get_os_code() == WINDOWS:
        new_updater_url = manifest["windows"]["files"][updater_filename]["url"]
    elif get_os_code() == LINUX:
        new_updater_url = manifest["linux"]["files"][updater_filename]["url"]
    
    debug_print(f"Downloading new updater from: {new_updater_url}")

    try:
        response = requests.get(new_updater_url)
        response.raise_for_status()
        
        if get_os_code() == WINDOWS:
            temp_updater_path = updater_path.parent / f"new_{updater_filename}"
            
            # Сохраняем новый updater
            with open(temp_updater_path, "wb") as f:
                f.write(response.content)
            
            # Создаем bat-файл для замены после завершения текущего процесса
            bat_content = f"""@echo off
timeout /t 1 /nobreak >nul
del "{updater_path}"
move "{temp_updater_path}" "{updater_path}"
start "" "{updater_path}"
del "%~f0"
"""
            
            bat_path = updater_path.parent / "update_updater.bat"
            with open(bat_path, "w") as bat_file:
                bat_file.write(bat_content)
            
            # Запускаем bat-файл и завершаем текущий процесс
            subprocess.Popen(['cmd', '/c', str(bat_path)], 
                           creationflags=subprocess.CREATE_NO_WINDOW)
            sys.exit(0)
            
        else:
            # Для Linux/Mac - оригинальная логика
            temp_dir = updater_path.parent
            temp_file = tempfile.NamedTemporaryFile(
                dir=str(temp_dir), 
                delete=False,
                suffix=updater_path.suffix
            )
            
            with temp_file:
                temp_file.write(response.content)
                temp_path = temp_file.name
            
            os.chmod(temp_path, 0o755)
            os.replace(temp_path, updater_path)
            
            debug_print("Updater updated successfully. Restarting...")
            
            # Restart the updater
            if getattr(sys, 'frozen', False):
                os.execv(str(updater_path), [str(updater_path)] + sys.argv[1:])
            else:
                os.execv(sys.executable, [sys.executable, str(updater_path)] + sys.argv[1:])
            
    except Exception as e:
        debug_print(f"Failed to update updater: {e}")
        # Clean up temporary file if it exists
        try:
            if 'temp_path' in locals() and Path(temp_path).exists():
                Path(temp_path).unlink()
        except:
            pass

def check_and_update(destination, progress_callback=None):
    # downloading manifest and set in variables files_to_check and files_to_downloae
    for event, *args in check_and_update_core(destination):
        if progress_callback:
            progress_callback(event, *args)

    if progress_callback:
        progress_callback("complete", "Обновление завершено")
        debug_print("Update completed!")
        

def window_of_state_checking():
    # tkinter window with progress bar that shows checking for updates
    root = Tk()
    root.title("Проверка обновлений...")
    try:
        icon_data = base64.b64decode("""iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAACXBIWXMAAAFlAAABZQENY3YsAAAFI0lEQVR4nGL8//8/AwwIn2JMYGBgKGBgYNCHCw4c2MjAwNDw1uz/BZo5gYGBAQAAAP//AgeA8ClGAQYGhgODxOPoIPGt2f8FNDGZgYEBAAAA//9igtKD1fMgMB+aMqkPGBgYAAAAAP//YhQ6yQAyfP4AepAY8JGBgUHhrdn/D1Q1lYGBAQAAAP//AqWABpo4mbqAn4GBIYDqpjIwMAAAAAD//wIFgPwAeowU4EB1ExkYGAAAAAD//4KVAUMBKFDdkQwMDAAAAAD//xpKAUB9wMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//YqHUgA6pSQxRgkl41Tz6dZ/B5rYupVZRHzAwMAAAAAD//xrZKYCBgQEAAAD//xrZAcDAwAAAAAD//wL1BhEjIhSCZQqbGWy4HeGmyF3loaZbD741+0/d/gADAwMAAAD//xrZKYCBgQEAAAD//xrZAcDAwAAAAAD//xrZAcDAwAAAAAD//6K4GqQjMBA+xQgauiMXPIAO/W2AjywxMDAAAAAA//8aSgEAGhWyp0A/SG88AwPDBOFTjAXggVYGBgYAAAAA//8aiVkAFJCQgVYGBgYAAAAA//8ayWXAfOFTjAYAAAAA//+iWxZAbyMgg8vfzzNs+bSeYfqbPno5BwIYGBoAAAAA//8aFClAl9OQoVK8ieGyxhOcgUQTwMDgDwAAAP//ompLEB/AlwLQgfc9W3CqoDlgYGAAAAAA//8asBQAaiaDsO4NGYZl7+ehyIFSA10AAwMDAAAA//8a8Czw8e8HhopneQxHvu6Hi4FSCihb0BwwMDAAAAAA//8aNLXA4S+IAAABXQ46BAADAwMAAAD//xrZTWEGBgYAAAAA//8aNAFgy4NaQH78+572ljIwMAAAAAD//xrwAOBnFgAPq6HXEMhlAs0AAwMDAAAA//8asL4AaBwR5HFsAOR5UOFIc8DAwAAAAAD//xp0nSGQxye97mJ4pP2FoFpQ7YFehZIEGBgYAAAAAP//GlQBAPJ81ENfusU+AwMDAwAAAP//GhSFIGjYvP1lHbhRRK8WIBgwMDAAAAAA//8CNYU3gNrEdLWVBAAqHEHNaBgABRTVOk0MDAwAAAAA//8aKktkaAMYGBgAAAAA//9igq7DSxyOniMIGBgYAAAAAP//ApcB0OEhUCCAVmONHMDAwAAAAAD//4LXAqBAED7FCCoPQKuxQBMQlKzJMYAOPQ1uwMDAAAAAAP//QqkGoaOloNRA0cpM6OgtJQOY9AEMDAwAAAAA//8a2Z0hBgYGAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//QtkvQC0wZApBBgYGAAAAAP//GtkpgIGBAQAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//olUAgBYkDX7AwMAAAAAA//+iVQBQspqLfoCB4SIAAAD//6JVAIBGlgb/8BoDwwQAAAAA//+iSQBAR5ZAm7AHM7j41uz/AgAAAAD//6JZIYg00DoYwUXwuCcDAwMAAAD//6JpLQANBNBKB9BW+MEAQB4H7UY3AKdSBgYGAAAAAP//AwCHiMSnA0iI2QAAAABJRU5ErkJggg==""")
        icon = PhotoImage(data=icon_data)  # Use a PNG file for Linux
        root.iconphoto(False, icon)
    except Exception as e:
        debug_print(f"Failed to set window icon: {e}")
    root.geometry("400x150")
    root.resizable(False, False)


    progress = ttk.Progressbar(root, orient=tk.HORIZONTAL, length=300, mode='determinate')
    progress.pack(pady=10)

    # Create status label
    status_label = tk.Label(root, text="Подготовка к проверке обновлений...")
    status_label.pack(pady=5)

    # create file label
    file_label = tk.Label(root, text="", wraplength=350)
    file_label.pack(pady=5)

    progress_callback = make_progress_callback(
        root, progress, status_label, file_label, on_complete=lambda: root.destroy())

    threading.Thread(target=lambda: check_and_update(destination, progress_callback), daemon=True).start()
    root.mainloop()


def detect_java_home(java_bin):
    # /usr/bin/java -> /usr/lib/jvm/.../bin/java
    real_java = os.path.realpath(java_bin)
    return os.path.dirname(os.path.dirname(real_java))

if __name__ == "__main__":
    if has_internet_connection():
        check_self()
        window_of_state_checking() 
    else:
        debug_print("No internet connection available.")

    if launcher_path.exists() and java_path.exists():
        try:
            if get_os_code() == WINDOWS:
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                startupinfo.wShowWindow = subprocess.SW_HIDE
                subprocess.Popen([java_path, start_args, launcher_path], startupinfo=startupinfo)
            elif get_os_code() == LINUX:
                # Get current LD_LIBRARY_PATH or empty string if not set
                current_path = os.environ.get('LD_LIBRARY_PATH', '')

                # Prepend the Java library path
                #new_path = f"/usr/lib/jvm/java-8-openjdk/jre/lib/amd64:{current_path}"

                # Set it back to environment
                #os.environ['LD_LIBRARY_PATH'] = new_path

                java = shutil.which("java-8")
                real_java = os.path.realpath(java)
                
                java_home = os.path.dirname(os.path.dirname(os.path.dirname(real_java)))
                # возможные пути libjawt.so
                candidates = [
                    f"{java_home}/jre/lib/amd64",
                    f"{java_home}/jre/lib/aarch64",
                    f"{java_home}/lib",
                    f"{java_home}/lib/server",
                ]

                debug_print("java =", java)
                debug_print("real java =", real_java)
                debug_print("java_home =", java_home)
                debug_print("checking:", candidates)

                
                lib_path = next((p for p in candidates if os.path.exists(os.path.join(p, "libjawt.so"))), None)
                
                if not lib_path:
                    raise RuntimeError("libjawt.so not found")
                
                env = os.environ.copy()
                env["LD_LIBRARY_PATH"] = f"{lib_path}:{env.get('LD_LIBRARY_PATH', '')}"
                
                subprocess.Popen(
                    [java_path, start_args, launcher_path],
                    env=env
                )
            else:
                debug_print(f"Unsupported OS: {platform.system()}")
                sys.exit(1)
            
            sys.exit(0)
        except Exception as e:
            debug_print(f"Failed to open launcher: {e}")
    else:
        debug_print("Launcher not found. Exiting.")
    sys.exit(0)

import tkinter as tk
from tkinter import ttk
from tkinter import filedialog
from tkinter import BooleanVar, LEFT, RIGHT, X, SOLID, END
from tkinter import PhotoImage
from tkinter import Tk
import requests
from pathlib import Path
import ctypes
import os
import json
import subprocess
import base64
import threading
import platform

from utils.debug_print import debug_print
from utils.common import has_internet_connection
from utils.gui import make_progress_callback
from utils.version import get_os_code, WINDOWS, LINUX
from utils.updater_core import check_and_update_core
from utils.config import SERVER

debug_print(f"OS: {platform.system()}")

if get_os_code() == WINDOWS:
    download_path = Path.home() / "AppData" / "Local" / "tdtunion"
    updater = "updater.exe"
elif get_os_code() == LINUX:
    download_path = Path.home() / ".local" / "share" / "tdtunion"
    updater = "updater"
else:
    debug_print(f"Unsupported OS: {platform.system()}")
    raise SystemExit('the program supports only Windows and Linux')


def get_updater():
    try:
        r = requests.get(f"https://{SERVER}/updater.json", allow_redirects=True)
        manifest = r.json()
        if get_os_code() == WINDOWS:
            updater = manifest["windows"]["run"]
        elif get_os_code() == LINUX:
            updater = manifest["linux"]["run"]
    except requests.ConnectionError:
        debug_print("Failed to connect to the server.")
    except json.JSONDecodeError:
        debug_print("Failed to decode JSON from manifest.")
    
    return updater

def check_and_install(destination, progress_callback=None):
    for event, *args in check_and_update_core(destination):
        if progress_callback:
            progress_callback(event, *args)

    # CREATING SHORTCUTS
    if add_desktop.get() or add_start_menu.get():
        debug_print("Creating shortcuts...")
        if get_os_code() == WINDOWS:
            try:
                import winshell # type: ignore
                from win32com.client import Dispatch # type: ignore
                link_name = "TDT Union Launcher.lnk"
                desktop = winshell.desktop()
                target = str(destination / updater)
                wDir = str(destination)
                icon = str(destination / updater)
                shell = Dispatch('WScript.Shell')

                # Creating shortcut on desktop
                if add_desktop.get():
                    path = str(Path(desktop) / link_name)
                    shortcut = shell.CreateShortCut(path)
                    shortcut.Targetpath = target
                    shortcut.WorkingDirectory = wDir
                    shortcut.IconLocation = icon
                    shortcut.save()

                # Creating shortcut in start menu
                if add_start_menu.get():
                    start_menu = winshell.start_menu()
                    path = str(Path(start_menu) / link_name)
                    shortcut = shell.CreateShortCut(path)
                    shortcut.Targetpath = target
                    shortcut.WorkingDirectory = wDir
                    shortcut.IconLocation = icon
                    shortcut.save()
            except ImportError:
                debug_print("winshell or pywin32 is not installed. Cannot create shortcuts.")
            except Exception as e:
                debug_print(f"Failed to create shortcut: {e}")
        elif get_os_code() == LINUX:
            debug_print("Shortcut creation for Linux is not implemented yet.")
        else:
            debug_print("Creating shortcuts skipped.")

    if progress_callback:
        progress_callback("complete", "Установка завершена")
        debug_print("Update completed!")

def get_path():
    global download_path
    global entry
    entry_value = entry.get()
    if entry_value:
        download_path = Path(entry_value)
    return download_path

def choice_path():
    global entry
    global download_path
    get_path()
    debug_print(f"Current download path: {download_path}")

    # Ensure initialdir is parent of 'tdtunion' if present, else use download_path
    initialdir = download_path
    if download_path.name == "tdtunion":
        initialdir = download_path.parent

    new_path = filedialog.askdirectory(title="Select Download Directory", initialdir=initialdir)
    if new_path:
        # Ensure 'tdtunion' is at the end
        new_path = Path(new_path)
        if new_path.name != "tdtunion":
            download_path = new_path / "tdtunion"
        else:
            download_path = new_path
        entry.delete(0, END)
        entry.insert(0, download_path)
        debug_print(f"Download path set to: {download_path}")
    else:
        debug_print("Download path isn't changed")

def create_window(size="640x480"):
    global entry

    root = Tk()
    root.title("Установщик TDT Union Launcher")
    try:
        icon_data = base64.b64decode("""iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAACXBIWXMAAAFlAAABZQENY3YsAAAFI0lEQVR4nGL8//8/AwwIn2JMYGBgKGBgYNCHCw4c2MjAwNDw1uz/BZo5gYGBAQAAAP//AgeA8ClGAQYGhgODxOPoIPGt2f8FNDGZgYEBAAAA//9igtKD1fMgMB+aMqkPGBgYAAAAAP//YhQ6yQAyfP4AepAY8JGBgUHhrdn/D1Q1lYGBAQAAAP//AqWABpo4mbqAn4GBIYDqpjIwMAAAAAD//wIFgPwAeowU4EB1ExkYGAAAAAD//4KVAUMBKFDdkQwMDAAAAAD//xpKAUB9wMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//YqHUgA6pSQxRgkl41Tz6dZ/B5rYupVZRHzAwMAAAAAD//xrZKYCBgQEAAAD//xrZAcDAwAAAAAD//wL1BhEjIhSCZQqbGWy4HeGmyF3loaZbD741+0/d/gADAwMAAAD//xrZKYCBgQEAAAD//xrZAcDAwAAAAAD//xrZAcDAwAAAAAD//6K4GqQjMBA+xQgauiMXPIAO/W2AjywxMDAAAAAA//8aSgEAGhWyp0A/SG88AwPDBOFTjAXggVYGBgYAAAAA//8aiVkAFJCQgVYGBgYAAAAA//8ayWXAfOFTjAYAAAAA//+iWxZAbyMgg8vfzzNs+bSeYfqbPno5BwIYGBoAAAAA//8aFClAl9OQoVK8ieGyxhOcgUQTwMDgDwAAAP//ompLEB/AlwLQgfc9W3CqoDlgYGAAAAAA//8asBQAaiaDsO4NGYZl7+ehyIFSA10AAwMDAAAA//8a8Czw8e8HhopneQxHvu6Hi4FSCihb0BwwMDAAAAAA//8aNLXA4S+IAAABXQ46BAADAwMAAAD//xrZTWEGBgYAAAAA//8aNAFgy4NaQH78+572ljIwMAAAAAD//xrwAOBnFgAPq6HXEMhlAs0AAwMDAAAA//8asL4AaBwR5HFsAOR5UOFIc8DAwAAAAAD//xp0nSGQxye97mJ4pP2FoFpQ7YFehZIEGBgYAAAAAP//GlQBAPJ81ENfusU+AwMDAwAAAP//GhSFIGjYvP1lHbhRRK8WIBgwMDAAAAAA//8CNYU3gNrEdLWVBAAqHEHNaBgABRTVOk0MDAwAAAAA//8aKktkaAMYGBgAAAAA//9igq7DSxyOniMIGBgYAAAAAP//ApcB0OEhUCCAVmONHMDAwAAAAAD//4LXAqBAED7FCCoPQKuxQBMQlKzJMYAOPQ1uwMDAAAAAAP//QqkGoaOloNRA0cpM6OgtJQOY9AEMDAwAAAAA//8a2Z0hBgYGAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//QtkvQC0wZApBBgYGAAAAAP//GtkpgIGBAQAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//GtkBwMDAAAAAAP//olUAgBYkDX7AwMAAAAAA//+iVQBQspqLfoCB4SIAAAD//6JVAIBGlgb/8BoDwwQAAAAA//+iSQBAR5ZAm7AHM7j41uz/AgAAAAD//6JZIYg00DoYwUXwuCcDAwMAAAD//6JpLQANBNBKB9BW+MEAQB4H7UY3AKdSBgYGAAAAAP//AwCHiMSnA0iI2QAAAABJRU5ErkJggg==""")
        icon = PhotoImage(data=icon_data)  # Use a PNG file for Linux
        root.iconphoto(False, icon)
    except Exception as e:
        debug_print(f"Failed to set window icon: {e}")
    root.geometry(size)
    root.resizable(False, False)
    return root

def window_p1(root):
    global entry

    label = ttk.Label(root, text="Установщик создаст папку с лаунчером в заданном расположении и ярлыки.\nБолее никаких данных лаунчер не изменяет.")
    label.place(relx=0.05, rely=0.05, anchor='nw')

    checkbox = ttk.Frame(root)
    checkbox.place(relx=0.05, rely=0.2, anchor='nw')

    global add_start_menu
    add_start_menu = BooleanVar(value=True)
    add_start_menu_checkbutton = ttk.Checkbutton(checkbox, text="Добавить ярлык в меню пуск", variable=add_start_menu)
    add_start_menu_checkbutton.pack(anchor='w')

    global add_desktop
    add_desktop = BooleanVar(value=True)
    add_desktop_checkbutton = ttk.Checkbutton(checkbox, text="Добавить ярлык на рабочий стол", variable=add_desktop)
    add_desktop_checkbutton.pack(anchor='w')

    # Center frame
    center_frame = ttk.Frame(root, borderwidth=1, relief=SOLID, padding=15)
    center_frame.place(relx=0.5, rely=0.65, anchor='center', relwidth=0.9)

    ttk.Label(center_frame, text="Пусть установки:").pack(side=LEFT, padx=(0, 5))

    entry = ttk.Entry(center_frame)
    entry.pack(fill=X, side=LEFT, expand=True, padx=(0, 5))
    entry.insert(0, download_path)

    btn1 = ttk.Button(center_frame, text="Выбрать путь...", command=choice_path)
    btn1.pack(side=RIGHT)

    # buttons
    button_frame = ttk.Frame(root)
    button_frame.place(relx=1.0, rely=1.0, anchor='se', x=-10, y=-10)

    btn = ttk.Button(button_frame, text="Установить", command=lambda: window_of_state_checking(root))
    btn.pack(side=RIGHT, padx=(5, 0))

    btn = ttk.Button(button_frame, text="Закрыть", command=root.destroy)
    btn.pack(side=RIGHT, padx=(5, 0))

    root.mainloop()

def window_of_state_checking(root):
    # tkinter window with progress bar that shows checking for updates

    for widget in root.winfo_children():
        widget.destroy()

    progress = ttk.Progressbar(root, orient=tk.HORIZONTAL, length=300, mode='indeterminate')
    progress.pack(pady=10)

    # Create status label
    status_label = ttk.Label(root, text="Подготовка к проверке обновлений...")
    status_label.pack(pady=5)

    # create file label
    file_label = ttk.Label(root, text="", wraplength=350)
    file_label.pack(pady=5)

    # buttons
    button_frame = ttk.Frame(root)
    button_frame.place(relx=1.0, rely=1.0, anchor='se', x=-10, y=-10)

    btn = ttk.Button(button_frame, text="Установить", state=["disabled"], command=lambda: window_of_state_checking(root))
    btn.pack(side=RIGHT, padx=(5, 0))

    btn = ttk.Button(button_frame, text="Закрыть", state=["disabled"], command=root.destroy)
    btn.pack(side=RIGHT, padx=(5, 0))

    progress_callback = make_progress_callback(
        root, progress, status_label, file_label,
        on_complete=lambda: window_installation_complete(root)
    )

    threading.Thread(target=lambda: check_and_install(download_path, progress_callback), daemon=True).start()
    root.mainloop()

def window_installation_complete(root):

    for widget in root.winfo_children():
        widget.destroy()

    status_label = ttk.Label(root, text="Установка завершена успешно!")
    status_label.pack(pady=10)
    
    # buttons
    button_frame = ttk.Frame(root)
    button_frame.place(relx=1.0, rely=1.0, anchor='se', x=-10, y=-10)

    btn = ttk.Button(
                     button_frame,
                     text="Запустить",
                     command=lambda: [
                     os.chdir(download_path),
                     subprocess.Popen([str(download_path / updater)]),
                     root.destroy()
                     ]
                    )
    btn.pack(side=RIGHT, padx=(5, 0))

    btn = ttk.Button(button_frame, text="Закрыть", command=root.destroy)
    btn.pack(side=RIGHT, padx=(5, 0))

    root.mainloop()

if __name__ == "__main__":
    if get_os_code() == WINDOWS:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception as e:
            debug_print(f"Failed to set DPI awareness: {e}")
    if has_internet_connection():
        updater = get_updater()
        root = create_window()
        window_p1(root)
    else:
        debug_print("No internet connection available.")
        root = create_window(size="640x160")

        button_frame = ttk.Frame(root)
        button_frame.place(relx=0.5, rely=0.4, anchor='center')

        label = ttk.Label(button_frame, text="Соединение с интернетом отсутствует.\nПожалуйста, проверьте ваше подключение и повторите попытку.\nУбедитесь, что вы можете подключиться к auth.tdtunion.ru. Если вы в Украине, используйте VPN.")
        label.pack(pady=20)

        button_frame = ttk.Frame(root)
        button_frame.place(relx=1.0, rely=1.0, anchor='se', x=-10, y=-10)

        btn = ttk.Button(button_frame, text="Закрыть", command=root.destroy)
        btn.pack(side=RIGHT, padx=(5, 0))
        root.mainloop()

def make_progress_callback(root, progress, status_label, file_label, on_complete=None):
    def progress_callback(action, *args):
        progress.config(mode="determinate")

        if action == "total_files":
            total_files = args[0]
            progress.config(maximum=total_files)
            status_label.config(text=f"Проверка {total_files} файлов...")

        elif action == "checking":
            current_file, filename = args
            progress.config(value=current_file)
            file_label.config(text=f"Проверка: {filename}")
            root.update_idletasks()

        elif action == "total_downloads":
            total_downloads = args[0]
            progress.config(value=0, maximum=total_downloads)
            status_label.config(text=f"Скачивание {total_downloads} файлов...")

        elif action == "downloading":
            current_download, filename, total_downloads = args
            progress.config(value=0, maximum=100, mode="determinate")
            file_label.config(
                text=f"Скачивание: {filename}\nПодготовка..."
            )
            status_label.config(text=f"Файл {current_download} из {total_downloads}")

        elif action == "unpacking":
            current_download, filename, total_downloads = args
            progress.config(value=0, maximum=100, mode="indeterminate")
            file_label.config(
                text=f"Распаковка: {filename}\nПодготовка..."
            )
            status_label.config(text=f"Файл {current_download} из {total_downloads}")
        
        elif action == "up_to_date":
            status_label.config(text=args[0])
            file_label.config(text="")

        elif action == "complete":
            status_label.config(text=args[0])
            file_label.config(text="")
            root.after(0, on_complete)

        elif action == "error":
            status_label.config(text=f"Ошибка: {args[0]}")
            file_label.config(text="")
            root.after(5000, root.destroy)

        elif action == "downloading_progress":
            filename, percent = args
            progress.config(mode="determinate", maximum=100, value=percent)
            file_label.config(
                text=f"Скачивание: {filename}\n{percent:.1f}% завершено..."
            )
    return progress_callback
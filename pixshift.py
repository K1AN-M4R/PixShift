
import time
import shutil
import threading
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


DOWNLOADS = Path.home() / "Downloads"

CATEGORIES = {
    "Pictures": {
        ".jpg", ".jpeg", ".png", ".gif",
        ".webp", ".bmp", ".svg", ".tiff", ".ico"
    },

    "Documents": {
        ".pdf", ".doc", ".docx", ".txt",
        ".odt", ".xls", ".xlsx", ".ppt",
        ".pptx", ".csv", ".rtf", ".md",
        ".zip", ".rar", ".7z", ".tar",
        ".gz", ".bz2", ".xz"
    },

    "Videos": {
        ".mp4", ".mkv", ".avi", ".mov",
        ".wmv", ".webm", ".flv", ".m4v"
    },

    "Music": {
        ".mp3", ".wav", ".flac", ".aac",
        ".ogg", ".m4a", ".wma", ".opus"
    }
}

TEMP_EXTENSIONS = {
    ".crdownload", ".part", ".tmp", ".download"
}

lock = threading.Lock()


def get_destination(file):
    extension = file.suffix.lower()

    for folder, extensions in CATEGORIES.items():
        if extension in extensions:
            return Path.home() / folder

    return None


def wait_for_download(file):
    stable_count = 0
    previous_size = -1

    for _ in range(120):
        if not file.exists():
            return False

        try:
            current_size = file.stat().st_size
        except OSError:
            return False

        if current_size == previous_size:
            stable_count += 1
        else:
            stable_count = 0

        if stable_count >= 2:
            return True

        previous_size = current_size
        time.sleep(1)

    return False


def move_file(file):
    if file.suffix.lower() in TEMP_EXTENSIONS:
        return

    destination_folder = get_destination(file)

    if destination_folder is None:
        return

    if not wait_for_download(file):
        return

    destination_folder.mkdir(parents=True, exist_ok=True)

    with lock:
        if not file.exists():
            return

        destination = destination_folder / file.name

        # Prevent overwriting
        counter = 1

        while destination.exists():
            destination = (
                destination_folder /
                f"{file.stem}_{counter}{file.suffix}"
            )
            counter += 1

        try:
            shutil.move(str(file), str(destination))
            print(f"[MOVED] {file.name} -> {destination_folder.name}/")

        except OSError as error:
            print(f"[ERROR] {file.name}: {error}")


class PixShiftHandler(FileSystemEventHandler):

    def process(self, path):
        file = Path(path)

        if file.is_file():
            threading.Thread(
                target=move_file,
                args=(file,),
                daemon=True
            ).start()

    def on_created(self, event):
        if not event.is_directory:
            self.process(event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self.process(event.dest_path)


def main():
    if not DOWNLOADS.exists():
        print("Downloads folder not found!")
        return

    observer = Observer()

    observer.schedule(
        PixShiftHandler(),
        str(DOWNLOADS),
        recursive=False
    )

    observer.start()

    print("=" * 35)
    print("       PixShift v2.0")
    print("=" * 35)
    print("Automatic File Organizer")
    print(f"Watching: {DOWNLOADS}")
    print("Status: Running")
    print("=" * 35)

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\nStopping PixShift...")
        observer.stop()

    observer.join()


if __name__ == "__main__":
    main()


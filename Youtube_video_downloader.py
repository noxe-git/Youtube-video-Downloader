"""YouTube video downloader with a small Flet UI.

Upgrades made:
- URL validation
- Selectable output directory
- Basic progress reporting using yt_dlp progress hooks
- Fixed syntax/logic bugs and improved messages
"""

import os
import re
import flet as ft
import yt_dlp

# default yt-dlp options (copied and extended per-download)
ydl_opts = {
    "format": "bestvideo+bestaudio/best",
    "outtmpl": "%(title)s.%(ext)s",
}


def main(page: ft.Page):
    page.title = "YouTube Video Downloader"
    page.theme_mode = ft.ThemeMode.DARK
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    # UI controls
    url_field = ft.TextField(label="Enter video URL", width=450)
    save_path = ft.TextField(label="Save to (directory)", width=450, value=os.getcwd())
    status = ft.Text("", size=14)
    progress = ft.ProgressBar(width=400)

    # helper: validate YouTube URL
    def is_valid_url(url: str) -> bool:
        if not url:
            return False
        youtube_regex = r"^(https?://)?(www\.)?(youtube\.com|youtu\.be)/.+$"
        return bool(re.match(youtube_regex, url))

    # progress hook for yt_dlp
    def make_progress_hook():
        def progress_hook(d):
            # d is a dict with download status info
            status_text = d.get("status")
            if status_text == "downloading":
                downloaded = d.get("downloaded_bytes") or 0
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                if total and downloaded:
                    try:
                        pct = downloaded / total
                    except Exception:
                        pct = 0.0
                    progress.value = pct
                    status.value = f"Downloading... {pct*100:0.1f}%"
                else:
                    status.value = f"Downloading..."
                page.update()
            elif status_text == "finished":
                progress.value = 1.0
                status.value = "Download finished. Finalizing..."
                page.update()
        return progress_hook

    # download handler
    def download_click(e):
        url = url_field.value.strip()
        if not is_valid_url(url):
            status.value = "Please enter a valid YouTube URL."
            status.color = ft.Colors.RED
            page.update()
            return

        # prepare options (copy default and update outtmpl if user provided a folder)
        opts = ydl_opts.copy()
        target_dir = save_path.value.strip() or os.getcwd()
        # create directory if not exists
        try:
            os.makedirs(target_dir, exist_ok=True)
        except Exception as err:
            status.value = f"Invalid save directory: {err}"
            status.color = ft.Colors.RED
            page.update()
            return

        opts["outtmpl"] = os.path.join(target_dir, "%(title)s.%(ext)s")
        opts["progress_hooks"] = [make_progress_hook()]

        # show progress UI
        status.value = "Starting download..."
        status.color = ft.Colors.WHITE
        progress.value = 0.0
        page.update()

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                # build filename from info
                title = info.get("title") or "video"
                ext = info.get("ext") or "mp4"
                file_name = f"{title}.{ext}"

                status.value = f"Downloaded: {file_name}"
                status.color = ft.Colors.GREEN
                progress.value = 1.0
                page.update()

        except yt_dlp.utils.DownloadError as err:
            status.value = f"Download failed: {err}"
            status.color = ft.Colors.RED
            page.update()
        except Exception as err:
            status.value = f"An unexpected error occurred: {err}"
            status.color = ft.Colors.RED
            page.update()

    # file picker result handler
    def on_pick(e: ft.FilePickerResultEvent):
        # when directory is picked, some backends set e.path; when files picked, e.files is set
        if hasattr(e, "path") and e.path:
            save_path.value = e.path
        elif e.files:
            # take directory of the first selected file
            save_path.value = os.path.dirname(e.files[0].path)
        page.update()

    def open_file_picker(e):
        file_picker = ft.FilePicker(on_result=on_pick)
        page.overlay.append(file_picker)
        # ask for a directory - this will open a directory picker where supported
        try:
            file_picker.get_directory_path()
        except Exception:
            # fallback: open file picker
            file_picker.pick_files(allow_multiple=False)
        page.update()

    def change_theme(e):
        page.theme_mode = (
            ft.ThemeMode.LIGHT if page.theme_mode == ft.ThemeMode.DARK else ft.ThemeMode.DARK
        )
        page.update()

    # layout
    page.add(
        ft.Column(
            [
                ft.Row([
                    ft.Text("YouTube Video Downloader", size=26),
                    ft.IconButton(icon=ft.Icons.SUNNY_SNOWING, tooltip="Toggle theme", on_click=change_theme),
                ], alignment=ft.MainAxisAlignment.CENTER),

                ft.Row([url_field], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([save_path, ft.ElevatedButton("Choose folder", on_click=open_file_picker)], alignment=ft.MainAxisAlignment.CENTER),

                ft.Row([
                    ft.ElevatedButton("Download", on_click=download_click),
                    ft.ElevatedButton("Clear", on_click=lambda e: clear_fields()),
                ], alignment=ft.MainAxisAlignment.CENTER),

                ft.Row([progress], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([status], alignment=ft.MainAxisAlignment.CENTER),
            ], spacing=20
        )
    )

    # helper: clear
    def clear_fields():
        url_field.value = ""
        progress.value = 0.0
        status.value = ""
        page.update()


if __name__ == "__main__":
    ft.app(target=main)
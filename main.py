import os
import sys
import shutil
from pathlib import Path

import yt_dlp
from rich.console import Console
from rich.progress import (
    Progress, SpinnerColumn, BarColumn, TextColumn,
    DownloadColumn, TransferSpeedColumn, TimeRemainingColumn,
)
from rich.prompt import Prompt
from rich.panel import Panel
from rich.table import Table
from rich import box
from rich.text import Text
from rich.align import Align


console = Console()


def _base_path():
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).parent


def _app_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).parent


DOWNLOAD_DIR = _app_dir() / "Descargas"


def find_ffmpeg():
    paths = [
        Path(sys.executable).parent / "ffmpeg_bin" / "ffmpeg.exe",
        Path.cwd() / "ffmpeg_bin" / "ffmpeg.exe",
        Path(__file__).parent / "ffmpeg_bin" / "ffmpeg.exe",
    ]
    for p in paths:
        if p.exists():
            return str(p)
    which = shutil.which("ffmpeg")
    if which:
        return which
    return None


def ensure_ffmpeg():
    exe_dir = Path(sys.executable).parent
    ffmpeg_dest = exe_dir / "ffmpeg_bin" / "ffmpeg.exe"
    if ffmpeg_dest.exists():
        return
    ffprobe_dest = exe_dir / "ffmpeg_bin" / "ffprobe.exe"
    src_ffmpeg = _base_path() / "ffmpeg_bin" / "ffmpeg.exe"
    src_ffprobe = _base_path() / "ffmpeg_bin" / "ffprobe.exe"
    if src_ffmpeg.exists():
        os.makedirs(exe_dir / "ffmpeg_bin", exist_ok=True)
        shutil.copy2(src_ffmpeg, ffmpeg_dest)
        if src_ffprobe.exists():
            shutil.copy2(src_ffprobe, ffprobe_dest)


def get_ydl_opts(progress_hook=None, output_dir=None):
    opts = {
        "format": "bestaudio/best",
        "outtmpl": str((output_dir or DOWNLOAD_DIR) / "%(title)s.%(ext)s"),
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "320",
        }],
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "extract_flat": False,
    }
    ffmpeg = find_ffmpeg()
    if ffmpeg:
        opts["ffmpeg_location"] = str(Path(ffmpeg).parent)
    if progress_hook:
        opts["progress_hooks"] = [progress_hook]
    return opts


def get_info(url):
    with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True}) as ydl:
        try:
            return ydl.extract_info(url, download=False)
        except Exception:
            return None


def count_playlist_entries(info):
    if info is None:
        return 0
    if "entries" in info and info["entries"] is not None:
        entries = info["entries"]
        if entries and isinstance(entries[0], dict):
            return len(entries)
        return len(entries)
    return 1


def format_duration(seconds):
    if not seconds:
        return "Desconocido"
    h, r = divmod(int(seconds), 3600)
    m, s = divmod(r, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def make_hook(progress, task_id):
    _shown = False
    def hook(d):
        nonlocal _shown
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            downloaded = d.get("downloaded_bytes", 0)
            if not _shown:
                info = d.get("info_dict") or {}
                title = info.get("title", "")
                if title:
                    progress.update(task_id, description=f"[cyan]{title}")
                _shown = True
            progress.update(
                task_id,
                completed=downloaded,
                total=total or 0,
            )
        elif d["status"] == "finished":
            progress.update(
                task_id,
                description="[green]Procesando audio...[/green]"
            )
    return hook


def download_single(url, title=""):
    cols = [
        TextColumn("[progress.description]{task.description}"),
        BarColumn(bar_width=40),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        DownloadColumn(),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
    ]
    with Progress(*cols, console=console) as p:
        lbl = title or "Descargando..."
        task_id = p.add_task(f"[cyan]{lbl}", total=None)
        opts = get_ydl_opts(progress_hook=make_hook(p, task_id))
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])


def download_playlist(urls):
    cols = [
        TextColumn("[progress.description]{task.description}"),
        BarColumn(bar_width=40),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        DownloadColumn(),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
    ]
    with Progress(*cols, console=console) as p:
        for idx, url in enumerate(urls, 1):
            task_id = p.add_task(
                f"[cyan][{idx}/{len(urls)}] Descargando...", total=None
            )
            opts = get_ydl_opts(progress_hook=make_hook(p, task_id))
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            p.update(task_id, description=f"[green]✓ [{idx}/{len(urls)}] Completado")


def show_header():
    console.clear()
    banner = Text()
    banner.append("  ===================================================\n", style="bright_blue")
    banner.append("                   MP3 Downloader\n", style="bold bright_blue")
    banner.append("         YouTube / SoundCloud - 320 kbps\n", style="bright_blue")
    banner.append("  ===================================================\n", style="bright_blue")
    console.print(Align.center(banner))
    console.print()


def show_info_table(fields):
    t = Table(show_header=False, box=box.ASCII, border_style="bright_blue")
    t.add_column(style="bright_blue", width=14)
    t.add_column(style="white")
    for label, value in fields:
        t.add_row(label, value)
    console.print(Panel(t, border_style="bright_blue"))


def main():
    show_header()

    os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    if getattr(sys, "frozen", False):
        ensure_ffmpeg()

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        console.print(Panel(
            "[yellow]ffmpeg no encontrado[/yellow]\n"
            "[white]Descargalo desde [bold]https://ffmpeg.org/download.html[/bold]\n"
            "y coloca [bold]ffmpeg.exe[/bold] en la carpeta:\n"
            f"[bold]{Path(sys.executable).parent / 'ffmpeg_bin'}[/bold][/white]",
            border_style="yellow"
        ))
        return

    primera = True

    while True:
        if not primera:
            url = Prompt.ask("[bold bright_blue]> Pega otro enlace o Enter para continuar (Ctrl+C para salir)[/bold bright_blue]").strip()
            if not url:
                continue
            console.clear()
        else:
            primera = False
            show_header()
            url = Prompt.ask("[bold bright_blue]> Pega el enlace (YouTube / SoundCloud)[/bold bright_blue]").strip()
            if not url:
                continue
            console.clear()

        show_header()
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            transient=True,
            console=console,
        ) as p:
            p.add_task("[cyan]Obteniendo informacion...", total=None)
            info = get_info(url)

        if info is None:
            show_header()
            console.print(Panel(
                "[red]No se pudo obtener informacion del enlace.\n"
                "Verifica que la URL sea correcta.[/red]",
                border_style="red"
            ))
            Prompt.ask("\n[grey54]Presiona Enter para continuar...[/grey54]")
            continue

        is_playlist = "entries" in info and info["entries"] is not None
        playlist_count = count_playlist_entries(info)

        show_header()

        if is_playlist and playlist_count > 1:
            title = info.get("title", "Sin titulo") or "Sin titulo"
            show_info_table([
                ("Tipo", "Lista de reproduccion"),
                ("Titulo", title),
                ("Canciones", str(playlist_count)),
            ])
            console.print()
            answer = Prompt.ask(
                f"[bold yellow]Descargar todos los {playlist_count} videos?[/bold yellow]",
                choices=["S", "N", "s", "n"],
                default="S"
            ).upper()
            urls_to_download = (
                [e["url"] if "url" in e else e["original_url"]
                 for e in info["entries"] if e]
                if answer == "S"
                else [url]
            )
        else:
            title = info.get("title", "Sin titulo")
            duration = format_duration(info.get("duration"))
            uploader = info.get("uploader", "Desconocido")
            show_info_table([
                ("Titulo", title),
                ("Autor", uploader),
                ("Duracion", duration),
            ])
            urls_to_download = [url]

        show_header()
        try:
            if len(urls_to_download) == 1:
                download_single(urls_to_download[0], title)
            else:
                download_playlist(urls_to_download)
        except Exception as e:
            console.print(f"\n[red]Error durante la descarga: {e}[/red]")
            Prompt.ask("\n[grey54]Presiona Enter para continuar...[/grey54]")
            continue

        show_header()
        console.print(Panel(
            f"[bold green]Descarga completada[/bold green]\n\n"
            f"[white]Archivo:[/white] [bold]{title}[/bold]\n"
            f"[white]Carpeta:[/white] [bold bright_blue]{DOWNLOAD_DIR}[/bold bright_blue]",
            border_style="green",
            box=box.ASCII,
        ))
        console.print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Descarga cancelada[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"\n[red]Error inesperado: {e}[/red]")
        sys.exit(1)

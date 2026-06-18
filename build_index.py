"""Build a static index.html with thumbnail previews of every generated map, for GitHub Pages."""

import socket
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parent
THUMB_DIR = ROOT / "thumbnails"
VIEWPORT = {"width": 480, "height": 320}
RENDER_WAIT_MS = 15000


def discover_maps() -> dict[str, list[str]]:
    maps = {}
    for folder in sorted(ROOT.iterdir()):
        if not folder.is_dir() or folder.name.startswith(".") or folder.name in {"mapkit", "thumbnails"}:
            continue
        html_files = sorted(p.name for p in folder.glob("*.html"))
        if html_files:
            maps[folder.name] = html_files
    return maps


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def wait_for_server(port: int, timeout: float = 10) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("localhost", port), timeout=0.5):
                return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError(f"http.server on port {port} never came up")


def build_thumbnails(maps: dict[str, list[str]], port: int) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport=VIEWPORT)
        page.on("pageerror", lambda exc: print(f"[pageerror] {exc}"))
        for folder, files in maps.items():
            out_dir = THUMB_DIR / folder
            out_dir.mkdir(parents=True, exist_ok=True)
            for name in files:
                url = f"http://localhost:{port}/{folder}/{name}"
                page.goto(url, wait_until="networkidle")
                page.wait_for_timeout(RENDER_WAIT_MS)
                out_path = out_dir / f"{Path(name).stem}.png"
                page.screenshot(path=str(out_path))
                print(f"Saved {out_path}")
        browser.close()


def build_index_html(maps: dict[str, list[str]]) -> None:
    sections = []
    for folder, files in maps.items():
        tiles = []
        for name in files:
            thumb = f"thumbnails/{folder}/{Path(name).stem}.png"
            href = f"{folder}/{name}"
            tiles.append(
                f'<a class="tile" href="{href}">'
                f'<img src="{thumb}" alt="{href}">'
                f'<div class="caption">{href}</div>'
                f"</a>"
            )
        sections.append(f"<section><h2>{folder}</h2><div class='grid'>{''.join(tiles)}</div></section>")

    html = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>Maps</title>
<style>
body {{ font-family: sans-serif; margin: 24px; }}
h2 {{ margin-top: 32px; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 16px; }}
.tile {{ text-decoration: none; color: inherit; border: 1px solid #ddd; border-radius: 6px; overflow: hidden; }}
.tile img {{ width: 100%; display: block; }}
.caption {{ padding: 6px 8px; font-size: 13px; word-break: break-all; }}
</style>
</head>
<body>
<h1>Maps</h1>
{"".join(sections)}
</body>
</html>
"""
    (ROOT / "index.html").write_text(html)
    print("Saved index.html")


def main() -> None:
    maps = discover_maps()
    if not maps:
        print("No HTML maps found.")
        return

    port = free_port()
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port)],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_for_server(port)
        build_thumbnails(maps, port)
    finally:
        server.terminate()
        server.wait()

    build_index_html(maps)


if __name__ == "__main__":
    main()

"""Check the assembled Vite frontend served by the API process."""

import json
from html.parser import HTMLParser
from pathlib import Path


class IndexAssets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = set()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag in {"script", "link"}:
            url = attributes.get("src" if tag == "script" else "href")
            if url and url.startswith("/assets/"):
                self.assets.add(url[1:])


def verify_frontend(dist: Path):
    index = IndexAssets()
    index.feed((dist / "index.html").read_text())
    manifest = json.loads((dist / ".vite/manifest.json").read_text())
    entry = manifest["index.html"]
    if entry["file"] not in index.assets or not set(entry.get("css", [])) <= index.assets:
        raise ValueError("Frontend entry references do not match the manifest")
    assets = index.assets | {"licenses/PHOTOGRAPHY.txt"}
    for record in manifest.values():
        assets.update([record["file"], *record.get("css", []), *record.get("assets", [])])
    for asset in assets:
        path = dist / asset
        if not path.resolve().is_relative_to(dist.resolve()) or not asset.startswith(
            ("assets/", "licenses/")
        ):
            raise ValueError("Invalid frontend asset path")
        with path.open("rb") as file:
            if not file.read(1):
                raise ValueError("Empty frontend asset")

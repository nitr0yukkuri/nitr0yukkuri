"""Refresh a static SVG from the public Discord invite; retain it on failures."""
import base64
import json
from pathlib import Path
from urllib.request import Request, urlopen

URL = "https://discord.com/api/v10/invites/ZUzsuH3cuA?with_counts=true"
OUTPUT = Path(__file__).resolve().parents[2] / "assets" / "discord-community.svg"
ICON = OUTPUT.with_name("discord-community-icon.png")

TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="640" height="96" viewBox="0 0 640 96" role="img" aria-labelledby="title desc">
  <title id="title">Event Share — {count} members</title>
  <desc id="desc">Japanese tech event Discord community; approximate member count.</desc>
  <rect x=".5" y=".5" width="639" height="95" rx="16" fill="#101419" stroke="#30363d"/>
  <image x="24" y="24" width="48" height="48" xlink:href="data:image/png;base64,{icon}"/>
  <g font-family="Arial, Helvetica, sans-serif">
    <text x="88" y="44" font-size="22" font-weight="700" fill="#f0f6fc">Event Share</text>
    <text x="88" y="64" font-size="12" fill="#a3aab5">Tech Event Community</text>
    <text x="614" y="47" text-anchor="end" font-size="33" font-weight="700" fill="#f0f6fc">{count}</text>
    <text x="614" y="66" text-anchor="end" font-size="12" fill="#a3aab5">Members</text>
  </g>
</svg>
"""


def render(count):
    if type(count) is not int or not 0 <= count <= 100_000_000:
        raise ValueError("Invalid Discord member count")
    icon = base64.b64encode(ICON.read_bytes()).decode("ascii")
    return TEMPLATE.format(count=f"{count:,}", icon=icon)


def main():
    request = Request(URL, headers={"User-Agent": "EventShareProfile/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=15) as response:
        data = json.load(response)
    svg = render(data["approximate_member_count"])
    if OUTPUT.exists() and OUTPUT.read_text(encoding="utf-8") == svg:
        return
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()

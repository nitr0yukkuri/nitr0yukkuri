"""Refresh a static SVG from the public Discord invite; retain it on failures."""
import json
from pathlib import Path
from urllib.request import Request, urlopen

URL = "https://discord.com/api/v10/invites/ZUzsuH3cuA?with_counts=true"
OUTPUT = Path(__file__).resolve().parents[2] / "assets" / "discord-community.svg"

TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" width="640" height="148" viewBox="0 0 640 148" role="img" aria-labelledby="title desc">
  <title id="title">Event Share — {count} members</title>
  <desc id="desc">Japanese tech event Discord community; approximate member count.</desc>
  <rect x=".5" y=".5" width="639" height="147" rx="16" fill="#101419" stroke="#30363d"/>
  <rect x="22" y="23" width="54" height="54" rx="15" fill="#5865f2"/>
  <path d="M38 42h22l5 15-8 5-3-4H44l-3 4-8-5z" fill="#fff"/>
  <circle cx="44" cy="50" r="2.7" fill="#5865f2"/><circle cx="54" cy="50" r="2.7" fill="#5865f2"/>
  <g font-family="Arial, Helvetica, sans-serif">
    <text x="92" y="43" font-size="22" font-weight="700" fill="#f0f6fc">Event Share</text>
    <text x="92" y="65" font-size="12" fill="#a3aab5">TECH EVENT COMMUNITY / JAPAN</text>
    <text x="24" y="106" font-size="14" fill="#c9d1d9">Conferences · Hackathons · Meetups · Scholarships</text>
    <text x="24" y="127" font-size="11" fill="#8b949e">DISCORD COMMUNITY  /  EST. NOV 2026</text>
    <text x="614" y="54" text-anchor="end" font-size="33" font-weight="700" fill="#f0f6fc">{count}</text>
    <text x="614" y="74" text-anchor="end" font-size="11" fill="#a3aab5">APPROX. MEMBERS</text>
    <text x="614" y="124" text-anchor="end" font-size="13" font-weight="700" fill="#a5b4fc">JOIN DISCORD ↗</text>
  </g>
</svg>
"""


def render(count):
    if type(count) is not int or not 0 <= count <= 100_000_000:
        raise ValueError("Invalid Discord member count")
    return TEMPLATE.format(count=f"{count:,}")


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

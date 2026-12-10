"""Refresh a static SVG from the public Discord invite; retain it on failures."""
import json
from pathlib import Path
from urllib.request import Request, urlopen

URL = "https://discord.com/api/v10/invites/ZUzsuH3cuA?with_counts=true"
OUTPUT = Path(__file__).resolve().parents[2] / "assets" / "discord-community.svg"

TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="640" height="96" viewBox="0 0 640 96" role="img" aria-labelledby="title desc">
  <title id="title">Event Share — {count} members</title>
  <desc id="desc">Japanese tech event Discord community; approximate member count.</desc>
  <rect x=".5" y=".5" width="639" height="95" rx="16" fill="#101419" stroke="#30363d"/>
  <image x="24" y="24" width="48" height="48" xlink:href="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAAYFBMVEWQjvZpZ/RHQ/N5efs3N+NHRPRWLvCAfvYqKrjg3/s6TutFPu5VVapIR/T8+/sAAAA7OfJHRfRJRvRFQvJGQvLo5/tVVf9ZV/O2tfjJyPkAAP/X1vpAPvOpqPhHRvh2dfVmpgEjAAAAIHRSTlP+/lICCZcS/gP+DU0D/f4A/tQ1tGr9A/7+/gH+/v4M/qkY5iwAAAHhSURBVHjalZaHlqsgEIZHjcneu4uMBanK+7/lYgGFNUb/c5Jjmc8pDAXopB/3G5szPSgt1GQK019Pv/KWnKouG0rVCvS0qclntQ9azEBPc3JJ9cP5gOv2jvhfKFBqJJdV0h56Wl4HSONCuuFgcgG0uwOQEWh7C2iA1reAHFQKIO5vTPK2SwA0HAZtFzMEOViCp8BLVk56NjKEuWsmMhMBzx3AdbVIasaY9HciAooNMLI6FuAhgFC9E98B/eaBvQUEHgA4VO+VHQCcnQAD/gFOMpiKe+DhzMFWqA6+FgBt+JiQB5fyD+BTlq6Z1ug0R8w8yz3wWEPyw8rdp1AspcFdahZjgK/PtQkFmBM1WZyEB0IKKRBiEgkQijqHJEMUW24mBsIw75L+55J++ec6HoddXzChw7WU6dAFQFQfxOL2Pu28GBjjpIfElQYWDbUHCFkNBc8G7dtKC0tCAUgCBB9uhHhmXy+bcYK+5wUxKeBeLk7sNL7oZEIPS7ubceM2RdFFs02V9ZEr835t2ppveU+ydG3M4tWvu7+23tpPCHnC9R1u3kkpqPFOTDmF/o6LWhXTttve2BMdoIrLQX27r8N0ghjbiwn0y1nDnTnyz07K52S/nGaUO3Q0XXuiMn/S2Z7+Ak9ygEuiwja1AAAAAElFTkSuQmCC"/>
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

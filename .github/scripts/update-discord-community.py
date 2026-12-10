"""Refresh a static SVG from the public Discord invite; retain it on failures."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

URL = "https://discord.com/api/v10/invites/ZUzsuH3cuA?with_counts=true"
OUTPUT = Path(__file__).resolve().parents[2] / "assets" / "discord-community.svg"
ICON = OUTPUT.with_name("discord-community-icon.svg")
SNAPSHOT = OUTPUT.with_name("discord-community.json")
HEARTBEAT = timedelta(minutes=90)

TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" width="640" height="96" viewBox="0 0 640 96" role="img" aria-labelledby="title desc">
  <title id="title">Event Share — {count} members</title>
  <desc id="desc">Japanese tech event Discord community; approximate member count.</desc>
  <rect x=".5" y=".5" width="639" height="95" rx="16" fill="#101419" stroke="#30363d"/>
  <g transform="translate(24 24) scale(0.75)" aria-hidden="true">{icon}</g>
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
    icon = ICON.read_text(encoding="utf-8").strip()
    return TEMPLATE.format(count=f"{count:,}", icon=icon)


def snapshot_text(count, now, previous):
    # Keep a bounded freshness heartbeat, without committing on every identical observation.
    if isinstance(previous, dict) and previous.get("source") == "discord" and type(previous.get("count")) is int and previous["count"] == count:
        try:
            observed = datetime.fromisoformat(previous["updatedAt"])
            if timedelta(0) <= now - observed < HEARTBEAT:
                return None
        except (KeyError, TypeError, ValueError):
            pass
    return json.dumps({"count": count, "updatedAt": now.isoformat(timespec="seconds"), "source": "discord"}, ensure_ascii=False, indent=2) + "\n"


def main():
    request = Request(URL, headers={"User-Agent": "EventShareProfile/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=15) as response:
        data = json.load(response)
    count = data["approximate_member_count"]
    svg = render(count)
    try:
        previous = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        previous = None
    snapshot = snapshot_text(count, datetime.now(timezone.utc), previous)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != svg:
        OUTPUT.write_text(svg, encoding="utf-8")
    if snapshot is not None:
        SNAPSHOT.write_text(snapshot, encoding="utf-8")


if __name__ == "__main__":
    main()

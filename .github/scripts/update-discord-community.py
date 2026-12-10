"""Refresh a static SVG from the public Discord invite; retain it on failures."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

URL = "https://discord.com/api/v10/invites/ZUzsuH3cuA?with_counts=true"
OUTPUT = Path(__file__).resolve().parents[2] / "assets" / "discord-community.svg"
ICON = OUTPUT.with_name("discord-community-icon.svg")
SNAPSHOT = OUTPUT.with_name("discord-community.json")
HEARTBEAT = timedelta(minutes=90)
STALE_AFTER = timedelta(hours=3)
MAX_ATTEMPTS = 3
MAX_RETRY_DELAY = 15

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


def fetch_count():
    request = Request(URL, headers={"User-Agent": "EventShareProfile/1.0", "Accept": "application/json"})
    for attempt in range(1, MAX_ATTEMPTS + 1):
        delay = 2 ** attempt
        try:
            with urlopen(request, timeout=15) as response:
                return json.load(response)["approximate_member_count"]
        except HTTPError as error:
            if error.code != 429 and not 500 <= error.code < 600:
                raise
            if error.code == 429:
                retry_after = error.headers.get("Retry-After") if error.headers else None
                if retry_after is not None:
                    try:
                        delay = float(retry_after)
                    except ValueError:
                        raise error
                    if not 0 <= delay <= MAX_RETRY_DELAY:
                        raise error
            reason = f"HTTP {error.code}"
        except (URLError, TimeoutError, ConnectionError):
            reason = "network error"
        if attempt == MAX_ATTEMPTS:
            raise RuntimeError(f"Discord request failed after {attempt} attempts: {reason}")
        print(f"::warning::Discord request failed ({reason}); retry {attempt + 1}/{MAX_ATTEMPTS} in {delay:g}s")
        time.sleep(delay)


def snapshot_fresh(previous, now):
    if not isinstance(previous, dict) or previous.get("source") != "discord":
        return False
    try:
        age = now - datetime.fromisoformat(previous["updatedAt"])
        return timedelta(0) <= age < STALE_AFTER
    except (KeyError, TypeError, ValueError):
        return False


def main():
    try:
        previous = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        previous = None
    if not snapshot_fresh(previous, datetime.now(timezone.utc)):
        print("::warning::Previous Discord snapshot is unverified or at least three hours old")
    count = fetch_count()
    svg = render(count)
    now = datetime.now(timezone.utc)
    snapshot = snapshot_text(count, now, previous)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != svg:
        OUTPUT.write_text(svg, encoding="utf-8")
    if snapshot is not None:
        SNAPSHOT.write_text(snapshot, encoding="utf-8")
    print(f"Discord count verified: {count}; observed at {now.isoformat(timespec='seconds')}; snapshot {'updated' if snapshot is not None else 'retained (fresh)'}")


if __name__ == "__main__":
    main()

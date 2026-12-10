"""Verify public Discord card assets after publication (stdlib only)."""
import json
import re
import subprocess
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError

ROOT = Path(__file__).resolve().parents[2]
BASE = "https://raw.githubusercontent.com/nitr0yukkuri/nitr0yukkuri"
FILES = ("discord-community.json", "discord-community.svg")


def verify_pair(snapshot, svg):
    data = json.loads(snapshot)
    count = data["count"]
    if type(count) is not int or count < 0 or data.get("source") != "discord":
        raise ValueError("Invalid or unverified snapshot")
    formatted = f"{count:,}"
    if f"<title id=\"title\">Event Share — {formatted} members</title>" not in svg:
        raise ValueError("SVG title and JSON count differ")
    if not re.search(r'font-size="33"[^>]*>' + re.escape(formatted) + r'</text>', svg):
        raise ValueError("Visible SVG count and JSON count differ")
    return count


def read_public(ref, filename):
    request = Request(f"{BASE}/{ref}/assets/{filename}", headers={"User-Agent": "EventSharePublicationCheck/1.0"})
    with urlopen(request, timeout=8) as response:
        return response.read().decode("utf-8")


def check_ref(ref, expected, attempts=3):
    for attempt in range(attempts):
        try:
            observed = tuple(read_public(ref, filename) for filename in FILES)
            verify_pair(*observed)
            if observed == expected:
                return True
        except (URLError, TimeoutError, ConnectionError, ValueError, KeyError):
            pass
        if attempt + 1 < attempts:
            time.sleep(5 * (attempt + 1))
    return False


def main():
    expected = tuple((ROOT / "assets" / filename).read_text(encoding="utf-8") for filename in FILES)
    count = verify_pair(*expected)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise RuntimeError("Invalid commit SHA")
    if not check_ref(commit, expected):
        raise RuntimeError("Commit-pinned public assets could not be verified")
    print(f"Commit-pinned public SVG and JSON verified: {count} members ({commit})")
    if check_ref("main", expected):
        print("Stable public raw URLs verified")
    else:
        print("::warning::Stable raw URLs did not match within the retry window; cache delay or concurrent publication is possible")
    print("Browser/profile image cache is not covered by this check")


if __name__ == "__main__":
    main()

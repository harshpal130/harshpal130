"""Regenerate both live SVG cards atomically from one snapshot."""
import json
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import city
import fish
from public_stats import fetch_public

ROOT = Path(__file__).resolve().parents[2]


def main():
    config = json.loads((ROOT / "profile.json").read_text())
    login = config["username"]
    accent = config["accent"]
    if len(accent) != 7 or not accent.startswith("#") or any(c not in "0123456789abcdefABCDEF" for c in accent[1:]):
        raise ValueError("Invalid accent")
    city.ACCENT = fish.ACCENT = accent
    fish.CELLS[:] = fish.palette(accent)
    token = os.environ.get("GITHUB_TOKEN")
    try:
        if not token:
            raise ValueError("No GraphQL token")
        stats = city.fetch(login, token)
        if not stats["weeks"] or len([d for w in stats["weeks"] for d in w["contributionDays"]]) < 364:
            raise ValueError("Incomplete GraphQL calendar")
        print("GraphQL snapshot received")
    except (Exception, SystemExit) as exc:
        print(f"GraphQL unavailable ({type(exc).__name__}); trying public GitHub data")
        stats = fetch_public(login, token)
        print("Public snapshot received")
    write_cards(stats)


def write_cards(stats):
    cards = {"city-3d.svg": city.render(stats), "fish.svg": fish.render(stats["weeks"], stats["total"])}
    for content in cards.values():
        ET.fromstring(content)
    target = ROOT / "profile"
    target.mkdir(exist_ok=True)
    for filename, content in cards.items():
        temp = target / (filename + ".tmp")
        temp.write_text(content, encoding="utf-8")
        temp.replace(target / filename)
    print(f"Generated two SVG cards from {stats['total']} contributions.")


if __name__ == "__main__":
    main()

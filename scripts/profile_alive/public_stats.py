"""Fetch the public contribution calendar and public repository stats.

Used if GraphQL contribution access is unavailable. No fabricated totals.
"""
import datetime as dt
import json
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import quote
from urllib.request import Request, urlopen

USER_AGENT = "harshpal130-profile-alive"
COLORS = {"JavaScript": "#f1e05a", "Python": "#3572A5", "Java": "#b07219",
          "CSS": "#563d7c", "HTML": "#e34c26", "TypeScript": "#3178c6",
          "Shell": "#89e051", "C++": "#f34b7d", "C": "#555555"}


class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.tips = {}
        self.tip = None
        self.in_heading = False
        self.heading = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and a.get("data-date") and a.get("id"):
            self.cells[a["id"]] = a["data-date"]
        if tag == "tool-tip" and a.get("for"):
            self.tip = a["for"]
            self.tips[self.tip] = ""
        if tag == "h2" and a.get("id") == "js-contribution-activity-description":
            self.in_heading = True

    def handle_data(self, data):
        if self.tip is not None:
            self.tips[self.tip] += data
        if self.in_heading:
            self.heading += data

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tip = None
        if tag == "h2":
            self.in_heading = False


def parse_calendar(page):
    parser = CalendarParser()
    parser.feed(page)
    days = []
    for id_, date in parser.cells.items():
        match = re.search(r"(No|[0-9,]+) contributions? on ", parser.tips.get(id_, ""), re.I)
        if not match:
            raise ValueError(f"Missing public contribution count for {date}")
        raw = match.group(1)
        count = 0 if raw.lower() == "no" else int(raw.replace(",", ""))
        d = dt.date.fromisoformat(date)
        days.append({"date": date, "weekday": (d.weekday() + 1) % 7, "contributionCount": count})
    days.sort(key=lambda d: d["date"])
    if not 364 <= len(days) <= 372:
        raise ValueError(f"Unexpected contribution calendar length: {len(days)}")
    if len({d["date"] for d in days}) != len(days):
        raise ValueError("Duplicate contribution dates")
    total = sum(d["contributionCount"] for d in days)
    headline = re.search(r"([0-9,]+)\s+contributions?", parser.heading)
    if headline and int(headline.group(1).replace(",", "")) != total:
        raise ValueError("Public contribution totals do not match")
    weeks = []
    for d in days:
        if not weeks or d["weekday"] == 0:
            weeks.append({"contributionDays": []})
        weeks[-1]["contributionDays"].append(d)
    return days, weeks, total


def get(url, token=None, is_json=False):
    headers = {"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json" if is_json else "text/html", "Accept-Language": "en-US"}
    if token and is_json:
        headers["Authorization"] = f"Bearer {token}"
    try:
        with urlopen(Request(url, headers=headers), timeout=45) as response:
            raw = response.read()
    except Exception:
        if token and is_json:
            return get(url, None, is_json)
        raise
    return json.loads(raw) if is_json else raw.decode("utf-8")


def summarize(login, html, repos, languages):
    days, weeks, total = parse_calendar(html)
    streak = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        streak = max(streak, run)
    lang_sizes = defaultdict(int)
    for r in repos:
        for k, size in languages.get(r["name"], {}).items():
            lang_sizes[k] += size
    langs = sorted(((k, (v, COLORS.get(k, "#8b949e"))) for k, v in lang_sizes.items()), key=lambda kv: -kv[1][0])
    return {"name": login, "weeks": weeks, "total": total, "commits": None, "prs": None,
            "stars": sum(r["stargazers_count"] for r in repos),
            "forks": sum(r["forks_count"] for r in repos),
            "repos": len(repos), "streak": streak,
            "active": sum(d["contributionCount"] > 0 for d in days),
            "peak": max(days, key=lambda d: d["contributionCount"]), "langs": langs,
            "source": "public GitHub data"}


def fetch_public(login, token=None):
    endpoint = "https://api.github.com"
    login = quote(login, safe="")
    html = get(f"https://github.com/users/{login}/contributions")
    repos = []
    page = 1
    while True:
        batch = get(f"{endpoint}/users/{login}/repos?per_page=100&page={page}", token, True)
        if not isinstance(batch, list):
            raise ValueError("Invalid repository response")
        repos.extend(r for r in batch if not r["fork"] and not r["private"])
        if len(batch) < 100:
            break
        page += 1
    def repo_language(r):
        return r["name"], get(f"{endpoint}/repos/{login}/{quote(r['name'], safe='')}/languages", token, True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        languages = dict(pool.map(repo_language, repos))
    return summarize(login, html, repos, languages)

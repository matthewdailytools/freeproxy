"""Discover public proxy lists without executing upstream repository code."""
import concurrent.futures
import datetime
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlencode

from collect import SOURCES, fetch, KINDS, normalize


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", path], timeout=40))


def candidates():
    since = datetime.date.today() - datetime.timedelta(days=30)
    query = urlencode(dict(q=f"topic:proxy-list archived:false stars:>=10 pushed:>={since}",
                           sort="stars", per_page=50))
    for repo in api("search/repositories?" + query)["items"]:
        slug, branch = repo["full_name"], repo["default_branch"]
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", slug, re.ASCII) or branch not in ("main", "master"):
            continue
        if slug.lower() == "matthewdailytools/freeproxy":
            continue
        try:
            tree = api(f"repos/{slug}/git/trees/{branch}?recursive=1")
        except subprocess.CalledProcessError:
            continue
        for item in tree["tree"]:
            path = item["path"]
            if item["type"] != "blob" or not 100 <= item.get("size", 0) <= 2000000:
                continue
            if not re.fullmatch(r"(?:(?:proxies|proxy|lists?|data|output|txt|raw)/){0,3}(?:http|socks4|socks5|mixed|all|proxies)\.txt", path, re.I):
                continue
            kind = Path(path).stem.lower()
            yield kind if kind in KINDS else "mixed", f"{slug}/{branch}/{path}"


def eligible(entries, known):
    return (20 <= len(entries) <= 50000 and len(entries - known) >= 10
            and all(normalize(p) == p for p in entries))


def main():
    known = set()
    paths = {path.lower() for _, _, path in SOURCES}
    names = {name for _, name, _ in SOURCES}
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        existing = list(pool.map(fetch, SOURCES))
    if sum(bool(entries) for _, entries in existing) < len(existing) * 0.8:
        raise SystemExit("Insufficient baseline coverage")
    for _, entries in existing:
        known.update(entries or ())
    added = []
    seen = set()
    attempts = 0
    for kind, path in candidates():
        owner, repo = path.split("/")[:2]
        name = f"auto-{owner}-{repo}-{kind}"
        if path.lower() in paths or name in names or owner in seen:
            continue
        attempts += 1
        _, entries = fetch((kind, name, path))
        if entries and eligible(entries, known):
            added.append((kind, name, path))
            print(name, len(entries), "unique additions", len(entries - known))
            known.update(entries)
            seen.add(owner)
        if len(added) >= 5 or attempts >= 35:
            break
    if added:
        with Path("sources.txt").open("a", encoding="ascii") as out:
            for row in added:
                print(*row, file=out)
    summary = f"Checked {attempts} candidate files. Added {len(added)} sources."
    print(summary)
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
            print(summary, *[row[2] for row in added], sep="\n\n", file=out)


if __name__ == "__main__":
    main()

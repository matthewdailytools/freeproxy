import base64
import concurrent.futures
import datetime
import ipaddress
import json
from pathlib import Path
import random
import re
import subprocess
import time
import urllib.request

SOURCES = [line.split() for line in Path(__file__).with_name("sources.txt").read_text().splitlines()
           if line.strip() and not line.startswith("#")]
KINDS = ("http", "https", "socks4", "socks5")
TARGET = "https://example.com/"


def normalize(line):
    match = re.fullmatch(r"(?:(https?|socks[45])://)?([0-9.]+):([0-9]{1,5})", line.strip())
    if not match:
        return
    kind, host, port = match.groups()
    try:
        addr = ipaddress.IPv4Address(host)
    except ValueError:
        return
    if addr.is_global and not addr.is_multicast and 0 < int(port) <= 65535:
        return f"{kind or 'http'}://{addr}:{int(port)}"


def probe(proxy):
    start = time.monotonic()
    try:
        result = subprocess.run(
            ["curl", "-q", "--silent", "--noproxy", "", "--proxy", proxy,
             "--connect-timeout", "5", "--max-time", "8", "--max-filesize", "65536",
             "--write-out", "%{http_code}", TARGET],
            capture_output=True, timeout=10)
    except subprocess.TimeoutExpired:
        return
    if (result.returncode == 0 and result.stdout.endswith(b"200")
            and b"<title>Example Domain</title>" in result.stdout[:-3]):
        return {"proxy": proxy, "elapsed_ms": round(1000 * (time.monotonic() - start))}


def parse_feed(raw, default="mixed"):
    if b"://" not in raw and b":" not in raw:
        compact = b"".join(raw.split())
        try:
            raw = base64.b64decode(compact + b"=" * (-len(compact) % 4), altchars=b"-_", validate=True)
        except ValueError:
            return set()
    entries = set()
    for line in raw.decode("utf-8-sig", errors="replace").splitlines():
        line = line.strip()
        if default != "mixed" and "://" not in line:
            line = default + "://" + line
        normalized = normalize(line)
        if normalized:
            entries.add(normalized)
        elif re.fullmatch(r"[a-zA-Z][a-zA-Z0-9+.-]{0,39}://[^\s]+(?:#.*)?", line) and len(line) <= 16384:
            kind, payload = line.split("://", 1)
            if kind.lower() in KINDS and not re.match(r"^(?:[^/]+@)?(?:[a-zA-Z0-9.-]+|\[[a-fA-F0-9:]+\]):[0-9]{1,5}(?:[/?#]|$)", payload):
                continue
            if kind.lower() in KINDS and re.fullmatch(r"[0-9.]+:[0-9]+", payload):
                continue
            entries.add(kind.lower() + "://" + payload)
    return entries


def save_group(out, name, entries):
    folder = out / name
    folder.mkdir(exist_ok=True)
    groups = {}
    for entry in sorted(entries):
        groups.setdefault(entry.split(":", 1)[0], []).append(entry)
    for old in folder.glob("protocol-*.txt"):
        old.unlink()
    for kind, values in groups.items():
        (folder / ("protocol-" + kind + ".txt")).write_text("\n".join(values)+"\n", encoding="utf-8")
    (folder / "all.txt").write_text("".join(v+"\n" for v in sorted(entries)), encoding="utf-8")
    return {kind: len(values) for kind, values in groups.items()}


def fetch(source):
    default, name, path = source
    try:
        with urllib.request.urlopen("https://raw.githubusercontent.com/" + path, timeout=25) as stream:
            raw = stream.read(8000001)
            if len(raw) > 8000000:
                raise OSError("Source too large")
            return name, parse_feed(raw, default)
    except OSError as error:
        print(name, type(error).__name__)
        return name, None


def main():
    candidates = set()
    sources = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        for name, entries in pool.map(fetch, SOURCES):
            sources[name] = None if entries is None else len(entries)
            candidates.update(entries or ())
    if not candidates:
        raise SystemExit("No candidates from either source")
    checked = []
    for kind in KINDS:
        pool = [p for p in candidates if p.startswith(kind + "://") and normalize(p) == p]
        checked.extend(random.sample(pool, min(200, len(pool))))
    random.shuffle(checked)
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as workers:
        passed = sorted(filter(None, workers.map(probe, checked)), key=lambda r: r["elapsed_ms"])
    report = dict(finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  sources=sources, unique=len(candidates), tested=len(checked),
                  passed=len(passed), target=TARGET)
    print(report)
    out = Path("data")
    out.mkdir(exist_ok=True)
    report["untested"] = save_group(out, "untested", candidates.difference(checked))
    report["failed"] = save_group(out, "failed", set(checked).difference(r["proxy"] for r in passed))
    for kind in (*KINDS, "all"):
        rows = [r["proxy"] for r in passed if kind == "all" or r["proxy"].startswith(kind + "://")]
        (out / (kind + ".txt")).write_text("".join(p + "\n" for p in rows), encoding="ascii")
    (out / "results.json").write_text(json.dumps(dict(report, results=passed), indent=2) + "\n",
                                      encoding="ascii")


if __name__ == "__main__":
    main()

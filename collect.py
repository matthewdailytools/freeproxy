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

SOURCES = {
    "Proxifly": "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/all/data.txt",
    "TheSpeedX": "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
}
KINDS = ("http", "socks4", "socks5")
TARGET = "https://example.com/"


def normalize(line):
    match = re.fullmatch(r"(?:(http|socks[45])://)?([0-9.]+):([0-9]{1,5})", line.strip())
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


def main():
    candidates = set()
    sources = {}
    for name, url in SOURCES.items():
        try:
            with urllib.request.urlopen(url, timeout=25) as stream:
                lines = stream.read(4000000).decode(errors="replace").splitlines()
            entries = set(filter(None, map(normalize, lines)))
            sources[name] = len(entries)
            candidates.update(entries)
        except OSError as error:
            sources[name] = None
            print(name, type(error).__name__)
    if not candidates:
        raise SystemExit("No candidates from either source")
    checked = []
    for kind in KINDS:
        pool = [p for p in candidates if p.startswith(kind + "://")]
        checked.extend(random.sample(pool, min(200, len(pool))))
    random.shuffle(checked)
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as workers:
        passed = sorted(filter(None, workers.map(probe, checked)), key=lambda r: r["elapsed_ms"])
    report = dict(finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  sources=sources, unique=len(candidates), tested=len(checked),
                  passed=len(passed), target=TARGET)
    print(report)
    if not passed:
        raise SystemExit("No successful checks, retaining previous snapshot")
    out = Path("data")
    out.mkdir(exist_ok=True)
    for kind in (*KINDS, "all"):
        rows = [r["proxy"] for r in passed if kind == "all" or r["proxy"].startswith(kind + "://")]
        (out / (kind + ".txt")).write_text("".join(p + "\n" for p in rows), encoding="ascii")
    (out / "results.json").write_text(json.dumps(dict(report, results=passed), indent=2) + "\n",
                                      encoding="ascii")


if __name__ == "__main__":
    main()

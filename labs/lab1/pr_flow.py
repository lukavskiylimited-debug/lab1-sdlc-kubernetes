#!/usr/bin/env python3
"""Flow metrics for a GitHub repository's pull requests (Lab 1, part B).

Usage:
    python3 labs/lab1/pr_flow.py OWNER/REPO --days 90 --exclude-bots

Reads the token from the GITHUB_TOKEN environment variable (never printed,
never written). Standard library only.

Outputs (default --out data):
    data/prs.csv        one row per PR touched in the window (+ all open PRs)
    data/metrics.json   throughput, time in system, WIP, age, Little's law
    data/charts/*.svg   throughput run chart, WIP chart, time-in-system histogram

Re-run the analysis offline with --from-csv data/prs.csv.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://api.github.com"
KNOWN_BOTS = {
    "k8s-ci-robot",
    "k8s-infra-cherrypick-robot",
    "k8s-triage-robot",
    "fejta-bot",
    "dependabot",
    "renovate",
}
FIELDS = ["number", "author", "is_bot", "created_at", "closed_at", "merged_at"]


# ---------------------------------------------------------------- fetching
def _get(url: str, token: str) -> tuple[list, str | None]:
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "pr-flow-lab",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.load(resp)
                link = resp.headers.get("Link", "")
                nxt = None
                for part in link.split(","):
                    if 'rel="next"' in part:
                        nxt = part[part.find("<") + 1 : part.find(">")]
                return body, nxt
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 502, 503) and attempt < 4:
                time.sleep(2 ** attempt * 5)
                continue
            raise
    raise RuntimeError("unreachable")


def is_bot_login(login: str) -> bool:
    low = login.lower()
    return (
        low.endswith("[bot]")
        or low.endswith("-bot")
        or low.endswith("-robot")
        or low in KNOWN_BOTS
    )


def is_bot(user: dict | None) -> bool:
    if not user:
        return True
    return user.get("type") == "Bot" or is_bot_login(user.get("login", ""))


def _record(pr: dict) -> dict:
    return {
        "number": pr["number"],
        "author": (pr.get("user") or {}).get("login", ""),
        "is_bot": is_bot(pr.get("user")),
        "created_at": pr["created_at"],
        "closed_at": pr.get("closed_at") or "",
        "merged_at": pr.get("merged_at") or "",
    }


def fetch(repo: str, since: datetime, token: str) -> list[dict]:
    """All open PRs + every PR updated since `since` (covers arrivals and departures)."""
    seen: dict[int, dict] = {}
    url = f"{API}/repos/{repo}/pulls?state=open&per_page=100"
    while url:
        page, url = _get(url, token)
        for pr in page:
            seen[pr["number"]] = _record(pr)
        print(f"  open PRs so far: {len(seen)}", file=sys.stderr)
    url = f"{API}/repos/{repo}/pulls?state=all&sort=updated&direction=desc&per_page=100"
    n_open = len(seen)
    while url:
        page, url = _get(url, token)
        stop = False
        for pr in page:
            if parse(pr["updated_at"]) < since:
                stop = True
                break
            seen[pr["number"]] = _record(pr)
        print(f"  updated PRs so far: {len(seen) - n_open}", file=sys.stderr)
        if stop:
            break
    return sorted(seen.values(), key=lambda r: r["number"])


# ---------------------------------------------------------------- analysis
def parse(ts: str) -> datetime | None:
    if not ts:
        return None
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile (p in 0..100)."""
    if not values:
        return float("nan")
    s = sorted(values)
    k = max(1, math.ceil(p / 100 * len(s)))
    return s[k - 1]


def analyse(records: list[dict], end: datetime, days: int, exclude_bots: bool) -> dict:
    start = end - timedelta(days=days)
    recs = [
        r for r in records
        if not (exclude_bots and (r["is_bot"] or is_bot_login(r["author"])))
    ]
    for r in recs:
        r["_c"] = parse(r["created_at"])
        r["_x"] = parse(r["closed_at"])
        r["_m"] = parse(r["merged_at"])

    in_win = lambda t: t is not None and start <= t < end  # noqa: E731
    arrivals = [r for r in recs if in_win(r["_c"])]
    departures = [r for r in recs if in_win(r["_x"])]
    merged = [r for r in recs if in_win(r["_m"])]

    # Throughput: merged PRs per full 7-day bucket, counted back from `end`.
    n_weeks = days // 7
    weekly = []
    for w in range(n_weeks, 0, -1):
        b_end = end - timedelta(days=7 * (w - 1))
        b_start = b_end - timedelta(days=7)
        weekly.append(
            {
                "week_start": b_start.date().isoformat(),
                "merged": sum(1 for r in merged if b_start <= r["_m"] < b_end),
            }
        )
    wk = [w["merged"] for w in weekly]
    wk_mean = statistics.mean(wk) if wk else 0.0
    wk_sd = statistics.stdev(wk) if len(wk) > 1 else 0.0

    # Time in system (created -> merged / closed), days.
    tis_merged = [(r["_m"] - r["_c"]).total_seconds() / 86400 for r in merged]
    tis_closed = [(r["_x"] - r["_c"]).total_seconds() / 86400 for r in departures]

    # WIP sampled at the end of each day in the window.
    daily_wip = []
    for d in range(1, days + 1):
        t = start + timedelta(days=d)
        n = sum(
            1 for r in recs if r["_c"] <= t and (r["_x"] is None or r["_x"] > t)
        )
        daily_wip.append({"date": t.date().isoformat(), "wip": n})

    open_now = [r for r in recs if r["_x"] is None or r["_x"] > end]
    ages = [(end - r["_c"]).total_seconds() / 86400 for r in open_now]

    # Little's law over the window: L = lambda * W.
    L = statistics.mean(w["wip"] for w in daily_wip) if daily_wip else 0.0
    lam_dep = len(departures) / days
    lam_arr = len(arrivals) / days
    W = statistics.mean(tis_closed) if tis_closed else 0.0
    wip_start = sum(
        1 for r in recs if r["_c"] <= start and (r["_x"] is None or r["_x"] > start)
    )

    def pct(vals):
        return {f"p{p}": round(percentile(vals, p), 2) for p in (50, 85, 95)}

    return {
        "window": {"start": start.isoformat(), "end": end.isoformat(), "days": days},
        "exclude_bots": exclude_bots,
        "counts": {
            "records_total": len(records),
            "records_after_bot_filter": len(recs),
            "bots_removed": len(records) - len(recs),
            "arrivals": len(arrivals),
            "departures": len(departures),
            "merged": len(merged),
            "closed_unmerged": len(departures) - len(merged),
        },
        "throughput_weekly": {
            "weeks": weekly,
            "mean": round(wk_mean, 2),
            "stdev": round(wk_sd, 2),
            "cv": round(wk_sd / wk_mean, 3) if wk_mean else None,
            "min": min(wk) if wk else None,
            "max": max(wk) if wk else None,
        },
        "time_in_system_days": {
            "merged": {**pct(tis_merged), "mean": round(statistics.mean(tis_merged), 2) if tis_merged else None},
            "all_closed": {**pct(tis_closed), "mean": round(W, 2)},
        },
        "wip": {
            "start": wip_start,
            "end": len(open_now),
            "daily_mean": round(L, 1),
            "daily": daily_wip,
            "age_days_open": {**pct(ages), "mean": round(statistics.mean(ages), 1) if ages else None},
            "open_older_than_90d": sum(1 for a in ages if a > 90),
            "open_older_than_365d": sum(1 for a in ages if a > 365),
        },
        "littles_law": {
            "L_avg_wip": round(L, 1),
            "lambda_departures_per_day": round(lam_dep, 2),
            "lambda_arrivals_per_day": round(lam_arr, 2),
            "W_mean_days_closed": round(W, 2),
            "lambda_x_W": round(lam_dep * W, 1),
            "ratio_L_over_lambdaW": round(L / (lam_dep * W), 2) if lam_dep * W else None,
            "stable_arrivals_eq_departures": abs(lam_arr - lam_dep) / max(lam_dep, 1e-9) < 0.05,
            "wip_growth": len(open_now) - wip_start,
        },
    }


# ---------------------------------------------------------------- charts
def _svg(width, height, body, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'font-family="sans-serif" font-size="11">'
        f'<rect width="100%" height="100%" fill="white"/>'
        f'<text x="{width/2}" y="18" text-anchor="middle" font-size="14" font-weight="bold">{title}</text>'
        f"{body}</svg>"
    )


def bar_chart(labels, values, title, ylabel, ref=None, ref_label=""):
    W, H, l, r, t, b = 760, 360, 55, 15, 35, 70
    pw, ph = W - l - r, H - t - b
    vmax = max(values + [ref or 0]) * 1.1 or 1
    bw = pw / len(values)
    out = [f'<line x1="{l}" y1="{t+ph}" x2="{l+pw}" y2="{t+ph}" stroke="#333"/>',
           f'<line x1="{l}" y1="{t}" x2="{l}" y2="{t+ph}" stroke="#333"/>',
           f'<text x="14" y="{t+ph/2}" transform="rotate(-90 14 {t+ph/2})" text-anchor="middle">{ylabel}</text>']
    for i in range(5):
        v = vmax * i / 4
        y = t + ph - ph * i / 4
        out.append(f'<text x="{l-5}" y="{y+4}" text-anchor="end">{v:.0f}</text>')
        out.append(f'<line x1="{l}" y1="{y}" x2="{l+pw}" y2="{y}" stroke="#ddd"/>')
    for i, (lab, v) in enumerate(zip(labels, values)):
        x = l + i * bw + bw * 0.15
        h = ph * v / vmax
        out.append(f'<rect x="{x:.1f}" y="{t+ph-h:.1f}" width="{bw*0.7:.1f}" height="{h:.1f}" fill="#4a78b5"/>')
        out.append(f'<text x="{x+bw*0.35:.1f}" y="{t+ph-h-3:.1f}" text-anchor="middle">{v:g}</text>')
        out.append(f'<text x="{x+bw*0.35:.1f}" y="{t+ph+12}" text-anchor="end" transform="rotate(-45 {x+bw*0.35:.1f} {t+ph+12})">{lab}</text>')
    if ref is not None:
        y = t + ph - ph * ref / vmax
        out.append(f'<line x1="{l}" y1="{y:.1f}" x2="{l+pw}" y2="{y:.1f}" stroke="#c0392b" stroke-dasharray="5,4"/>')
        out.append(f'<text x="{l+pw-4}" y="{y-4:.1f}" text-anchor="end" fill="#c0392b">{ref_label}</text>')
    return _svg(W, H, "".join(out), title)


def line_chart(labels, values, title, ylabel):
    W, H, l, r, t, b = 760, 360, 55, 15, 35, 70
    pw, ph = W - l - r, H - t - b
    vmin, vmax = min(values), max(values)
    pad = max(1, (vmax - vmin) * 0.1)
    lo, hi = vmin - pad, vmax + pad
    n = len(values)
    xs = [l + pw * i / max(1, n - 1) for i in range(n)]
    ys = [t + ph - ph * (v - lo) / (hi - lo) for v in values]
    out = [f'<line x1="{l}" y1="{t+ph}" x2="{l+pw}" y2="{t+ph}" stroke="#333"/>',
           f'<line x1="{l}" y1="{t}" x2="{l}" y2="{t+ph}" stroke="#333"/>',
           f'<text x="14" y="{t+ph/2}" transform="rotate(-90 14 {t+ph/2})" text-anchor="middle">{ylabel}</text>']
    for i in range(5):
        v = lo + (hi - lo) * i / 4
        y = t + ph - ph * i / 4
        out.append(f'<text x="{l-5}" y="{y+4}" text-anchor="end">{v:.0f}</text>')
        out.append(f'<line x1="{l}" y1="{y}" x2="{l+pw}" y2="{y}" stroke="#ddd"/>')
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    out.append(f'<polyline points="{pts}" fill="none" stroke="#4a78b5" stroke-width="2"/>')
    for i in range(0, n, max(1, n // 12)):
        out.append(f'<text x="{xs[i]:.1f}" y="{t+ph+12}" text-anchor="end" transform="rotate(-45 {xs[i]:.1f} {t+ph+12})">{labels[i]}</text>')
    return _svg(W, H, "".join(out), title)


def histogram(values, title, xlabel, edges):
    counts = [0] * (len(edges) - 1)
    for v in values:
        for i in range(len(edges) - 1):
            if edges[i] <= v < edges[i + 1]:
                counts[i] += 1
                break
    labels = [f"{edges[i]:g}-{edges[i+1]:g}" if math.isfinite(edges[i + 1]) else f">{edges[i]:g}" for i in range(len(counts))]
    return bar_chart(labels, counts, title, "PRs (" + xlabel + ")")


def write_charts(m: dict, records: list[dict], outdir: Path, repo: str) -> None:
    cdir = outdir / "charts"
    cdir.mkdir(parents=True, exist_ok=True)
    tw = m["throughput_weekly"]
    (cdir / "throughput_weekly.svg").write_text(
        bar_chart([w["week_start"] for w in tw["weeks"]], [w["merged"] for w in tw["weeks"]],
                  f"{repo}: merged PRs per week (bots excluded={m['exclude_bots']})",
                  "merged PRs", ref=tw["mean"], ref_label=f"mean {tw['mean']} (CV {tw['cv']})"),
        encoding="utf-8")
    d = m["wip"]["daily"]
    (cdir / "wip_daily.svg").write_text(
        line_chart([x["date"] for x in d], [x["wip"] for x in d],
                   f"{repo}: open PRs (WIP) at end of each day", "open PRs"),
        encoding="utf-8")
    start, end = parse(m["window"]["start"]), parse(m["window"]["end"])
    tis = []
    for r in records:
        if m["exclude_bots"] and (r["is_bot"] or is_bot_login(r["author"])):
            continue
        mg = parse(r["merged_at"])
        if mg and start <= mg < end:
            tis.append((mg - parse(r["created_at"])).total_seconds() / 86400)
    (cdir / "time_in_system_hist.svg").write_text(
        histogram(tis, f"{repo}: time in system of merged PRs (days)", "days",
                  [0, 1, 3, 7, 14, 30, 60, 90, 180, 365, math.inf]),
        encoding="utf-8")


# ---------------------------------------------------------------- io / main
def save_csv(records: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in records:
            w.writerow({k: r[k] for k in FIELDS})


def load_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["number"] = int(r["number"])
        r["is_bot"] = r["is_bot"] == "True"
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", help="OWNER/REPO")
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--exclude-bots", action="store_true")
    ap.add_argument("--out", default="data")
    ap.add_argument("--from-csv", help="skip the API; analyse a saved prs.csv")
    ap.add_argument("--end", help="ISO timestamp for window end (default: now, or run time stored in metrics)")
    a = ap.parse_args(argv)

    out = Path(a.out)
    if a.from_csv:
        records = load_csv(Path(a.from_csv))
        end = parse(a.end) if a.end else datetime.now(timezone.utc)
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            print("GITHUB_TOKEN is not set", file=sys.stderr)
            return 2
        end = parse(a.end) if a.end else datetime.now(timezone.utc).replace(microsecond=0)
        records = fetch(a.repo, end - timedelta(days=a.days), token)
        save_csv(records, out / "prs.csv")

    m = analyse(records, end, a.days, a.exclude_bots)
    m["repo"] = a.repo
    m["command"] = "python3 labs/lab1/pr_flow.py " + " ".join(argv if argv is not None else sys.argv[1:])
    (out / "metrics.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    write_charts(m, records, out, a.repo)

    tw, ts, ll, wip = m["throughput_weekly"], m["time_in_system_days"], m["littles_law"], m["wip"]
    print(f"{a.repo}  {m['window']['start'][:10]} .. {m['window']['end'][:10]}  bots excluded={a.exclude_bots}")
    print(f"counts: {m['counts']}")
    print(f"throughput/week: mean {tw['mean']}  sd {tw['stdev']}  CV {tw['cv']}  min {tw['min']}  max {tw['max']}")
    print(f"time in system (merged, days): {ts['merged']}")
    print(f"time in system (all closed, days): {ts['all_closed']}")
    print(f"WIP: start {wip['start']}  end {wip['end']}  mean {wip['daily_mean']}  age {wip['age_days_open']}  >90d {wip['open_older_than_90d']}  >365d {wip['open_older_than_365d']}")
    print(f"Little: L {ll['L_avg_wip']}  lambda {ll['lambda_departures_per_day']}/d  W {ll['W_mean_days_closed']} d  lambda*W {ll['lambda_x_W']}  L/(lambda*W) {ll['ratio_L_over_lambdaW']}  arrivals {ll['lambda_arrivals_per_day']}/d")
    return 0


if __name__ == "__main__":
    sys.exit(main())

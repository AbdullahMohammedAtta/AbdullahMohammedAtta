#!/usr/bin/env python3
"""Generate the profile stat cards as SVG files committed into this repo.

Runs inside GitHub Actions with the built-in GITHUB_TOKEN, so the images are
served by GitHub itself and do not depend on any third-party image service.

Writes: assets/cards/stats.svg, assets/cards/top-langs.svg, assets/cards/activity.svg
"""
import json
import os
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone

LOGIN = os.environ.get("GH_LOGIN", "AbdullahMohammedAtta")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = os.environ.get("OUT_DIR", "assets/cards")

BG = "#1a1b27"
BORDER = "#2f3550"
TITLE = "#70a5fd"
TEXT = "#c0caf5"
MUTED = "#7f89a8"
ACCENT = "#bf91f3"
RAMP = ["#22263a", "#2d3a5c", "#3f5c8f", "#5688c7", "#70a5fd"]
FONT = "Segoe UI, Ubuntu, Helvetica, Arial, sans-serif"


def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "profile-cards")
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def graphql(query, variables):
    body = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request("https://api.github.com/graphql", data=body)
    req.add_header("Accept", "application/json")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "profile-cards")
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def header(w, h, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">'
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="{BG}" '
        f'stroke="{BORDER}"/>'
    )


def stats_svg(d):
    w, h = 495, 205
    out = [header(w, h, "GitHub stats")]
    out.append(f'<text x="24" y="38" fill="{TITLE}" font-family="{FONT}" font-size="17" font-weight="600">{esc(d["name"])}&#39;s GitHub Stats</text>')
    rows = [
        ("Public repositories", f'{d["repos"]}'),
        ("Stars earned", f'{d["stars"]}'),
        ("Followers", f'{d["followers"]}'),
        ("Following", f'{d["following"]}'),
        ("On GitHub since", d["since"]),
    ]
    y = 74
    for i, (k, v) in enumerate(rows):
        x = 24 if i < 3 else 268
        yy = 74 + (i % 3) * 32
        out.append(f'<text x="{x}" y="{yy}" fill="{MUTED}" font-family="{FONT}" font-size="13">{esc(k)}</text>')
        out.append(f'<text x="{x}" y="{yy+17}" fill="{TEXT}" font-family="{FONT}" font-size="16" font-weight="700">{esc(v)}</text>')
    out.append(f'<text x="24" y="{h-14}" fill="{MUTED}" font-family="{FONT}" font-size="10">updated {d["today"]}</text>')
    out.append("</svg>")
    return "".join(out)


def langs_svg(d):
    w, h = 495, 205
    out = [header(w, h, "Most used languages")]
    out.append(f'<text x="24" y="38" fill="{TITLE}" font-family="{FONT}" font-size="17" font-weight="600">Most Used Languages</text>')
    langs = d["langs"][:5]
    total = sum(v for _, v in langs) or 1
    y = 64
    for name, val in langs:
        pct = val * 100.0 / total
        bar_w = int(380 * pct / 100.0)
        out.append(f'<text x="24" y="{y}" fill="{TEXT}" font-family="{FONT}" font-size="13">{esc(name)}</text>')
        out.append(f'<text x="{w-24}" y="{y}" fill="{MUTED}" font-family="{FONT}" font-size="12" text-anchor="end">{pct:.1f}%</text>')
        out.append(f'<rect x="24" y="{y+6}" width="447" height="7" rx="3.5" fill="#242938"/>')
        out.append(f'<rect x="24" y="{y+6}" width="{bar_w}" height="7" rx="3.5" fill="{ACCENT}"/>')
        y += 25
    out.append(f'<text x="24" y="{h-12}" fill="{MUTED}" font-family="{FONT}" font-size="10">by bytes of code across public repos, updated {d["today"]}</text>')
    out.append("</svg>")
    return "".join(out)


def activity_svg(d):
    days = d["days"]  # list of (date, count) oldest first, exactly whole weeks
    cell, gap, left, top = 11, 3, 30, 42
    weeks = len(days) // 7
    w = left + weeks * (cell + gap) + 20
    h = top + 7 * (cell + gap) + 46
    out = [header(w, h, "Contribution activity")]
    head = d.get("note") or f'{d["total"]} contributions in the last year'
    out.append(f'<text x="{left}" y="30" fill="{TITLE}" font-family="{FONT}" font-size="15" font-weight="600">{head}</text>')
    peak = max([c for _, c in days] + [1])
    for i, (day, count) in enumerate(days):
        col, row = i // 7, i % 7
        x = left + col * (cell + gap)
        y = top + row * (cell + gap)
        if count == 0:
            fill = RAMP[0]
        else:
            step = min(4, 1 + int(count * 4 / peak))
            fill = RAMP[step]
        out.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{fill}"><title>{day}: {count}</title></rect>')
    out.append(f'<text x="{left}" y="{h-18}" fill="{MUTED}" font-family="{FONT}" font-size="10">longest streak {d["longest"]} days · current streak {d["current"]} days · updated {d["today"]}</text>')
    out.append("</svg>")
    return "".join(out)


def collect():
    today = date.today().isoformat()
    user = api("/users/" + LOGIN)
    repos = api(f"/users/{LOGIN}/repos?per_page=100&type=owner&sort=pushed")
    stars = sum(r.get("stargazers_count", 0) for r in repos)
    forks = sum(r.get("forks_count", 0) for r in repos)
    langs = {}
    for r in sorted(repos, key=lambda r: r.get("size", 0), reverse=True)[:15]:
        if r.get("fork"):
            continue
        try:
            for k, v in api(f"/repos/{r['full_name']}/languages").items():
                langs[k] = langs.get(k, 0) + v
        except Exception:
            continue
    top = sorted(langs.items(), key=lambda kv: kv[1], reverse=True)[:6]
    stats = {
        "name": user.get("name") or LOGIN,
        "repos": user.get("public_repos", len(repos)),
        "stars": stars,
        "forks": forks,
        "followers": user.get("followers", 0),
        "following": user.get("following", 0),
        "since": (user.get("created_at") or "")[:4] or "-",
        "today": today,
        "langs": top,
    }
    days = None
    try:
        q = (
            "query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){"
            "contributionsCollection(from:$from,to:$to){contributionCalendar{weeks{"
            "contributionDays{date contributionCount}}}}}}"
        )
        to = datetime.now(timezone.utc)
        frm = to - timedelta(days=364)
        res = graphql(q, {"login": LOGIN, "from": frm.isoformat(), "to": to.isoformat()})
        weeks = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        flat = []
        for wk in weeks:
            for day in wk["contributionDays"]:
                flat.append((day["date"], day["contributionCount"]))
        flat = flat[-364:]
        while len(flat) % 7 != 0:
            flat.insert(0, (flat[0][0], 0))
        days = flat
    except Exception as e:
        print("contributions unavailable:", e, file=sys.stderr)
    act = None
    if days:
        counts = [c for _, c in days]
        longest = cur = best = 0
        for c in counts:
            cur = cur + 1 if c > 0 else 0
            longest = max(longest, cur)
        for c in reversed(counts):
            if c > 0:
                best += 1
            else:
                break
        act = {"days": days, "total": sum(counts), "longest": longest, "current": best, "today": today}
    return stats, act


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    if "--self-test" in sys.argv:
        stats = {"name": "Abdullah Mohamed", "repos": 13, "stars": 3, "forks": 0, "followers": 5,
                 "following": 5, "since": "2022", "today": date.today().isoformat(),
                 "langs": [("Dart", 812000), ("Python", 240000), ("C++", 51000), ("HTML", 18000), ("CMake", 9000)]}
        days = []
        for i in range(364):
            days.append(((date.today() - timedelta(days=363 - i)).isoformat(), (i * 7) % 9))
        act = {"days": days, "total": sum(c for _, c in days), "longest": 21, "current": 3,
               "today": date.today().isoformat()}
    else:
        stats, act = collect()
        if not act:
            zeros = [((date.today() - timedelta(days=363 - i)).isoformat(), 0) for i in range(364)]
            act = {"days": zeros, "total": 0, "longest": 0, "current": 0,
                   "today": date.today().isoformat(),
                   "note": "Contribution calendar unavailable - next run will retry"}
    open(os.path.join(OUT_DIR, "stats.svg"), "w").write(stats_svg(stats))
    open(os.path.join(OUT_DIR, "top-langs.svg"), "w").write(langs_svg(stats))
    if act:
        open(os.path.join(OUT_DIR, "activity.svg"), "w").write(activity_svg(act))
    print("wrote cards to", OUT_DIR)


if __name__ == "__main__":
    main()

"""Redraws Jeet's GitHub profile SVGs from live GitHub and LeetCode data.

Uses only Python's standard library. With GH_TOKEN / GITHUB_TOKEN set (as in
GitHub Actions), fetches full GraphQL stats; without a token, falls back to
public GitHub REST endpoints + the public contribution calendar so local runs
still render real live data.
"""
import base64
import datetime as dt
import json
import math
import os
import pathlib
import random
import re
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
ART, OUT = ROOT / "art", ROOT / "assets"
USER = os.environ.get("PROFILE_USER", "jeetchoudharidev")
LEETCODE = os.environ.get("LEETCODE_USER", "jeetchoudhari18")
DISPLAY_NAME = "Jeet"

# Neon cyber palette matching character.webp & stickers.webp
PANEL = "#090814"
SURFACE = "#121028"
LINE = "#28224c"
VIOLET = "#d946ef"
PURPLE = "#9d5cff"
CYAN = "#22d3ee"
CREAM = "#f5f3ff"
MUTED = "#a49ec4"

LEVELS = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}
EXTRA_WIDTHS = {"·": 280, "–": 500, "—": 750, "…": 780, "’": 220, "»": 560}
WIDTHS = json.loads((ART / "widths.json").read_text(encoding="utf-8"))
FONT = base64.b64encode((ART / "hanken-grotesk.woff2").read_bytes()).decode()
ICONS = json.loads((ART / "icons.json").read_text(encoding="utf-8"))

CSS = (
    "@font-face{font-family:HG;font-weight:300 700;"
    f"src:url(data:font/woff2;base64,{FONT}) format('woff2')}}"
    "text{font-family:HG,'Segoe UI',Helvetica,Arial,sans-serif;font-kerning:none}"
)
STILL = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
NEON_DEF = (
    f"<linearGradient id='neon' x1='0' y1='0' x2='1' y2='0'>"
    f"<stop offset='0%' stop-color='{VIOLET}'/>"
    f"<stop offset='50%' stop-color='{PURPLE}'/>"
    f"<stop offset='100%' stop-color='{CYAN}'/></linearGradient>"
    f"<linearGradient id='neonv' x1='0' y1='0' x2='0' y2='1'>"
    f"<stop offset='0%' stop-color='{VIOLET}'/>"
    f"<stop offset='100%' stop-color='{CYAN}'/></linearGradient>"
)


def width(content, size, weight=500):
    table = WIDTHS[str(weight)]
    return sum(table.get(c, EXTRA_WIDTHS.get(c, 560)) for c in str(content)) * size / 1000


def esc(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;")


def text(x, y, content, size=15, weight=500, fill=CREAM, anchor="start"):
    return (
        f"<text x='{x:g}' y='{y:g}' font-size='{size:g}' font-weight='{weight}' "
        f"fill='{fill}' text-anchor='{anchor}'>{esc(content)}</text>"
    )


def icon(name, x, y, size=18, fill=CYAN):
    return (
        f"<g transform='translate({x:g} {y:g}) scale({size / 24:g})' "
        f"fill='none' stroke='{fill}' stroke-width='2' stroke-linecap='round' "
        f"stroke-linejoin='round'>{ICONS['line'][name]}</g>"
    )


def fact(sign, x, y, line, size=15, fill=CYAN):
    """Icon + text line where *starred* spans render bold in CREAM."""
    parts = esc(line).split("*")
    words = "".join(
        f"<tspan font-weight='700' fill='{CREAM}'>{p}</tspan>" if i % 2 else p
        for i, p in enumerate(parts)
    )
    return (
        icon(sign, x, y - size * 0.87, size + 2, fill)
        + f"<text x='{x + size + 11:g}' y='{y:g}' font-size='{size:g}' "
        f"font-weight='500' fill='{MUTED}'>{words}</text>"
    )


def clip(name, size, room):
    name = str(name)
    while len(name) > 1 and width(name, size) > room:
        name = name[:-2].rstrip() + "\u2026"
    return name


def short(n):
    if n < 10000:
        return f"{n:,}"
    if n < 1000000:
        return f"{n / 1000:.1f}k"
    return f"{n / 1000000:.1f}M"


def many(n, word):
    return f"*{short(n)}* {word}{'' if n == 1 else 's'}"


def day(value):
    return dt.date.fromisoformat(value)


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    p, q = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(p, q))


def cyber(t):
    """Deep violet through neon magenta to electric cyan, matching activity intensity."""
    stops = [(0.0, "#5b21b6"), (0.35, "#9d4edd"), (0.68, "#e23cff"), (1.0, "#22d3ee")]
    t = max(0.0, min(1.0, t))
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if t <= b:
            return mix(ca, cb, (t - a) / (b - a))
    return stops[-1][1]


def motes(w, h, name, count_scale=1.0):
    """Subtle drifting cyber diamonds & micro-sparks behind card content."""
    pick = random.Random(f"motes-{name}")
    n = max(4, round(w * h / 48000 * count_scale))
    dots = []
    for i in range(n):
        x = pick.uniform(14, w - 14)
        y = pick.uniform(14, h - 14)
        r = pick.uniform(1.4, 2.8)
        col = VIOLET if i % 2 == 0 else CYAN
        op = pick.uniform(0.14, 0.28)
        dur = pick.uniform(5.0, 9.0)
        delay = -pick.uniform(0.0, dur)
        dots.append(
            f"<path class='m' style='animation-duration:{dur:.1f}s;animation-delay:{delay:.2f}s' "
            f"d='M{x:.1f} {y - r:.1f}l{r * 0.78:.1f} {r:.1f}l-{r * 0.78:.1f} {r:.1f}"
            f"l-{r * 0.78:.1f} -{r:.1f}z' fill='{col}' fill-opacity='{op:.2f}'/>"
        )
    css = ".m{animation:m ease-in-out infinite}@keyframes m{0%,100%{transform:translateY(0);opacity:.5}50%{transform:translateY(-4px);opacity:1}}"
    return css, "".join(dots)


def panel(w, h, name, rx=13):
    """Midnight obsidian panel with neon gradient border and subtle cyber motes."""
    css, particles = motes(w, h, name)
    clip_id = f"cp_{re.sub(r'[^a-zA-Z0-9]', '_', name)}"
    return (
        f"<style>{css}</style>"
        f"<clipPath id='{clip_id}'><rect x='1' y='1' width='{w - 2:g}' height='{h - 2:g}' rx='{rx}'/></clipPath>"
        f"<rect x='.75' y='.75' width='{w - 1.5:g}' height='{h - 1.5:g}' rx='{rx}' fill='{PANEL}'/>"
        f"<g clip-path='url(#{clip_id})'>{particles}</g>"
        f"<rect x='.75' y='.75' width='{w - 1.5:g}' height='{h - 1.5:g}' rx='{rx}' fill='none' stroke='url(#neon)' stroke-opacity='.65' stroke-width='1.5'/>"
    )


def svg(w, h, label, body, css="", defs=""):
    label = esc(label).replace("'", "&#39;")
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w:g} {h:g}' "
        f"width='{w:g}' height='{h:g}' role='img' aria-label='{label}'>"
        f"<defs>{NEON_DEF}{defs}</defs>"
        f"<style>{CSS}{css}{STILL}</style>{body}</svg>"
    )


# ---------------------------------------------------------------- GitHub data
def _token():
    return os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")


def ask(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": variables}).encode(),
        {"Authorization": f"Bearer {_token()}", "User-Agent": "jeet-profile-updater"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    if data.get("errors"):
        raise RuntimeError(data["errors"])
    return data["data"]


def count(field):
    """Fetch optional GraphQL count; returns None if GITHUB_TOKEN restricts it."""
    try:
        return ask("query($u:String!){user(login:$u){x:%s{totalCount}}}" % field, u=USER)["user"]["x"]["totalCount"]
    except Exception as problem:
        print(f"{field} not available: {type(problem).__name__}")
        return None


def streaks(history):
    """Compute current and longest active contribution streaks."""
    if not history:
        today_str = dt.date.today().isoformat()
        return {"now": 0, "now_from": today_str, "now_to": today_str,
                "best": 0, "best_from": today_str, "best_to": today_str}
    runs, run = [], []
    for date in sorted(history):
        if history[date]:
            run = run + [date]
        elif run:
            runs, run = runs + [run], []
    last = sorted(history)[-1]
    if not run and runs and (day(last) - day(runs[-1][-1])).days == 1:
        run = runs[-1]
    best = max(runs + [run], key=len)
    return {
        "now": len(run), "now_from": run[0] if run else last, "now_to": run[-1] if run else last,
        "best": len(best), "best_from": best[0] if best else last, "best_to": best[-1] if best else last,
    }


def _gh_headers(token=None):
    h = {"User-Agent": "Mozilla/5.0 (jeet-profile-updater)", "Accept": "application/vnd.github+json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def _fetch_external_prs(token=None):
    """Fetch recent public pull requests opened on external repositories."""
    try:
        q = f"is:pr author:{USER} -user:{USER} is:public"
        url = "https://api.github.com/search/issues?q=" + urllib.parse.quote(q) + "&sort=updated&order=desc&per_page=10"
        items = json.loads(_http_get(url, _gh_headers(token))).get("items", [])
        prs = []
        for item in items:
            repo = "/".join(item["repository_url"].split("/")[-2:])
            pr_info = item.get("pull_request") or {}
            state = "merged" if pr_info.get("merged_at") else ("open" if item.get("state") == "open" else "closed")
            prs.append({
                "repo": repo, "number": item["number"], "title": item["title"],
                "url": item["html_url"], "state": state, "updated": (item.get("updated_at") or "")[:10],
            })
        return prs
    except Exception as problem:
        print(f"External PR lookup skipped: {type(problem).__name__}")
        return None


def fetch_graphql():
    mine, own = f"author:{USER} is:public", f"user:{USER} is:public"
    searches = {
        "prs": f"{mine} is:pr", "issues": f"{mine} is:issue",
        "issue_open": f"{own} is:issue is:open", "issue_shut": f"{own} is:issue is:closed",
        "issue_skipped": f'{own} is:issue reason:"not planned"',
        "pr_open": f"{own} is:pr is:open draft:false", "pr_draft": f"{own} is:pr is:open draft:true",
        "pr_merged": f"{own} is:pr is:merged", "pr_closed": f"{own} is:pr is:closed is:unmerged",
    }
    data = ask(
        "query($u:String!){"
        + " ".join(f"{k}:search(type:ISSUE,query:{json.dumps(v)}){{issueCount}}" for k, v in searches.items())
        + """
      user(login:$u){createdAt followers{totalCount} following{totalCount} issueComments{totalCount}
        starredRepositories{totalCount} watching(privacy:PUBLIC){totalCount}
        pinnedItems(first:5,types:REPOSITORY){nodes{... on Repository{name}}}
        year:repositoriesContributedTo(privacy:PUBLIC,contributionTypes:[COMMIT,PULL_REQUEST]){totalCount}
        ever:repositoriesContributedTo(privacy:PUBLIC,includeUserRepositories:true,contributionTypes:[COMMIT,ISSUE,PULL_REQUEST,REPOSITORY]){totalCount}
        repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,orderBy:{field:PUSHED_AT,direction:DESC}){totalCount totalDiskUsage
          nodes{name url isFork stargazerCount forkCount watchers{totalCount} releases{totalCount}
            description homepageUrl pushedAt primaryLanguage{name} licenseInfo{spdxId}
            repositoryTopics(first:6){nodes{topic{name}}}
            languages(first:30){edges{size node{name}}}}}
        contributionsCollection{contributionYears contributionCalendar{totalContributions
          weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}""",
        u=USER,
    )
    user, year = data["user"], data["user"]["contributionsCollection"]
    days = [
        {
            "date": d["date"], "n": d["contributionCount"],
            "level": LEVELS[d["contributionLevel"]], "week": w, "day": d["weekday"],
        }
        for w, week in enumerate(year["contributionCalendar"]["weeks"])
        for d in week["contributionDays"]
    ]
    commits, reviews, history = 0, 0, {}
    for y in year["contributionYears"]:
        past = ask(
            """query($u:String!,$a:DateTime!,$b:DateTime!){user(login:$u){contributionsCollection(from:$a,to:$b){
              totalCommitContributions totalPullRequestReviewContributions
              contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}""",
            u=USER, a=f"{y}-01-01T00:00:00Z", b=f"{y}-12-31T23:59:59Z",
        )["user"]["contributionsCollection"]
        commits += past["totalCommitContributions"]
        reviews += past["totalPullRequestReviewContributions"]
        history.update({
            d["date"]: d["contributionCount"]
            for w in past["contributionCalendar"]["weeks"]
            for d in w["contributionDays"] if d["date"] <= days[-1]["date"]
        })
    history.update({d["date"]: d["n"] for d in days})
    repos, langs, licences, repo_meta = user["repositories"]["nodes"], {}, {}, {}
    for repo in repos:
        repo_meta[repo["name"]] = {
            "stars": repo["stargazerCount"],
            "forks": repo["forkCount"],
            "lang": (repo["primaryLanguage"] or {}).get("name") or "Code",
            "pushed": (repo["pushedAt"] or "")[:10],
            "desc": (repo.get("description") or "").strip(),
            "homepage": (repo.get("homepageUrl") or "").strip(),
            "topics": [t["topic"]["name"] for t in (repo.get("repositoryTopics") or {}).get("nodes", [])],
            "fork": bool(repo["isFork"]),
            "url": repo.get("url") or f"https://github.com/{USER}/{repo['name']}",
        }
        name = (repo["licenseInfo"] or {}).get("spdxId")
        if name and name != "NOASSERTION":
            licences[name] = licences.get(name, 0) + 1
        for edge in [] if repo["isFork"] else repo["languages"]["edges"]:
            langs[edge["node"]["name"]] = langs.get(edge["node"]["name"], 0) + edge["size"]
    return {
        **{k: data[k]["issueCount"] for k in searches},
        "commits": commits, "reviews": reviews,
        "comments": user["issueComments"]["totalCount"],
        "contributed": user["year"]["totalCount"],
        "contributed_ever": user["ever"]["totalCount"],
        "joined": user["createdAt"][:10],
        "followers": user["followers"]["totalCount"],
        "following": user["following"]["totalCount"],
        "starred": user["starredRepositories"]["totalCount"],
        "watching": user["watching"]["totalCount"],
        **{k: count(k) for k in ("organizations", "sponsoring", "sponsors", "packages")},
        "repos": user["repositories"]["totalCount"],
        "disk": user["repositories"]["totalDiskUsage"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "forks": sum(r["forkCount"] for r in repos),
        "watchers": sum(r["watchers"]["totalCount"] for r in repos),
        "releases": sum(r["releases"]["totalCount"] for r in repos),
        "licence": max(licences, key=licences.get) if licences else None,
        "languages": langs, "repo_meta": repo_meta,
        "pinned": [n["name"] for n in (user.get("pinnedItems") or {}).get("nodes", []) if n],
        "external_prs": _fetch_external_prs(_token()),
        "total": year["contributionCalendar"]["totalContributions"],
        "total_ever": sum(history.values()),
        "since": min((d for d in history if history[d]), default=days[-1]["date"]),
        "streak": streaks(history), "days": days,
    }


def _http_get(url, headers=None):
    h = {"User-Agent": "Mozilla/5.0 (jeet-profile-updater)"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=25) as res:
        return res.read().decode("utf-8", "ignore")


def _parse_contributions_html(html_text):
    pattern = re.compile(
        r'data-date="(\d{4}-\d{2}-\d{2})" id="(contribution-day-component-(\d+)-(\d+))" '
        r'data-level="(\d)"[^>]*></td>\s*<tool-tip[^>]*>([^<]+)</tool-tip>'
    )
    out = []
    for date_s, _, week_s, day_s, lvl_s, tip in pattern.findall(html_text):
        m = re.match(r"(\d+)\s+contribution", tip.strip())
        n = int(m.group(1)) if m else 0
        out.append({"date": date_s, "n": n, "level": int(lvl_s), "week": int(day_s), "day": int(week_s)})
    out.sort(key=lambda d: d["date"])
    return out


def fetch_public():
    """Unauthenticated fallback using public REST APIs and contribution HTML."""
    hdr = _gh_headers()
    user = json.loads(_http_get(f"https://api.github.com/users/{USER}", hdr))
    repos = json.loads(_http_get(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed", hdr))
    starred = json.loads(_http_get(f"https://api.github.com/users/{USER}/starred?per_page=100", hdr))

    def search_count(q):
        try:
            url = "https://api.github.com/search/issues?q=" + urllib.parse.quote(q) + "&per_page=1"
            return json.loads(_http_get(url, hdr))["total_count"]
        except Exception:
            return 0

    mine, own = f"author:{USER} is:public", f"user:{USER} is:public"
    pr_all = search_count(f"{mine} is:pr")
    issue_all = search_count(f"{mine} is:issue")
    issue_open = search_count(f"{own} is:issue is:open")
    issue_shut = search_count(f"{own} is:issue is:closed")
    issue_skipped = search_count(f'{own} is:issue reason:"not planned"')
    pr_open = search_count(f"{own} is:pr is:open draft:false")
    pr_draft = search_count(f"{own} is:pr is:open draft:true")
    pr_merged = search_count(f"{own} is:pr is:merged")
    pr_closed = search_count(f"{own} is:pr is:closed is:unmerged")

    trailing = _parse_contributions_html(_http_get(f"https://github.com/users/{USER}/contributions"))
    today_iso = dt.date.today().isoformat()
    if trailing:
        # Normalize weekday/week indices sequentially from trailing dates
        first_day = day(trailing[0]["date"])
        for d in trailing:
            dt_obj = day(d["date"])
            d["day"] = (dt_obj.weekday() + 1) % 7  # Sunday=0..Saturday=6
            d["week"] = ((dt_obj - first_day).days + ((first_day.weekday() + 1) % 7)) // 7

    history = {}
    joined_year = int(user["created_at"][:4])
    for y in range(joined_year, dt.date.today().year + 1):
        html_y = _http_get(f"https://github.com/users/{USER}/contributions?from={y}-01-01&to={y}-12-31")
        for d in _parse_contributions_html(html_y):
            if d["date"] <= (trailing[-1]["date"] if trailing else today_iso):
                history[d["date"]] = d["n"]
    for d in trailing:
        history[d["date"]] = d["n"]

    langs, licences, repo_meta = {}, {}, {}
    for r in repos:
        repo_meta[r["name"]] = {
            "stars": r["stargazers_count"], "forks": r["forks_count"],
            "lang": r["language"] or "Code", "pushed": (r["pushed_at"] or "")[:10],
            "desc": (r.get("description") or "").strip(),
            "homepage": (r.get("homepage") or "").strip(),
            "topics": r.get("topics") or [],
            "fork": bool(r.get("fork")),
            "url": r.get("html_url") or f"https://github.com/{USER}/{r['name']}",
        }
        lic = (r.get("license") or {}).get("spdx_id")
        if lic and lic != "NOASSERTION":
            licences[lic] = licences.get(lic, 0) + 1
        if not r.get("fork"):
            try:
                rl = json.loads(_http_get(r["languages_url"], hdr))
                for k, v in rl.items():
                    langs[k] = langs.get(k, 0) + v
            except Exception:
                pass

    return {
        "prs": pr_all, "issues": issue_all,
        "issue_open": issue_open, "issue_shut": issue_shut, "issue_skipped": issue_skipped,
        "pr_open": pr_open, "pr_draft": pr_draft, "pr_merged": pr_merged, "pr_closed": pr_closed,
        "commits": sum(history.values()), "reviews": 0, "comments": 0,
        "contributed": len({r["name"] for r in repos if not r.get("fork")}),
        "contributed_ever": len(repos),
        "joined": user["created_at"][:10],
        "followers": user["followers"], "following": user["following"],
        "starred": len(starred), "watching": 0,
        "organizations": None, "sponsoring": None, "sponsors": None, "packages": None,
        "repos": user["public_repos"], "disk": sum(r["size"] for r in repos),
        "stars": sum(r["stargazers_count"] for r in repos),
        "forks": sum(r["forks_count"] for r in repos),
        "watchers": sum(r["watchers_count"] for r in repos),
        "releases": 0,
        "licence": max(licences, key=licences.get) if licences else None,
        "languages": langs, "repo_meta": repo_meta,
        "pinned": [], "external_prs": _fetch_external_prs(),
        "total": sum(d["n"] for d in trailing),
        "total_ever": sum(history.values()),
        "since": min((d for d in history if history[d]), default=user["created_at"][:10]),
        "streak": streaks(history), "days": trailing,
    }


def fetch():
    if _token():
        return fetch_graphql()
    print("No GH_TOKEN/GITHUB_TOKEN set; using public REST fallback.")
    return fetch_public()


# ---------------------------------------------------------------- LeetCode
def get_json(url, body=None, headers=None):
    hdr = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Content-Type": "application/json", "Referer": f"https://leetcode.com/u/{LEETCODE}/"}
    if headers:
        hdr.update(headers)
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None, hdr)
    with urllib.request.urlopen(req, timeout=20) as res:
        return json.load(res)


_LC_LANG = {"cpp": "C++", "python3": "Python", "python": "Python", "java": "Java", "javascript": "JS", "typescript": "TS", "c": "C", "golang": "Go", "rust": "Rust"}


def _clean_recent(subs):
    seen, out = set(), []
    for s in subs or []:
        if s.get("statusDisplay", "Accepted") != "Accepted":
            continue
        slug = s.get("titleSlug") or ""
        if not slug or slug in seen:
            continue
        seen.add(slug)
        ts = s.get("timestamp")
        try:
            solved_at = dt.datetime.fromtimestamp(int(ts), dt.timezone.utc).strftime("%Y-%m-%d")
        except Exception:
            solved_at = ""
        out.append({
            "title": s.get("title", slug), "slug": slug,
            "lang": _LC_LANG.get(s.get("lang", ""), s.get("lang", "")), "date": solved_at,
        })
        if len(out) >= 5:
            break
    return out


def _lc_faisal():
    d = get_json(f"https://leetcode-api-faisalshohag.vercel.app/{LEETCODE}")
    if "totalSolved" not in d:
        raise ValueError("Missing totalSolved")
    return {
        "solved": d["totalSolved"], "easy": d["easySolved"], "medium": d["mediumSolved"], "hard": d["hardSolved"],
        "ranking": d.get("ranking") or 0, "recent": _clean_recent(d.get("recentSubmissions")),
    }


def _lc_alfa():
    s = get_json(f"https://alfa-leetcode-api.onrender.com/{LEETCODE}/solved")
    if "solvedProblem" not in s:
        raise ValueError("Missing solvedProblem")
    try:
        ac = get_json(f"https://alfa-leetcode-api.onrender.com/{LEETCODE}/acSubmission?limit=10").get("submission", [])
    except Exception:
        ac = []
    return {
        "solved": s["solvedProblem"], "easy": s["easySolved"], "medium": s["mediumSolved"], "hard": s["hardSolved"],
        "ranking": 0, "recent": _clean_recent(ac),
    }


def _lc_graphql():
    data = get_json(
        "https://leetcode.com/graphql",
        {
            "variables": {"u": LEETCODE},
            "query": """query($u:String!){
              matchedUser(username:$u){submitStatsGlobal{acSubmissionNum{difficulty count}} profile{ranking}}
              recentAcSubmissionList(username:$u,limit:10){title titleSlug timestamp lang}}""",
        },
    )["data"]
    n = {d["difficulty"]: d["count"] for d in data["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"]}
    return {
        "solved": n["All"], "easy": n["Easy"], "medium": n["Medium"], "hard": n["Hard"],
        "ranking": (data["matchedUser"].get("profile") or {}).get("ranking") or 0,
        "recent": _clean_recent(data.get("recentAcSubmissionList")),
    }


def leetcode():
    """Fetch solved counts and recent accepted submissions using resilient multi-API fallback."""
    last_err = None
    for provider in (_lc_faisal, _lc_alfa, _lc_graphql):
        try:
            raw = provider()
            rows = [("Easy", raw["easy"]), ("Medium", raw["medium"]), ("Hard", raw["hard"])]
            return {**raw, "big": f"{raw['solved']:,}", "label": "solved", "rows": rows}
        except Exception as err:
            last_err = err
    raise last_err


def leetcode_card(data):
    recent = data.get("recent", [])[:3]
    w, h = 500, 148 + (26 + len(recent) * 26 if recent else 0)
    body = panel(w, h, "leetcode")
    logo = ICONS["logos"]["LeetCode"]
    body += f"<svg x='24' y='20' width='20' height='20' viewBox='{logo['box']}'>{logo['art']}</svg>"
    body += text(52, 36, "LeetCode", 19, 700, CREAM)
    right_tag = f"{LEETCODE} · #{short(data['ranking'])}" if data.get("ranking") else LEETCODE
    body += text(w - 24, 36, right_tag, 13, 500, MUTED, "end")
    body += text(24, 82, data["big"], 36, 700, CREAM) + text(24, 104, "Problems solved", 13, 500, MUTED)
    x = w - 24
    diff_colors = {"Easy": "#22d3ee", "Medium": "#9d5cff", "Hard": "#d946ef"}
    for name, value in reversed(data["rows"]):
        body += text(x, 80, value, 19, 700, diff_colors.get(name, CREAM), "end") + text(x, 102, name, 12.5, 500, MUTED, "end")
        x -= max(width(value, 19, 700), width(name, 12.5)) + 18
    body += bar(24, 118, w - 48, [(data["easy"], "#22d3ee"), (data["medium"], "#9d5cff"), (data["hard"], "#d946ef")])
    if recent:
        body += f"<path d='M24 140H{w - 24}' stroke='{LINE}' stroke-width='1.2' fill='none'/>"
        body += text(24, 160, "Recent accepted", 13, 700, CYAN)
        for i, q in enumerate(recent):
            y = 186 + i * 26
            body += f"<path d='M29 {y - 9:.1f}l4 4.5-4 4.5-4-4.5z' fill='{VIOLET if i % 2 else CYAN}'/>"
            date_s = q["date"][5:] if q.get("date") else ""
            meta_s = f"{q['lang']}  ·  {date_s}".strip(" ·") if date_s else q.get("lang", "")
            mw = width(meta_s, 12, 500)
            body += text(42, y, clip(q["title"], 13.5, w - 76 - mw), 13.5, 500, CREAM)
            body += text(w - 24, y, meta_s, 12, 500, MUTED, "end")
    return svg(
        w, h,
        f"LeetCode: {LEETCODE}, {data['solved']} solved (Easy {data['easy']}, Medium {data['medium']}, Hard {data['hard']})",
        body,
    )


# ---------------------------------------------------------------- Hero art
def avatar():
    """Neon purple & cyan full-body developer portrait with glowing ambient aura and code motif."""
    w, h = 560, 888
    b = base64.b64encode((ART / "character.webp").read_bytes()).decode()
    defs = (
        f"<radialGradient id='aura' cx='50%' cy='52%' r='48%'>"
        f"<stop offset='0%' stop-color='{PURPLE}' stop-opacity='.42'/>"
        f"<stop offset='55%' stop-color='{CYAN}' stop-opacity='.16'/>"
        f"<stop offset='100%' stop-color='{PANEL}' stop-opacity='0'/></radialGradient>"
        f"<radialGradient id='floor' cx='50%' cy='50%' r='50%'>"
        f"<stop offset='0%' stop-color='#030208' stop-opacity='.82'/>"
        f"<stop offset='55%' stop-color='#1c1646' stop-opacity='.30'/>"
        f"<stop offset='100%' stop-color='{PANEL}' stop-opacity='0'/></radialGradient>"
        "<filter id='blur' x='-20%' y='-20%' width='140%' height='140%'><feGaussianBlur stdDeviation='14'/></filter>"
        "<mask id='face-safe'><g filter='url(#blur)'><rect width='560' height='888' fill='#fff'/>"
        "<ellipse cx='288' cy='166' rx='112' ry='124' fill='#000'/></g></mask>"
    )
    css, particles = motes(w, h, "avatar", 1.8)
    css += (
        ".c{animation:c 4.5s ease-in-out infinite}@keyframes c{0%,100%{opacity:.6;transform:translateY(0)}50%{opacity:1;transform:translateY(-4px)}}"
        ".a{animation:a 6s ease-in-out infinite}@keyframes a{0%,100%{opacity:.8}50%{opacity:1}}"
    )
    # Floating neon </> emblem in open upper-right corner (outer <g> positions, inner <g> animates)
    emblem = (
        "<g transform='translate(432 82)'><g class='c'>"
        "<path d='M26 8L8 24l18 16M58 8l18 16-18 16M48 4L36 44' fill='none' stroke='url(#neon)' "
        "stroke-width='5.5' stroke-linecap='round' stroke-linejoin='round'/></g></g>"
    )
    body = (
        f"<ellipse class='a' cx='278' cy='460' rx='262' ry='380' fill='url(#aura)'/>"
        f"<ellipse cx='262' cy='874' rx='188' ry='14' fill='url(#floor)'/>"
        f"<g mask='url(#face-safe)'>{particles}</g>"
        f"{emblem}"
        f"<image x='28' y='38' width='500' height='842' href='data:image/webp;base64,{b}'/>"
    )
    return svg(w, h, "Jeet sitting in a gaming chair wearing a black hoodie with a glowing </> symbol, lit in neon violet and electric cyan", body, css, defs)


def stickers():
    """Five chibi developer stickers aligned on a shared baseline with gentle staggered motion."""
    w, h = 500, 112
    b = base64.b64encode((ART / "stickers.webp").read_bytes()).decode()
    # Five aligned slots in 500-wide viewBox (847x172 sheet scaled to 492x100 at x=4, y=8)
    spans = [(0, 104.5), (104.5, 196.9), (196.9, 289.8), (289.8, 396.7), (396.7, 500)]
    defs = (
        f"<image id='st' x='4' y='8' width='492' height='100' href='data:image/webp;base64,{b}'/>"
        + "".join(f"<clipPath id='s{i}'><rect x='{a}' y='0' width='{b_x - a:g}' height='{h}'/></clipPath>" for i, (a, b_x) in enumerate(spans))
    )
    css = ".b{animation:b 4.4s ease-in-out infinite}@keyframes b{0%,100%{transform:translateY(0)}50%{transform:translateY(-1.8px)}}"
    groups = "".join(
        f"<g clip-path='url(#s{i})'><g class='b' style='animation-delay:{-i * 0.88:.2f}s'><use href='#st'/></g></g>"
        for i in range(5)
    )
    return svg(w, h, "Five chibi developer stickers", groups, css, defs)


# ---------------------------------------------------------------- Stats & Info Cards
def stats_card(data):
    w, h, run = 500, 356, data["streak"]
    rows = [
        ("star", "Stars earned", data["stars"], ""),
        ("commit", "Commits", data["commits"], ""),
        ("pull", "Pull requests", data["prs"], ""),
        ("issue", "Issues", data["issues"], ""),
        ("fork", "Contributed to", data["contributed"], "last year"),
    ]
    body = panel(w, h, "stats")
    # Neon double chevron + title + slanted accent bars
    body += "<path d='M26 31l7 7-7 7M35 31l7 7-7 7' fill='none' stroke='url(#neon)' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'/>"
    body += text(50, 45, f"{DISPLAY_NAME}'s GitHub Stats", 21, 700, VIOLET)
    for k in range(6):
        bx = 412 + k * 10
        body += f"<path d='M{bx} 43l5-10h4l-5 10z' fill='{VIOLET if k < 3 else CYAN}' opacity='{0.45 + k * 0.09:.2f}'/>"

    for i, (sign, name, value, note) in enumerate(rows):
        y = 82 + i * 28
        body += icon(sign, 28, y - 14, 18, VIOLET if i % 2 == 0 else CYAN)
        body += text(58, y, name, 15.5, 500, CREAM)
        body += text(296, y, short(value), 16, 700, CREAM, "end")
        if note:
            body += text(66 + width(name, 15.5), y, note, 13, 500, MUTED)

    body += f"<path d='M322 72V202' stroke='{LINE}' stroke-width='1.5' fill='none'/>"

    total, cx, cy, r = sum(data["languages"].values()), 408, 136, 56
    body += "<circle cx='408' cy='136' r='56' fill='none' stroke='#1c183c' stroke-width='13'/>"
    if total:
        top = max(data["languages"], key=data["languages"].get)
        share = data["languages"][top] / total
        pct = share * 100
        body += (
            f"<circle cx='{cx}' cy='{cy}' r='{r}' fill='none' stroke='url(#neon)' stroke-width='13' "
            f"stroke-linecap='round' pathLength='100' stroke-dasharray='{pct:.2f} 100' "
            f"transform='rotate(-90 {cx} {cy})'/>"
        )
        body += text(cx, cy + 5, f"{pct:.0f}%", 29, 700, CREAM, "middle")
        body += text(cx, cy + 25, clip(top, 14, 84), 14, 500, MUTED, "middle")
    else:
        body += text(cx, cy + 8, "–", 28, 700, CREAM, "middle")

    body += f"<path d='M26 228H474M178 246V334M322 246V334' stroke='{LINE}' stroke-width='1.5' fill='none'/>"
    since = day(data["since"])
    cols = (
        (102, data["total_ever"], "Contributions", f"Since {since.day} {since:%b %Y}", "trophy", CYAN),
        (250, run["now"], "Current streak", when(run["now_from"], run["now_to"]) if run["now"] else "Starts today", "flame", VIOLET),
        (398, run["best"], "Longest streak", when(run["best_from"], run["best_to"]) if run["best"] else "Not yet", "zap", CYAN),
    )
    for x, value, name, note, sign, col in cols:
        val_s = f"{value:,}"
        w_val = width(val_s, 33, 700)
        shift = 14
        cls = " class='f'" if sign == "flame" else ""
        body += f"<g{cls}>{icon(sign, x - w_val / 2 - 17, 255, 25, col)}</g>"
        body += text(x + shift, 282, val_s, 33, 700, CREAM, "middle")
        body += text(x, 309, name, 14.5, 500, CREAM, "middle")
        body += text(x, 329, note, 12.5, 500, MUTED, "middle")

    label = (
        f"GitHub stats: Stars {data['stars']}, Commits {data['commits']}, Pull requests {data['prs']}, "
        f"Issues {data['issues']}, Contributed to {data['contributed']}. "
        f"{data['total_ever']} contributions since {data['since']}, current streak {run['now']}, longest streak {run['best']}."
    )
    return svg(w, h, label, body, ".f{animation:f 3s ease-in-out infinite}@keyframes f{0%,100%{opacity:1}50%{opacity:.55}}")


def when(a, b):
    a, b = day(a), day(b)
    if a == b:
        return f"{b.day} {b:%b}"
    return f"{a.day} to {b.day} {b:%b}" if (a.year, a.month) == (b.year, b.month) else f"{a.day} {a:%b} to {b.day} {b:%b}"


def bar(x, y, wide, parts):
    parts = [(n, c) for n, c in parts if n]
    if not parts:
        return f"<rect x='{x:g}' y='{y:g}' width='{wide:g}' height='8' rx='4' fill='#1c183c'/>"
    total, room, out = sum(n for n, _ in parts), wide - 2 * (len(parts) - 1), ""
    for n, colour in parts:
        long = room * n / total
        out += f"<rect x='{x:.1f}' y='{y:g}' width='{max(long, 1):.1f}' height='8' rx='{min(4, long / 2):.1f}' fill='{colour}'/>"
        x += long + 2
    return out


def info_card(data, small=False):
    w, size, step = (440, 14, 26) if small else (846, 15, 27)
    left, middle, right = (20, 226, 20) if small else (28, 286, 540)
    wide = w - right - (20 if small else 28)

    def block(x, y, facts):
        facts = [f for f in facts if f]
        return "".join(fact(sign, x, y + i * step, line, size) for i, (sign, line) in enumerate(facts))

    def known(key, sign, line):
        return None if data[key] is None else (sign, line(data[key]))

    last_day = day(data["days"][-1]["date"]) if data["days"] else dt.date.today()
    years = (last_day - day(data["joined"])).days // 365
    disk = data["disk"] / 1024
    top = 42 if small else 48
    y = top
    body = text(left, y, f"{DISPLAY_NAME} on GitHub", 20 if small else 21, 700, VIOLET)
    body += text(middle, y, "My last 14 days", 13, 500, MUTED)
    body += block(left, y + 30, [
        ("clock", f"Joined {many(years, 'year')} ago" if years else "Joined this year"),
        ("users", many(data["followers"], "follower")),
    ])
    fortnight = data["days"][-14:] if data["days"] else [{"n": 0}] * 14
    most = max(d["n"] for d in fortnight) or 1
    for i, d in enumerate(fortnight):
        colour = cyber(0.2 + 0.8 * math.sqrt(d["n"] / most)) if d["n"] else "#1f1a3e"
        body += (
            f"<path class='d' style='animation-delay:{i * 0.12:.2f}s' "
            f"d='M{middle + 5 + i * 14} {y + 15}l5.5 9.5l-5.5 9.5l-5.5 -9.5z' fill='{colour}'/>"
        )
    body += block(middle, y + 30 + step, [("fork", f"Contributed to {many(data['contributed_ever'], 'repo')}")])
    y += 30 + step + (42 if small else 45)
    body += text(left, y, "Activity", 17, 700, CYAN) + text(middle, y, "Community", 17, 700, CYAN)
    body += block(left, y + step + 2, [
        ("commit", many(data["commits"], "commit")),
        ("review", many(data["reviews"], "pull request") + " reviewed"),
        ("pull", many(data["prs"], "pull request") + " opened"),
        ("issue", many(data["issues"], "issue") + " opened"),
        ("chat", many(data["comments"], "issue comment")),
    ])
    body += block(middle, y + step + 2, [
        known("organizations", "org", lambda n: f"Member of {many(n, 'organization')}"),
        ("follow", f"Following {many(data['following'], 'user')}"),
        known("sponsoring", "heart", lambda n: f"Sponsoring {many(n, 'repo')}"),
        ("star", f"Starred {many(data['starred'], 'repo')}"),
        ("eye", f"Watching {many(data['watching'], 'repo')}"),
    ])
    y += step * 5 + (44 if small else 45)
    shelf = y
    body += text(left, y, f"{short(data['repos'])} {'repository' if data['repos'] == 1 else 'repositories'}", 17, 700, VIOLET)
    body += block(left, y + step + 2, [
        ("licence", f"Prefers *{data['licence']}* license" if data["licence"] else "No license picked yet"),
        ("tag", many(data["releases"], "release")),
        known("packages", "package", lambda n: many(n, "package")),
        ("disk", f"*{disk / 1024:.1f}* GB used" if disk >= 1024 else f"*{disk:.0f}* MB used"),
    ])
    body += block(middle, y + step + 2, [
        known("sponsors", "heart", lambda n: many(n, "sponsor")),
        ("star", many(data["stars"], "stargazer")),
        ("fork", many(data["forks"], "forker")),
        ("eye", many(data["watchers"], "watcher")),
    ])
    end = y + step * 4 + 2

    y = end + 46 if small else top
    body += text(right, y, "Issues and pull requests", 17, 700, VIOLET) + text(right, y + 22, "On my own repositories", 13, 500, MUTED)
    fresh, done, dull, faint = "#67e8f9", CYAN, PURPLE, "#524a7a"
    y += 56
    for title, room, parts in (
        ("Issues", 3, [
            ("issue", data["issue_open"], "open", fresh),
            ("review", max(0, data["issue_shut"] - data["issue_skipped"]), "closed", done),
            ("skipped", data["issue_skipped"], "skipped", dull),
        ]),
        ("Pull requests", 4 if small else 2, [
            ("pull", data["pr_open"], "open", fresh),
            ("merge", data["pr_merged"], "merged", done),
            ("closed", data["pr_closed"], "closed", dull),
            ("draft", data["pr_draft"], "drafts", faint),
        ]),
    ):
        body += text(right, y, title, 14.5, 700) + bar(right, y + 11, wide, [(n, c) for _, n, _, c in parts])
        for i, (sign, n, name, colour) in enumerate(parts):
            body += fact(sign, right + wide / room * (i % room), y + 43 + 25 * (i // room), f"*{short(n)}* {name}", 13.5, colour)
        y += 80

    y = y + 12 if small else shelf
    langs = sorted(data["languages"].items(), key=lambda kv: -kv[1])
    total = sum(data["languages"].values()) or 1
    body += text(right, y, f"{len(langs)} language{'' if len(langs) == 1 else 's'}", 17, 700, CYAN)
    shades = ["#22d3ee", "#818cf8", "#a855f7", "#d946ef", "#6366f1", "#4c3f7a"]
    body += bar(right, y + 14, wide, [(n, c) for (_, n), c in zip(langs, shades)])
    half = wide / 2
    for i, ((name, n), colour) in enumerate(zip(langs[:6], shades)):
        x, line = right + half * (i % 2), y + 48 + step * (i // 2)
        share, end_x = f"{n / total * 100:.0f}%" if n / total >= 0.01 else "<1%", half - (0 if i % 2 else 14)
        body += (
            f"<path d='M{x + 5:.1f} {line - 12.5:.1f}l4.5 7.5l-4.5 7.5l-4.5 -7.5z' fill='{colour}'/>"
            + text(x + 16, line, clip(name, 14, end_x - 22 - width(share, 13)), 14)
            + text(x + end_x, line, share, 13, 500, MUTED, "end")
        )
    h = (y + 48 + step * 2 if small else end) + 28
    label = (
        f"{DISPLAY_NAME} on GitHub: {data['commits']} commits, {data['prs']} pull requests, {data['issues']} issues, "
        f"{data['repos']} repositories, {data['stars']} stars, {data['followers']} followers."
    )
    return svg(w, h, label, panel(w, h, "info") + body, ".d{animation:d 5s ease-in-out infinite}@keyframes d{0%,30%,100%{opacity:1}12%{opacity:.45}}")


def highlights(data):
    weekdays = [0] * 7
    for d in data["days"]:
        weekdays[d["day"]] += d["n"]
    return {
        "best": max((d["n"] for d in data["days"]), default=0),
        "average": data["total"] / max(1, len(data["days"])),
        "active": sum(d["n"] > 0 for d in data["days"]),
        "weekday": ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"][weekdays.index(max(weekdays))],
    }


def _cyber_bar(t):
    """Vibrant neon cyber palette matching the cosmic frame: violet -> vivid magenta -> electric blue -> peak cyan."""
    stops = [(0.0, "#7c3aed"), (0.38, "#f02eff"), (0.72, "#5b7cff"), (0.88, "#38bdf8"), (1.0, "#00f0ff")]
    t = max(0.0, min(1.0, t))
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if t <= b:
            return mix(ca, cb, (t - a) / (b - a))
    return stops[-1][1]


def year_card(data):
    """3D isometric contribution deck inside cosmic neon cyber HUD frame."""
    w, h = 846, 477
    days, facts, run, tall = data["days"], highlights(data), data["streak"], 62.0
    most = max((d["n"] for d in days), default=1) or 1
    frame_b64 = base64.b64encode((ART / "year_frame.webp").read_bytes()).decode()

    # Exact bilinear corner mapping tucked cleanly inside the 1670x942 cyber deck rails
    tl = (395.0 * w / 1670, 194.0 * h / 942)
    bl = (224.0 * w / 1670, 288.0 * h / 942)
    tr = (1596.0 * w / 1670, 682.0 * h / 942)
    br = (1446.0 * w / 1670, 792.0 * h / 942)

    def pt(wi, di):
        u, v = wi / 53.0, di / 7.0
        return (
            (1 - u) * (1 - v) * tl[0] + u * (1 - v) * tr[0] + (1 - u) * v * bl[0] + u * v * br[0],
            (1 - u) * (1 - v) * tl[1] + u * (1 - v) * tr[1] + (1 - u) * v * bl[1] + u * v * br[1],
        )

    defs = (
        "<linearGradient id='deck' x1='0' y1='0' x2='1' y2='1'>"
        "<stop offset='0%' stop-color='#08061c'/><stop offset='55%' stop-color='#080a26'/><stop offset='100%' stop-color='#070f32'/></linearGradient>"
        "<filter id='capglow' x='-35%' y='-35%' width='170%' height='170%'><feGaussianBlur stdDeviation='1.7' result='b'/>"
        "<feMerge><feMergeNode in='b'/><feMergeNode in='SourceGraphic'/></feMerge></filter>"
    )

    body = f"<image x='0' y='0' width='{w}' height='{h}' href='data:image/webp;base64,{frame_b64}'/>"

    # Cover baked grid deck cleanly with crisp dark cyber floor + subtle grid lines
    p_tl, p_tr, p_br, p_bl = pt(-0.15, -0.15), pt(53.15, -0.15), pt(53.15, 7.15), pt(-0.15, 7.15)
    body += (
        f"<polygon points='{p_tl[0]:.1f},{p_tl[1]:.1f} {p_tr[0]:.1f},{p_tr[1]:.1f} {p_br[0]:.1f},{p_br[1]:.1f} {p_bl[0]:.1f},{p_bl[1]:.1f}' "
        f"fill='url(#deck)' stroke='#3b82f6' stroke-opacity='.45' stroke-width='0.9'/>"
        f"<path d='M{p_tl[0]:.1f} {p_tl[1]:.1f}L{p_tr[0]:.1f} {p_tr[1]:.1f}' stroke='#60a5fa' stroke-width='1.5' stroke-opacity='.85' fill='none'/>"
        f"<path d='M{p_bl[0]:.1f} {p_bl[1]:.1f}L{p_br[0]:.1f} {p_br[1]:.1f}' stroke='url(#neon)' stroke-width='1.3' stroke-opacity='.8' fill='none'/>"
    )
    grid_paths = []
    for wi in range(54):
        a, b = pt(wi, 0), pt(wi, 7)
        grid_paths.append(f"M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}")
    for di in range(8):
        a, b = pt(0, di), pt(53, di)
        grid_paths.append(f"M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}")
    body += f"<path d='{''.join(grid_paths)}' stroke='#1f2c75' stroke-width='0.65' fill='none'/>"

    # Build weeks lookup and render bars back-to-front (week 0..52, day 0..6)
    weeks = {}
    for d in days:
        weeks.setdefault(d["week"], []).append(d)
    for week, group in weeks.items():
        group += [{"n": 0, "day": dw} for dw in range(7) if dw not in {d["day"] for d in group}]

    for week, group in sorted(weeks.items()):
        out = ""
        for d in sorted(group, key=lambda item: item["day"]):
            dw = d["day"]
            if not d["n"]:
                continue
            pad = 0.13
            q00 = pt(week + pad, dw + pad)
            q10 = pt(week + 1 - pad, dw + pad)
            q11 = pt(week + 1 - pad, dw + 1 - pad)
            q01 = pt(week + pad, dw + 1 - pad)
            t = math.sqrt(d["n"] / most)
            up = 5.5 + t * tall
            col = _cyber_bar(t)
            top_col = mix(col, "#ffffff", 0.65)
            left_col = col
            right_col = mix(col, "#1e1b6b", 0.36) if t < 0.85 else mix(col, "#0369a1", 0.35)
            s_tl, s_tr = pt(week + 0.05, dw + 0.05), pt(week + 0.95, dw + 0.05)
            s_br, s_bl = pt(week + 0.95, dw + 0.95), pt(week + 0.05, dw + 0.95)
            out += (
                f"<polygon points='{s_tl[0]:.1f},{s_tl[1]:.1f} {s_tr[0]:.1f},{s_tr[1]:.1f} "
                f"{s_br[0]:.1f},{s_br[1]:.1f} {s_bl[0]:.1f},{s_bl[1]:.1f}' "
                f"fill='#040310' stroke='{col}' stroke-opacity='{0.42 + 0.4 * t:.2f}' stroke-width='0.7'/>"
                f"<polygon points='{q01[0]:.1f},{q01[1]:.1f} {q11[0]:.1f},{q11[1]:.1f} "
                f"{q11[0]:.1f},{q11[1] - up:.1f} {q01[0]:.1f},{q01[1] - up:.1f}' fill='{left_col}'/>"
                f"<polygon points='{q11[0]:.1f},{q11[1]:.1f} {q10[0]:.1f},{q10[1]:.1f} "
                f"{q10[0]:.1f},{q10[1] - up:.1f} {q11[0]:.1f},{q11[1] - up:.1f}' fill='{right_col}'/>"
                f"<polygon points='{q00[0]:.1f},{q00[1] - up:.1f} {q10[0]:.1f},{q10[1] - up:.1f} "
                f"{q11[0]:.1f},{q11[1] - up:.1f} {q01[0]:.1f},{q01[1] - up:.1f}' "
                f"fill='{top_col}' stroke='#ffffff' stroke-opacity='0.75' stroke-width='0.6' filter='url(#capglow)'/>"
            )
        if out:
            body += f"<g class='w' style='animation-delay:{week * 0.11 - 9:.2f}s'>{out}</g>"

    # Dynamic sheared cyber-hex month pills (Jan..Dec) centered neatly on front skirt
    seen, badges = set(), []
    for d in days:
        if d["day"] == 0 and int(d["date"][8:]) <= 7 and d["date"][:7] not in seen:
            seen.add(d["date"][:7])
            badges.append((d["week"], f"{day(d['date']):%b}"))
    for i, (wk, label_m) in enumerate(badges):
        if i + 1 < len(badges) and badges[i + 1][0] - wk < 2.2:
            continue
        bx, by = pt(min(wk + 1.1, 52.1), 7.0)
        mx, my = bx - 4.2, by + 11.8
        body += (
            f"<g transform='translate({mx:.1f} {my:.1f}) skewY(22.47)'>"
            f"<polygon points='-16,-5.2 -12,-9.5 12,-9.5 16,-5.2 16,5.2 12,9.5 -12,9.5 -16,5.2' "
            f"fill='#060618' stroke='url(#neon)' stroke-width='1.1' stroke-opacity='.92'/>"
            f"<text x='0' y='3.6' font-size='10.8' font-weight='700' fill='{CREAM}' text-anchor='middle'>{label_m}</text></g>"
        )

    # Dynamic HUD statistics in Top-Right and Bottom-Left cyber cards
    tx = 524.0
    active_lbl = "days active" if facts["active"] != 1 else "day active"
    act_s = short(facts["active"])
    body += (
        text(tx, 152.5, act_s, 15.5, 700, CREAM)
        + text(tx + width(act_s, 15.5, 700) + 7, 152.5, active_lbl, 12.8, 500, "#f1f5f9")
        + text(tx, 176.0, facts["weekday"], 15.5, 700, CREAM)
        + text(tx + width(facts["weekday"], 15.5, 700) + 7, 176.0, "is my busiest day", 12.8, 500, "#f1f5f9")
    )

    bx_hud = 104.0
    hud_rows = [
        (312.5, "Current streak", short(run["now"]), "day" if run["now"] == 1 else "days"),
        (336.5, "Best streak", short(run["best"]), "day" if run["best"] == 1 else "days"),
        (399.0, "Highest in a day", short(facts["best"]), ""),
        (424.5, "Average per day", f"{facts['average']:.1f}", ""),
    ]
    for ry, lbl_txt, val_txt, suffix in hud_rows:
        p1 = text(bx_hud, ry, lbl_txt, 12.5, 500, "#f1f5f9")
        vx = bx_hud + width(lbl_txt, 12.5, 500) + 5.5
        p2 = text(vx, ry, val_txt, 14.5, 700, CREAM)
        p3 = text(vx + width(val_txt, 14.5, 700) + 5.5, ry, suffix, 12.5, 500, "#f1f5f9") if suffix else ""
        body += p1 + p2 + p3

    css = ".w{animation:w 7s ease-in-out infinite}@keyframes w{0%,38%,100%{transform:translateY(0)}19%{transform:translateY(-3.5px)}}"
    return svg(
        w, h,
        f"{data['total']} contributions in the last year. {facts['active']} days active, best streak {run['best']} days, busiest on {facts['weekday']}s.",
        body, css, defs,
    )


# ---------------------------------------------------------------- Link Pills & Divider
LINKS = [
    ("Resume", "line", "resume"),
    ("Portfolio", "line", "globe"),
    ("LinkedIn", "logo", "LinkedIn"),
    ("LeetCode", "logo", "LeetCode"),
    ("GitHub", "logo", "GitHub"),
    ("Email", "line", "mail"),
]


def link_tile(name, kind, icon_key, place):
    w, h, first = 134, 50, name == "Resume"
    weight = 700 if first else 500
    x = (w - 22 - 9 - width(name, 15, weight)) / 2
    if kind == "line":
        stroke = PANEL if first else CYAN
        sign = f"<g class='l' style='animation-delay:{place * 0.25:.2f}s'>{icon(icon_key, x, 14, 22, stroke)}</g>"
    else:
        logo = ICONS["logos"][icon_key]
        sign = (
            f"<svg class='l' style='animation-delay:{place * 0.25:.2f}s' "
            f"x='{x:.1f}' y='14' width='22' height='22' viewBox='{logo['box']}'>{logo['art']}</svg>"
        )
    fill = "url(#neon)" if first else PANEL
    stroke = "url(#neon)" if first else "#3b2f6e"
    txt_col = PANEL if first else CREAM
    body = (
        f"<rect x='.75' y='2.5' width='{w - 1.5}' height='{h - 5}' rx='9' fill='{fill}' stroke='{stroke}' stroke-width='1.5'/>"
        + sign
        + text(round(x + 31, 1), 30.2, name, 15, weight, txt_col)
    )
    return svg(w, h, name, body, ".l{animation:l 8s ease-in-out infinite}@keyframes l{0%,16%,100%{transform:translateY(0)}8%{transform:translateY(-2px)}}")


def divider():
    """Cyber orbital rail divider featuring a stationary 9-body Solar System blinking sequentially in true space colors."""
    w, h, cy = 846, 86, 43
    # 9 bodies: 4 inner rocky left -> Sun center -> 4 outer giants right
    bodies = [
        ("Mercury", 215, 4.6, "#e7e5e4", "#a8a29e", "#57534e", "#e7e5e4"),
        ("Venus",   267, 6.2, "#fef3c7", "#f59e0b", "#b45309", "#fde047"),
        ("Earth",   319, 6.6, "#7dd3fc", "#2563eb", "#1e3a8a", "#38bdf8"),
        ("Mars",    371, 5.2, "#fca5a5", "#ef4444", "#7f1d1d", "#f87171"),
        ("Sun",     423, 11.2, "#fef9c3", "#f59e0b", "#ea580c", "#fbbf24"),
        ("Jupiter", 475, 8.6, "#fef3c7", "#d97706", "#7c2d12", "#fb923c"),
        ("Saturn",  527, 6.8, "#fef3c7", "#eab308", "#92400e", "#fde047"),
        ("Uranus",  579, 6.2, "#cffafe", "#22d3ee", "#0e7490", "#67e8f9"),
        ("Neptune", 631, 6.0, "#93c5fd", "#2563eb", "#1e1b4b", "#60a5fa"),
    ]
    defs = [
        f"<linearGradient id='rail-l' gradientUnits='userSpaceOnUse' x1='14' y1='0' x2='158' y2='0'>"
        f"<stop offset='0%' stop-color='{VIOLET}' stop-opacity='0'/>"
        f"<stop offset='45%' stop-color='{VIOLET}' stop-opacity='.65'/>"
        f"<stop offset='100%' stop-color='{VIOLET}' stop-opacity='1'/></linearGradient>",
        f"<linearGradient id='rail-r' gradientUnits='userSpaceOnUse' x1='688' y1='0' x2='832' y2='0'>"
        f"<stop offset='0%' stop-color='{CYAN}' stop-opacity='1'/>"
        f"<stop offset='55%' stop-color='{CYAN}' stop-opacity='.65'/>"
        f"<stop offset='100%' stop-color='{CYAN}' stop-opacity='0'/></linearGradient>",
        f"<linearGradient id='capstroke' x1='0' y1='0' x2='1' y2='0'>"
        f"<stop offset='0%' stop-color='{VIOLET}'/><stop offset='50%' stop-color='{PURPLE}'/><stop offset='100%' stop-color='{CYAN}'/></linearGradient>",
        "<filter id='sbglow' x='-30%' y='-30%' width='160%' height='160%'><feGaussianBlur stdDeviation='2.4'/></filter>",
        "<filter id='aura-s' x='-80%' y='-80%' width='260%' height='260%'><feGaussianBlur stdDeviation='4.2'/></filter>",
    ]
    for i, (name, x, r, hi, mid, lo, glow) in enumerate(bodies):
        defs.append(
            f"<radialGradient id='pb{i}' cx='35%' cy='32%' r='68%'>"
            f"<stop offset='0%' stop-color='{hi}'/><stop offset='55%' stop-color='{mid}'/><stop offset='100%' stop-color='{lo}'/></radialGradient>"
            f"<radialGradient id='pg{i}' cx='50%' cy='50%' r='50%'>"
            f"<stop offset='0%' stop-color='{glow}' stop-opacity='.95'/><stop offset='45%' stop-color='{glow}' stop-opacity='.45'/><stop offset='100%' stop-color='{glow}' stop-opacity='0'/></radialGradient>"
        )

    # Tapering 2D polygon laser blades (nonzero bbox so SVG gradients + blur render vividly), orbital sweep arcs & capsule
    body = (
        f"<polygon points='14,{cy} 158,{cy - 3.2} 158,{cy + 3.2}' fill='url(#rail-l)' opacity='.55' filter='url(#sbglow)'/>"
        f"<polygon points='14,{cy} 158,{cy - 1.1} 158,{cy + 1.1}' fill='url(#rail-l)'/>"
        f"<polygon points='832,{cy} 688,{cy - 3.2} 688,{cy + 3.2}' fill='url(#rail-r)' opacity='.55' filter='url(#sbglow)'/>"
        f"<polygon points='832,{cy} 688,{cy - 1.1} 688,{cy + 1.1}' fill='url(#rail-r)'/>"
        f"<rect x='158' y='{cy - 15}' width='530' height='30' rx='15' fill='none' stroke='url(#capstroke)' stroke-width='3.8' opacity='.35' filter='url(#sbglow)'/>"
        f"<rect x='158' y='{cy - 15}' width='530' height='30' rx='15' fill='{PANEL}' fill-opacity='.90' stroke='url(#capstroke)' stroke-width='1.55'/>"
        f"<rect x='163' y='{cy - 11.5}' width='520' height='23' rx='11.5' fill='none' stroke='url(#capstroke)' stroke-width='.7' stroke-opacity='.34'/>"
        # Orbital sweep arcs & crisp floating space sparkles matching cyber orbital motif
        f"<path d='M202 {cy - 15}Q262 5 {322} {cy - 15}' fill='none' stroke='{VIOLET}' stroke-opacity='.72' stroke-width='1.2'/>"
        f"<path d='M218 {cy + 15}Q268 79 {318} {cy + 15}' fill='none' stroke='{PURPLE}' stroke-opacity='.45' stroke-width='.95'/>"
        f"<path d='M528 {cy - 15}Q578 7 {628} {cy - 15}' fill='none' stroke='{CYAN}' stroke-opacity='.45' stroke-width='.95'/>"
        f"<path d='M524 {cy + 15}Q584 81 {644} {cy + 15}' fill='none' stroke='{CYAN}' stroke-opacity='.72' stroke-width='1.2'/>"
        f"<circle cx='116' cy='{cy - 9}' r='2.1' fill='{VIOLET}' opacity='.88'/><circle cx='96' cy='{cy + 8}' r='1.3' fill='{VIOLET}' opacity='.6'/>"
        f"<circle cx='286' cy='{cy + 27}' r='1.7' fill='{PURPLE}' opacity='.8'/><circle cx='556' cy='{cy - 27}' r='1.9' fill='{CYAN}' opacity='.85'/>"
        f"<circle cx='730' cy='{cy + 9}' r='2.1' fill='{CYAN}' opacity='.88'/><circle cx='752' cy='{cy - 9}' r='1.3' fill='{CYAN}' opacity='.6'/>"
    )

    # Render each stationary celestial body (resting ambient layer + sequential blinking highlight layer)
    for i, (name, x, r, hi, mid, lo, glow) in enumerate(bodies):
        cid = f"cp_p{i}"
        defs.append(f"<clipPath id='{cid}'><circle cx='{x}' cy='{cy}' r='{r:g}'/></clipPath>")
        detail = ""
        if name == "Mercury":
            detail = f"<circle cx='{x - 1.5}' cy='{cy - 1}' r='1' fill='#57534e' opacity='.65'/><circle cx='{x + 1.4}' cy='{cy + 1.3}' r='.8' fill='#44403c' opacity='.6'/>"
        elif name == "Venus":
            detail = f"<path d='M{x - r} {cy - 1.2}Q{x} {cy + 1.6} {x + r} {cy - 0.8}' fill='none' stroke='#fef9c3' stroke-width='1.3' opacity='.45'/>"
        elif name == "Earth":
            detail = (
                f"<path d='M{x - 3.5} {cy - 2}c1.4-.6 2.8.2 3.2 1.4.4 1.2-.5 2.4-1.8 2.8-1-.3-1.6-1.4-1.8-2.6z' fill='#22c55e' opacity='.9'/>"
                f"<path d='M{x + 1.5} {cy - 3}c1.1.3 2 1.3 1.8 2.5-.8.8-2.2.6-2.4-.5z' fill='#4ade80' opacity='.85'/>"
                f"<path d='M{x - 4} {cy - 4.2}Q{x} {cy - 2.6} {x + 4} {cy - 3.8}' fill='none' stroke='#ffffff' stroke-width='1.1' opacity='.55'/>"
            )
        elif name == "Mars":
            detail = f"<circle cx='{x + 1.6}' cy='{cy + 1.2}' r='1.7' fill='#7f1d1d' opacity='.55'/><ellipse cx='{x}' cy='{cy - r + 1.1}' rx='2.2' ry='.8' fill='#fee2e2' opacity='.65'/>"
        elif name == "Sun":
            detail = f"<circle cx='{x}' cy='{cy}' r='{r * 0.56:.1f}' fill='#fefce8' opacity='.85'/>"
        elif name == "Jupiter":
            detail = (
                f"<path d='M{x - r} {cy - 3.4}H{x + r}' stroke='#fef3c7' stroke-width='2.1' opacity='.72'/>"
                f"<path d='M{x - r} {cy + 0.5}H{x + r}' stroke='#9a3412' stroke-width='2.2' opacity='.75'/>"
                f"<path d='M{x - r} {cy + 4.0}H{x + r}' stroke='#fde68a' stroke-width='1.6' opacity='.68'/>"
                f"<ellipse cx='{x + 2.4}' cy='{cy + 2.3}' rx='2.1' ry='1.3' fill='#ea580c' opacity='.9'/>"
            )
        elif name == "Uranus":
            detail = f"<path d='M{x - r} {cy}H{x + r}' stroke='#cffafe' stroke-width='1.2' opacity='.45'/>"
        elif name == "Neptune":
            detail = f"<path d='M{x - r + 1} {cy - 1.5}Q{x} {cy - 0.2} {x + r - 1} {cy - 1.2}' fill='none' stroke='#93c5fd' stroke-width='1.2' opacity='.65'/>"

        sphere = f"<circle cx='{x}' cy='{cy}' r='{r:g}' fill='url(#pb{i})'/><g clip-path='url(#{cid})'>{detail}</g>"
        if name == "Saturn":
            back_ring = f"<path d='M{x - 13.8} {cy + 2.8}A14 4 -16 0 1 {x + 13.8} {cy - 2.8}' fill='none' stroke='#d97706' stroke-width='2.2' opacity='.85'/>"
            front_ring = f"<path d='M{x - 13.8} {cy + 2.8}A14 4 -16 0 0 {x + 13.8} {cy - 2.8}' fill='none' stroke='#fde68a' stroke-width='2.4' opacity='.95'/>"
            art = back_ring + sphere + front_ring
            ring_hi = f"<ellipse cx='{x}' cy='{cy}' rx='15.8' ry='5.8' transform='rotate(-16 {x} {cy})' fill='none' stroke='{glow}' stroke-width='1.0' opacity='.7'/>"
        elif name == "Sun":
            corona = f"<circle cx='{x}' cy='{cy}' r='{r + 3.2:.1f}' fill='none' stroke='#fbbf24' stroke-width='.9' stroke-opacity='.55'/>"
            art = corona + sphere
            ring_hi = f"<circle cx='{x}' cy='{cy}' r='{r + 3.4:.1f}' fill='none' stroke='{glow}' stroke-width='1.2' opacity='.85'/>"
        elif name == "Uranus":
            ring_u = f"<ellipse cx='{x}' cy='{cy}' rx='2.4' ry='{r + 3.2:.1f}' transform='rotate(14 {x} {cy})' fill='none' stroke='#a5f3fc' stroke-width='.9' opacity='.5'/>"
            art = ring_u + sphere
            ring_hi = f"<circle cx='{x}' cy='{cy}' r='{r + 2.4:.1f}' fill='none' stroke='{glow}' stroke-width='1.1' opacity='.75'/>"
        else:
            art = sphere
            ring_hi = f"<circle cx='{x}' cy='{cy}' r='{r + 2.4:.1f}' fill='none' stroke='{glow}' stroke-width='1.2' opacity='.85'/>"

        delay = 0.0 if i == 0 else -(9 - i)
        bloom = f"<circle cx='{x}' cy='{cy}' r='{r * 2.5:.1f}' fill='url(#pg{i})' filter='url(#aura-s)'/>"
        body += (
            f"<g opacity='0.44'>{art}</g>"
            f"<g class='sb' style='animation-delay:{delay:.1f}s'>{bloom}{art}{ring_hi}</g>"
        )

    css = (
        ".sb{opacity:0;animation:sb 9s ease-in-out infinite}"
        "@keyframes sb{0%,100%{opacity:0}4%{opacity:1}12%{opacity:1}20%{opacity:0}}"
    )
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='{w}' height='{h}' role='img' "
        f"aria-label='Solar system divider: Mercury, Venus, Earth, Mars, Sun, Jupiter, Saturn, Uranus, and Neptune lighting up sequentially'>"
        f"<defs>{''.join(defs)}</defs>"
        f"<style>{css}@media(prefers-reduced-motion:reduce){{.sb{{animation:none!important;opacity:.92}}}}</style>{body}</svg>"
    )


# ---------------------------------------------------------------- Projects & Auto-Synced README
DEFAULT_VAULT = ["DSA-GPT", "OceanWatch", "wallet-risk-scorer", "cloud-incident-tracker", "ComplianceAudito"]
NOISE_REPOS = {"WorkingProj", "lab_ai_practical", "pythonproject", "web_devp"}
AI_KEYWORDS = re.compile(r"(?i:\b(?:ai|ml|gpt|llm|vision|ocr|neural|torch|transformer|rag|agent|model|classifier|recommender|deep[- ]?learning|nlp)\b)|[a-z](?:AI|ML)\b")

CURATED_META = {
    "DSA-GPT": {
        "slug": "dsa-gpt", "title": "DSA-GPT", "tag": "TRANSFORMER · QLORA", "subtitle": "C++17 Verified AI",
        "challenge": "Compiler-verified DSA reasoning", "stack": "Python, PyTorch, QLoRA, C++17",
        "fallback_lang": "Python", "art": "dsa-gpt", "colors": (VIOLET, CYAN), "ai": True,
        "ai_what": "Generates algorithmic intuition, complexity analysis, and locally <code>g++</code>-verified C++17 code with hybrid compile-repair",
        "ai_models": "5.80M custom Transformer + Qwen2.5-Coder-1.5B QLoRA",
    },
    "OceanWatch": {
        "slug": "oceanwatch", "title": "OceanWatch", "tag": "SAR VISION · DRIFT", "subtitle": "Oil-Spill Attribution",
        "challenge": "Oil spills &amp; dark vessels at sea", "stack": "TypeScript, Python, PyTorch",
        "fallback_lang": "TypeScript", "art": "oceanwatch", "colors": (CYAN, PURPLE), "ai": True,
        "ai_what": "Detects oil slicks in Sentinel-1 SAR radar imagery, models backward/forward drift, and ranks candidate vessels",
        "ai_models": "U-Net + SAR vessel detector", "homepage": "https://ocean-spill.vercel.app",
    },
    "wallet-risk-scorer": {
        "slug": "wallet-risk", "title": "Wallet Risk", "tag": "GNN · XGBOOST · SHAP", "subtitle": "Crypto Fraud Scoring",
        "challenge": "Crypto cyber-fraud wallet triage", "stack": "XGBoost, LightGBM, PyTorch GCN, FastAPI",
        "fallback_lang": "Python", "art": "wallet-risk", "colors": (VIOLET, "#818cf8"), "ai": True,
        "ai_what": "Benchmarks graph-topology features on Elliptic++ transactions, calibrates scores, and surfaces TreeSHAP risk drivers",
        "ai_models": "XGBoost, LightGBM, 2-layer GCN, TreeSHAP",
    },
    "cloud-incident-tracker": {
        "slug": "incident", "title": "Incident Hub", "tag": "MERN · TELEMETRY", "subtitle": "Cloud Outage Ops",
        "challenge": "Cloud outage lifecycle &amp; telemetry", "stack": "MongoDB, Express, React, Node.js",
        "fallback_lang": "JavaScript", "art": "incident", "colors": ("#38bdf8", VIOLET), "ai": False,
    },
    "ComplianceAudito": {
        "slug": "compliance", "title": "Compliance", "tag": "OPENENV · GDPR/CCPA", "subtitle": "Policy Audit Agent",
        "challenge": "GDPR / CCPA document auditing", "stack": "OpenEnv, Python, Docker",
        "fallback_lang": "Python", "art": "compliance", "colors": (PURPLE, CYAN), "ai": True,
        "ai_what": "Evaluates policy clauses in an OpenEnv auditing loop with binary and weighted F1 compliance graders",
        "ai_models": "OpenEnv RL / LLM auditing environment",
    },
    "quick-comment-analyzer-chromeextension": {
        "slug": "quick-comment-analyzer-chromeextension", "title": "Comment AI",
        "tag": "CHROME · NLP", "subtitle": "Webpage Sentiment",
        "challenge": "Real-time webpage comment sentiment", "stack": "Python, scikit-learn, Flask, JS",
        "fallback_lang": "Python", "art": "dsa-gpt", "colors": (CYAN, VIOLET), "ai": True,
        "ai_what": "Scores selected webpage text from a Chrome context menu with sentiment labels and probability confidence",
        "ai_models": "TF-IDF + Logistic Regression (scikit-learn)",
        "homepage": "https://quick-comment-analyzer-chromeextension.onrender.com/",
    },
    "Cinematch-movie_recommender": {
        "slug": "cinematch-movie-recommender", "title": "CineMatch",
        "tag": "NLP · COSINE SIM", "subtitle": "Movie Recommender",
        "challenge": "Content-based film matching", "stack": "Python, NLP, Streamlit",
        "fallback_lang": "Python", "art": "wallet-risk", "colors": (VIOLET, CYAN), "ai": True,
        "ai_what": "Matches similar films from plot, genre, keyword, cast, and director vectors",
        "ai_models": "Porter Stemmer + Cosine Similarity",
        "homepage": "https://cinematch-jeet.streamlit.app/",
    },
    "Farmmate": {
        "slug": "farmmate", "title": "Farmmate",
        "tag": "AGRI AI · FULL-STACK", "subtitle": "Crop & Disease Ops",
        "challenge": "Smart &amp; climate-resilient farming", "stack": "React, Python, Crop ML, Voice",
        "fallback_lang": "JavaScript", "art": "incident", "colors": ("#38bdf8", PURPLE), "ai": False,
        "homepage": "https://farmmate.hariomphulre.tech",
    },
    "Movie_Review_Receiver_and_Rater-ML-": {
        "slug": "movie-review-receiver-and-rater-ml", "title": "Movie Rater ML",
        "tag": "ML · SENTIMENT", "subtitle": "Review Score Engine",
        "challenge": "ML-driven movie review rating", "stack": "Python, Jupyter, NLP",
        "fallback_lang": "Python", "art": "compliance", "colors": (PURPLE, CYAN), "ai": True,
        "ai_what": "Scores and classifies movie reviews using feature extraction and ML regression/classification pipelines",
        "ai_models": "NLP text vectorization + scikit-learn",
    },
    "doc-extracter": {
        "title": "Document Extractor", "fallback_lang": "Python", "ai": True,
        "ai_what": "Extracts reading-order lines and structured tables from PDFs, DOCX files, and scanned images locally",
        "ai_models": "Tesseract OCR + layout geometry pipeline",
    },
}


def _slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "repo"


def _infer_art_theme(name, info):
    blob = f"{name} {info.get('desc', '')} {' '.join(info.get('topics', []))}".lower()
    if any(k in blob for k in ("ocean", "sar", "vision", "image", "cv", "mnist")):
        return "oceanwatch", (CYAN, PURPLE)
    if any(k in blob for k in ("risk", "fraud", "wallet", "sec", "graph")):
        return "wallet-risk", (VIOLET, "#818cf8")
    if any(k in blob for k in ("cloud", "incident", "ops", "tracker", "server", "api")):
        return "incident", ("#38bdf8", VIOLET)
    if any(k in blob for k in ("audit", "compliance", "doc", "policy")):
        return "compliance", (PURPLE, CYAN)
    return "dsa-gpt", (VIOLET, CYAN)


def _vault_entries(data):
    """Build 5 Build Vault items: honors GitHub pinned repos first, filling from defaults."""
    meta = data.get("repo_meta", {})
    names = []
    for n in list(data.get("pinned", [])) + DEFAULT_VAULT:
        if n not in names and (n in CURATED_META or n in meta):
            names.append(n)
        if len(names) == 5:
            break
    entries = []
    for name in names:
        cur = CURATED_META.get(name, {})
        info = meta.get(name, {})
        art, colors = (cur["art"], cur["colors"]) if "art" in cur else _infer_art_theme(name, info)
        lang = info.get("lang")
        if not lang or lang == "Code":
            lang = cur.get("fallback_lang", "Code")
        desc = cur.get("challenge") or info.get("desc") or f"{name} software build"
        homepage = info.get("homepage") or cur.get("homepage") or ""
        entries.append({
            "repo": name,
            "slug": cur.get("slug") or _slugify(name),
            "title": cur.get("title") or name,
            "tag": cur.get("tag") or f"{lang.upper()} · GITHUB",
            "subtitle": cur.get("subtitle") or clip(desc, 15.5, 220),
            "challenge": cur.get("challenge") or esc(desc),
            "stack": cur.get("stack") or ", ".join(([lang] if lang != "Code" else []) + [t.upper() for t in info.get("topics", [])[:3]]) or lang,
            "lang": lang,
            "stars": info.get("stars", 0),
            "url": info.get("url") or f"https://github.com/{USER}/{name}",
            "homepage": homepage,
            "art": art,
            "colors": colors,
        })
    return entries


def _project_art(slug, a, b):
    """Distinct animated cyber vector centerpiece inside a 320x320 card."""
    if slug == "dsa-gpt":
        # Neural transformer nodes + glowing </> core
        lines = (
            f"<path d='M70 110L160 88L250 110M70 165L160 88M250 165L160 88M70 110L160 198L250 110M70 165L160 198L250 165' "
            f"stroke='{a}' stroke-opacity='.35' stroke-width='1.5' fill='none'/>"
        )
        nodes = "".join(
            f"<circle class='p' style='animation-delay:{i * 0.4:.1f}s' cx='{x}' cy='{y}' r='5' fill='{b if i % 2 else a}'/>"
            for i, (x, y) in enumerate([(70, 110), (250, 110), (70, 165), (250, 165), (160, 88), (160, 198)])
        )
        core = (
            f"<rect x='118' y='118' width='84' height='54' rx='12' fill='{SURFACE}' stroke='url(#neon)' stroke-width='2'/>"
            f"<path d='M144 137l-9 8 9 8M176 137l9 8-9 8M164 133l-8 24' fill='none' stroke='{CYAN}' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>"
        )
        return lines + nodes + core
    if slug == "oceanwatch":
        # SAR radar concentric rings + animated sweep wedge + ocean slick wave
        rings = "".join(f"<circle cx='160' cy='140' r='{r}' fill='none' stroke='{a}' stroke-opacity='.25' stroke-width='1.4'/>" for r in (26, 48, 70))
        cross = f"<path d='M84 140h152M160 64v152' stroke='{a}' stroke-opacity='.22' stroke-width='1.2'/>"
        sweep = f"<g class='rot'><path d='M160 140L160 70A70 70 0 0 1 220 105z' fill='{a}' fill-opacity='.26'/></g>"
        waves = f"<path d='M88 186c18-10 34 10 52 0s34 10 52 0 32 10 46 0' fill='none' stroke='{b}' stroke-width='2.6' stroke-linecap='round'/>"
        blip = f"<circle class='p' cx='192' cy='116' r='5' fill='{VIOLET}'/><circle cx='192' cy='116' r='11' fill='none' stroke='{VIOLET}' stroke-opacity='.55'/>"
        return rings + cross + sweep + waves + blip
    if slug == "wallet-risk":
        # Forensic transaction graph + risk shield
        edges = f"<path d='M76 105L160 140L244 100M82 178L160 140L236 182M160 74V140' stroke='{b}' stroke-opacity='.4' stroke-width='1.8' fill='none'/>"
        nodes = "".join(
            f"<circle class='p' style='animation-delay:{i * 0.35:.2f}s' cx='{x}' cy='{y}' r='7' fill='{SURFACE}' stroke='{a if i % 2 else b}' stroke-width='2.5'/>"
            for i, (x, y) in enumerate([(76, 105), (244, 100), (82, 178), (236, 182), (160, 74)])
        )
        shield = (
            f"<path d='M160 106l34 14v24c0 22-14 38-34 45-20-7-34-23-34-45v-24z' fill='{SURFACE}' stroke='url(#neon)' stroke-width='2.2'/>"
            f"<path d='M160 128v22M160 160h.01' stroke='{VIOLET}' stroke-width='3.2' stroke-linecap='round'/>"
        )
        return edges + nodes + shield
    if slug == "incident":
        # Cloud telemetry pulse + service status bars
        grid = "".join(f"<path d='M62 {y}H258' stroke='{LINE}' stroke-width='1'/>" for y in (92, 120, 148, 176))
        pulse = (
            f"<path class='p' d='M62 148h40l14-40 18 68 18-52 14 24h26l12-26 12 26h42' "
            f"fill='none' stroke='url(#neon)' stroke-width='3.2' stroke-linecap='round' stroke-linejoin='round'/>"
        )
        pills = (
            f"<rect x='66' y='74' width='52' height='16' rx='8' fill='{SURFACE}' stroke='{CYAN}' stroke-width='1.3'/>"
            f"<circle cx='77' cy='82' r='3' fill='{CYAN}'/>"
            f"<rect x='202' y='74' width='52' height='16' rx='8' fill='{SURFACE}' stroke='{VIOLET}' stroke-width='1.3'/>"
            f"<circle cx='213' cy='82' r='3' fill='{VIOLET}'/>"
        )
        return grid + pills + pulse
    # compliance: Document clause scanner + checkmark badge
    doc = (
        f"<rect x='98' y='76' width='124' height='132' rx='10' fill='{SURFACE}' stroke='{b}' stroke-width='1.8'/>"
        f"<path d='M116 102h56M116 122h88M116 142h88M116 162h62M116 182h48' stroke='{MUTED}' stroke-opacity='.55' stroke-width='3' stroke-linecap='round'/>"
    )
    beam = f"<rect class='scan' x='92' y='96' width='136' height='4' rx='2' fill='url(#neon)'/>"
    badge = (
        f"<circle cx='210' cy='176' r='22' fill='{PANEL}' stroke='url(#neon)' stroke-width='2.2'/>"
        f"<path d='M201 176l6 6 13-13' fill='none' stroke='{CYAN}' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>"
    )
    return doc + beam + badge


def project_card(entry):
    w, h = 320, 320
    a, b = entry["colors"]
    css = (
        ".p{animation:p 3.2s ease-in-out infinite}@keyframes p{0%,100%{opacity:.65}50%{opacity:1}}"
        ".rot{transform-origin:160px 134px;animation:rot 8s linear infinite}@keyframes rot{to{transform:rotate(360deg)}}"
        ".scan{animation:scan 3.6s ease-in-out infinite}@keyframes scan{0%,100%{transform:translateY(0)}50%{transform:translateY(82px)}}"
    )
    body = panel(w, h, entry["slug"], rx=16)
    body += (
        f"<path d='M16 32V16h16M304 32V16h-16M16 288v16h16M304 288v16h-16' "
        f"fill='none' stroke='{CYAN}' stroke-opacity='.45' stroke-width='1.8' stroke-linecap='round'/>"
    )
    pill_w = width(entry["tag"], 12, 700) + 24
    body += f"<rect x='{160 - pill_w / 2:.1f}' y='20' width='{pill_w:.1f}' height='24' rx='12' fill='{SURFACE}' stroke='{a}' stroke-opacity='.75'/>"
    body += text(160, 36.5, entry["tag"], 12, 700, CREAM, "middle")
    body += f"<g transform='translate(0 -6)'>{_project_art(entry['art'], a, b)}</g>"
    body += f"<rect x='14' y='214' width='292' height='92' rx='11' fill='{SURFACE}' fill-opacity='.94' stroke='{LINE}'/>"
    body += text(160, 245, clip(entry["title"], 24, 268), 24, 700, CREAM, "middle")
    body += text(160, 271, clip(entry["subtitle"], 15.5, 268), 15.5, 500, MUTED, "middle")
    footer_s = f"{entry['lang']}  ·  {entry['stars']} star{'' if entry['stars'] == 1 else 's'}"
    body += text(160, 295, footer_s, 14, 700, b, "middle")
    return svg(w, h, f"{entry['title']}: {entry['subtitle']} ({entry['tag']})", body, css)


# ---------------------------------------------------------------- Tech Stack
TECH = [
    ("Intelligence", "AI, ML and LLMs", ["PyTorch", "scikit-learn", "LightGBM", "Transformers", "OpenCV", "pandas", "NumPy"]),
    ("Interface", "Frontend and UI", ["React", "TypeScript", "JavaScript", "Tailwind", "Vite", "HTML", "CSS"]),
    ("Backend", "APIs and systems", ["Python", "FastAPI", "Flask", "Node.js", "Express", "C++"]),
    ("Data and Ops", "Storage and tools", ["MongoDB", "PostgreSQL", "Redis", "Docker", "Streamlit", "Git", "GitHub Actions"]),
]


def tech_card(small=False):
    w, pad, y, body = 440 if small else 846, 20 if small else 28, 24, ""
    left, tile, tall = (pad, 74, 72) if small else (230, 78, 74)
    gap = 7.5 if small else 7
    fit, k = int((w - pad - left + gap + 0.01) // (tile + gap)), 0
    for i, (name, about, tools) in enumerate(TECH):
        if i:
            body += f"<path d='M{pad} {y - 16:g}H{w - pad}' stroke='{LINE}'/>"
        if small:
            body += text(pad, y + 16, name, 19, 700, VIOLET) + text(pad + width(name, 19, 700) + 10, y + 16, about, 13.5, 500, MUTED)
            y += 30
        else:
            body += text(pad, y + 34, name, 21, 700, VIOLET if i % 2 == 0 else CYAN) + text(pad, y + 55, about, 14, 500, MUTED)
        for j, tool in enumerate(tools):
            x, line = left + (tile + gap) * (j % fit), y + (tall + gap) * (j // fit)
            logo = ICONS["logos"][tool]
            size = min(12.5, 12.5 * (tile - 8) / width(tool, 12.5))
            body += (
                f"<rect x='{x + 0.5:g}' y='{line + 0.5:g}' width='{tile - 1}' height='{tall - 1}' rx='9' fill='{SURFACE}' stroke='{LINE}'/>"
                f"<g class='l' style='animation-delay:{k * 0.16:.2f}s'><svg x='{x + tile / 2 - 14:g}' y='{line + 13:g}' width='28' height='28' viewBox='{logo['box']}'>{logo['art']}</svg></g>"
                + text(x + tile / 2, line + 60, tool, round(size, 1), 500, CREAM, "middle")
            )
            k += 1
        y += (tall + gap) * ((len(tools) - 1) // fit + 1) - gap + 32
    h = y - 8
    return svg(
        w, h,
        "Tech stack. " + " ".join(f"{n}, {a}: {', '.join(t)}." for n, a, t in TECH),
        panel(w, h, "tech" + ("-small" if small else "")) + body,
        ".l{animation:l 8s ease-in-out infinite}@keyframes l{0%,16%,100%{transform:translateY(0)}8%{transform:translateY(-3px)}}",
    )


# ---------------------------------------------------------------- Signature Tag
def tag_card():
    w, h = 340, 56
    css = ".cur{animation:cur 1.4s steps(1) infinite}@keyframes cur{0%,49%{opacity:1}50%,100%{opacity:0}}"
    body = (
        f"<rect x='1' y='1' width='{w - 2}' height='{h - 2}' rx='27' fill='{PANEL}' stroke='url(#neon)' stroke-width='2'/>"
        f"<rect x='8' y='8' width='56' height='40' rx='20' fill='url(#neon)'/>"
        f"<path d='M29 21l-7 7 7 7M43 21l7 7-7 7M38 19l-4 18' fill='none' stroke='{PANEL}' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'/>"
        + text(78, 35, "jeetchoudharidev", 20, 700, CREAM)
        + f"<rect class='cur' x='{78 + width('jeetchoudharidev', 20, 700) + 6:.1f}' y='18' width='9' height='21' rx='2' fill='{CYAN}'/>"
    )
    return svg(w, h, "jeetchoudharidev", body, css)


def _hesc(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _set_block(doc, tag, body):
    pat = re.compile(rf"(<!-- AUTO:{tag}:START -->\r?\n).*?(\r?\n<!-- AUTO:{tag}:END -->)", re.S)
    if not pat.search(doc):
        return doc
    return pat.sub(lambda m: f"{m.group(1)}{body}{m.group(2)}", doc, count=1)


def _render_vault(vault):
    cards = "\n".join(
        f"  <a href=\"{e['url']}\"><img src=\"assets/card-{e['slug']}.svg\" width=\"19%\" alt=\"{_hesc(e['title'])}\"></a>"
        for e in vault
    )
    rows = []
    for e in vault:
        live = f" (<a href=\"{e['homepage']}\">live</a>)" if e["homepage"] else ""
        stars = f" · ★ {e['stars']}" if e["stars"] else ""
        rows.append(
            f"  <tr><td>{e['challenge']}</td><td><a href=\"{e['url']}\">{_hesc(e['title'])}</a>{live}</td>"
            f"<td>{_hesc(e['stack'])}{stars}</td></tr>"
        )
    return (
        f"<p align=\"center\">\n{cards}\n</p>\n\n"
        f"<table align=\"center\">\n  <tr><th>Challenge</th><th>Build</th><th>Stack</th></tr>\n"
        + "\n".join(rows)
        + "\n</table>"
    )


def _render_latest_code(data):
    meta = data.get("repo_meta", {})
    candidates = [
        (name, info) for name, info in meta.items()
        if not info.get("fork") and name != USER and (name not in NOISE_REPOS or info.get("stars", 0) > 0)
    ]
    candidates.sort(key=lambda kv: kv[1].get("pushed", ""), reverse=True)
    rows = []
    for name, info in candidates[:5]:
        cur = CURATED_META.get(name, {})
        lang_raw = info.get("lang") or cur.get("fallback_lang") or "Code"
        lang = lang_raw if lang_raw != "Code" else "Multi"
        summary = _hesc(info.get("desc")) if info.get("desc") else (cur.get("challenge") or ("Active software build" if lang == "Multi" else f"Active {_hesc(lang)} build"))
        live = f" (<a href=\"{info['homepage']}\">live</a>)" if info.get("homepage") else ""
        stars = f" · ★ {info['stars']}" if info.get("stars") else ""
        rows.append(
            f"  <tr><td><a href=\"{info['url']}\">{_hesc(name)}</a>{live}</td>"
            f"<td>{summary}</td><td>{_hesc(lang)}{stars}</td><td><code>{info.get('pushed', '')}</code></td></tr>"
        )
    if not rows:
        return None
    return (
        "<table align=\"center\">\n"
        "  <tr><th>Repository</th><th>Focus</th><th>Lang</th><th>Updated</th></tr>\n"
        + "\n".join(rows)
        + "\n</table>"
    )


def _render_ai_projects(data):
    meta = data.get("repo_meta", {})
    curated_ai = [
        "DSA-GPT", "OceanWatch", "wallet-risk-scorer", "ComplianceAudito",
        "quick-comment-analyzer-chromeextension", "Cinematch-movie_recommender", "doc-extracter",
    ]
    rows, seen = [], set()
    extras = [
        name for name, info in sorted(meta.items(), key=lambda kv: kv[1].get("pushed", ""), reverse=True)
        if name not in curated_ai and not info.get("fork") and name != USER and name not in NOISE_REPOS
        and AI_KEYWORDS.search(f"{name} {info.get('desc', '')} {' '.join(info.get('topics', []))}")
    ][:4]
    for name in curated_ai + extras:
        if name in seen:
            continue
        seen.add(name)
        cur, info = CURATED_META.get(name, {}), meta.get(name, {})
        url = info.get("url") or f"https://github.com/{USER}/{name}"
        home = info.get("homepage") or cur.get("homepage") or ""
        live = f" (<a href=\"{home}\">live</a>)" if home else ""
        if "ai_what" in cur:
            rows.append(f"  <tr><td><a href=\"{url}\">{_hesc(cur['title'])}</a></td><td>{cur['ai_what']}{live}</td><td>{cur['ai_models']}</td></tr>")
        else:
            desc = _hesc(info.get("desc")) or "AI / Machine Learning repository synced automatically from GitHub"
            stack = ", ".join(info.get("topics", [])[:3]) or (info.get("lang") if info.get("lang") not in (None, "", "Code") else "AI / ML")
            rows.append(f"  <tr><td><a href=\"{url}\">{_hesc(cur.get('title') or name)}</a></td><td>{desc}{live}</td><td>{_hesc(stack)}</td></tr>")
    return (
        "<table align=\"center\">\n"
        "  <tr><th>Project</th><th>What the AI does</th><th>Models &amp; Architecture</th></tr>\n"
        + "\n".join(rows)
        + "\n</table>"
    )


def _render_prs(data):
    prs = data.get("external_prs")
    if not prs:
        return None
    rows = []
    for pr in prs[:10]:
        repo, num = pr["repo"], pr["number"]
        rows.append(
            f"  <tr><td><a href=\"https://github.com/{repo}\">{_hesc(repo)}</a></td>"
            f"<td><a href=\"{pr['url']}\">{_hesc(pr['title'])}</a></td>"
            f"<td><img src=\"https://img.shields.io/github/pulls/detail/state/{repo}/{num}?style=flat-square&label=\" alt=\"{pr['state']}\"></td></tr>"
        )
    return (
        "<table align=\"center\">\n"
        "  <tr><th>Project</th><th>Contribution</th><th>Status</th></tr>\n"
        + "\n".join(rows)
        + "\n</table>"
    )


def _render_leetcode(lc_data):
    hero = f"<p align=\"center\">\n  <a href=\"https://leetcode.com/u/{LEETCODE}/\"><img src=\"assets/leetcode.svg\" width=\"500\" alt=\"LeetCode: {LEETCODE}\"></a>\n</p>"
    recent = (lc_data or {}).get("recent") or []
    if not recent:
        return hero
    rows = "\n".join(
        f"  <tr><td><a href=\"https://leetcode.com/problems/{q['slug']}/\">{_hesc(q['title'])}</a></td>"
        f"<td><code>{_hesc(q.get('lang') or 'Code')}</code></td><td><code>{q.get('date', '')}</code></td></tr>"
        for q in recent[:5]
    )
    return (
        f"{hero}\n\n"
        "<table align=\"center\">\n"
        "  <tr><th>Recent Accepted Question</th><th>Lang</th><th>Solved</th></tr>\n"
        f"{rows}\n"
        "</table>"
    )


def update_readme(data, vault, lc_data):
    readme_path = ROOT / "README.md"
    if not readme_path.exists():
        return
    doc = readme_path.read_text(encoding="utf-8")
    doc = _set_block(doc, "BUILD_VAULT", _render_vault(vault))
    latest_block = _render_latest_code(data)
    if latest_block:
        doc = _set_block(doc, "LATEST_CODE", latest_block)
    doc = _set_block(doc, "AI_PROJECTS", _render_ai_projects(data))
    prs_block = _render_prs(data)
    if prs_block:
        doc = _set_block(doc, "PRS", prs_block)
    if lc_data:
        doc = _set_block(doc, "LEETCODE", _render_leetcode(lc_data))
    readme_path.write_text(doc, encoding="utf-8")


def main():
    data = fetch()
    OUT.mkdir(exist_ok=True)
    vault = _vault_entries(data)
    pictures = {
        "avatar": avatar(),
        "stickers": stickers(),
        "stats": stats_card(data),
        "info": info_card(data),
        "info-small": info_card(data, True),
        "year": year_card(data),
        "divider": divider(),
        "tech": tech_card(),
        "tech-small": tech_card(True),
        "tag": tag_card(),
    }
    pictures.update({
        f"link-{name.lower()}": link_tile(name, kind, icon_key, i)
        for i, (name, kind, icon_key) in enumerate(LINKS)
    })
    active_cards = {f"card-{e['slug']}" for e in vault}
    for old_card in OUT.glob("card-*.svg"):
        if old_card.stem not in active_cards:
            old_card.unlink()
    pictures.update({f"card-{e['slug']}": project_card(e) for e in vault})
    lc_data = None
    try:
        lc_data = leetcode()
        pictures["leetcode"] = leetcode_card(lc_data)
    except Exception as problem:
        print(f"LeetCode skipped: {type(problem).__name__}")
    for name, picture in pictures.items():
        if picture:
            (OUT / f"{name}.svg").write_text(picture, encoding="utf-8")
    update_readme(data, vault, lc_data)
    summary = {k: v for k, v in data.items() if k not in ("days", "languages", "repo_meta", "external_prs")}
    print("Generated", len(pictures), "SVGs:", summary)


if __name__ == "__main__":
    main()

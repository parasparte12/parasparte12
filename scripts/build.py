"""Draws the profile cards in dist/ from live GitHub data. Runs daily in GitHub Actions."""
import datetime as dt, io, json, math, os, sys, urllib.request
from html import escape

USER, NAME, LEETCODE = "parasparte12", "PARAS PARTE", "ShadowMonarch_12"
TAGLINES = ["Backend Developer · Java & Spring Boot", "Learning DevOps, one container at a time", "Contributing to Apache Fineract"]
PROJECTS = [
    ("repo-lens", "Chat with any GitHub repo, with file citations", "Spring AI · React · pgvector · Ollama", "#3fb950"),
    ("dynamic-pricing-genai", "Dynamic pricing engine with explanations", "Python · Streamlit · Ollama", "#d2a8ff"),
    ("java-posix-shell", "A POSIX-style shell built from scratch", "Core Java · Maven · CodeCrafters", "#ffa657"),
]
STACK = [("Java", 0), ("Spring Boot", 1), ("Docker", 2), ("Spring AI", 1), ("PostgreSQL", 1), ("React", 0), ("JavaScript", 0),
         ("Git", 2), ("GitHub Actions", 2), ("Maven", 2), ("Python", 0), ("Ollama", 3), ("pgvector", 3), ("SQL", 0)]
GROUPS = [("languages", "#56d4dd"), ("backend", "#3fb950"), ("devops", "#ffa657"), ("ai", "#d2a8ff")]
COLORS = {"Java": "#b07219", "JavaScript": "#f1e05a", "Python": "#3572A5", "HTML": "#e34c26", "CSS": "#663399", "TypeScript": "#3178c6", "Shell": "#89e051"}
G, C, P, O, R, T, M = "#3fb950", "#56d4dd", "#d2a8ff", "#ffa657", "#ff7b72", "#e6edf3", "#8b949e"

def gql(query):
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": query}).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    out = json.load(urllib.request.urlopen(req, timeout=60))
    if out.get("errors"):
        sys.exit(json.dumps(out["errors"]))
    return out["data"]

def leetcode():
    """Live LeetCode stats. If LeetCode refuses the request, the last saved numbers are kept."""
    path = "data/leetcode.json"
    old = json.load(open(path)) if os.path.exists(path) else {}
    q = ("query($u:String!){matchedUser(username:$u){submitStatsGlobal{acSubmissionNum{difficulty count}} userCalendar{streak totalActiveDays}}"
         " userContestRanking(username:$u){rating attendedContestsCount topPercentage}}")
    try:
        req = urllib.request.Request("https://leetcode.com/graphql", json.dumps({"query": q, "variables": {"u": LEETCODE}}).encode(),
                                     {"Content-Type": "application/json", "Referer": f"https://leetcode.com/u/{LEETCODE}/", "User-Agent": "Mozilla/5.0"})
        d = json.load(urllib.request.urlopen(req, timeout=30))["data"]
        u, c = d["matchedUser"], d["userContestRanking"] or {}
        n = {x["difficulty"]: x["count"] for x in u["submitStatsGlobal"]["acSubmissionNum"]}
        new = dict(Easy=n["Easy"], Medium=n["Medium"], Hard=n["Hard"], rating=round(c.get("rating") or 0), contests=c.get("attendedContestsCount") or 0,
                   top=c.get("topPercentage") or 0, best=max(u["userCalendar"]["streak"], old.get("best", 0)),
                   active=u["userCalendar"]["totalActiveDays"], updated=dt.date.today().isoformat())
    except Exception as e:
        print("::warning::LeetCode not reachable, keeping saved numbers:", repr(e))
        return old
    os.makedirs("data", exist_ok=True)
    json.dump(new, open(path, "w"), indent=1)
    return new

def fetch():
    q = 'search(query:"author:%s type:pr %s",type:ISSUE,first:%d){issueCount nodes{... on PullRequest{title number createdAt repository{name}}}}'
    outside = "-user:" + USER
    d = gql('{user(login:"%s"){createdAt avatarUrl(size:400) contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}'
            'repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC){totalCount nodes{isFork stargazerCount languages(first:10){edges{size node{name}}}}}}'
            'open:%s merged:%s all:%s}' % (USER, q % (USER, "is:open " + outside, 5), q % (USER, "is:merged " + outside, 5), q % (USER, "is:merged", 1)))
    u, langs = d["user"], {}
    for r in u["repositories"]["nodes"]:
        for e in [] if r["isFork"] else r["languages"]["edges"]:
            if e["node"]["name"] != "Jupyter Notebook":  # notebook output would drown out real code
                langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    prs = lambda k: [(p["repository"]["name"], p["number"], p["title"], p["createdAt"][:10]) for p in d[k]["nodes"]]
    return dict(created=u["createdAt"][:10], repos=u["repositories"]["totalCount"], stars=sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
                langs=langs, total=cal["totalContributions"], weeks=[[(x["date"], x["contributionCount"]) for x in w["contributionDays"]] for w in cal["weeks"]],
                open=prs("open"), merged=prs("merged"), n_open=d["open"]["issueCount"], n_merged=d["merged"]["issueCount"], all_merged=d["all"]["issueCount"],
                lc=leetcode(), avatar=urllib.request.urlopen(u["avatarUrl"], timeout=60).read())

def text(x, y, s, fill=T, size=14, extra=""):
    return f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" {extra}>{escape(str(s))}</text>'

def card(name, w, h, title, body, defs=""):
    dots = "".join(f'<circle cx="{22+i*20}" cy="19" r="6" fill="{c}"/>' for i, c in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")))
    os.makedirs("dist", exist_ok=True)
    with open(f"dist/{name}.svg", "w", encoding="utf-8") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" xml:space="preserve" '
                f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,\'DejaVu Sans Mono\',monospace"><defs>{defs}</defs>'
                f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="12" fill="#0d1117" stroke="#30363d"/>'
                f'<path d="M.5 38V12.5a12 12 0 0 1 12-12H{w-12.5}a12 12 0 0 1 12 12V38z" fill="#161b22" stroke="#30363d"/>{dots}'
                + text(w / 2, 24, title, M, 13, 'text-anchor="middle"') + body + "</svg>")

def header():
    n, dur = len(TAGLINES), 4 * len(TAGLINES)
    body = text(40, 72, f"paras@github:~$", G, 16) + text(192, 72, "./hello.sh", T, 16)
    body += text(38, 134, NAME, "url(#g)", 58, 'font-weight="700" letter-spacing="3" filter="url(#b)" opacity=".55"') + text(38, 134, NAME, "url(#g)", 58, 'font-weight="700" letter-spacing="3"')
    for i, t in enumerate(TAGLINES):
        a, z = i / n, (i + 1) / n
        times = f"0;{a:.4f};{a+.02:.4f};{z-.02:.4f};{z:.4f};1" if i else f"0;.0001;.02;{z-.02:.4f};{z:.4f};1"
        body += (f'<g opacity="{0 if i else 1}"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="{times}" dur="{dur}s" repeatCount="indefinite"/>'
                 + text(40, 182, "> " + t, T, 19) + "</g>")
    body += text(40, 218, "India · 3rd-year IT student · Backend, DevOps and DSA in Java", M, 14)
    card("header", 1000, 246, "~/paras — zsh", body,
         f'<linearGradient id="g"><stop stop-color="{G}"/><stop offset=".5" stop-color="{C}"/><stop offset="1" stop-color="{P}"/></linearGradient><filter id="b"><feGaussianBlur stdDeviation="8"/></filter>')

def portrait(raw):
    from PIL import Image, ImageOps
    cols, rows, ramp = 84, 47, " .:-=+*csS#%@"
    im = ImageOps.autocontrast(ImageOps.fit(Image.open(io.BytesIO(raw)).convert("L"), (cols, rows)), cutoff=2).point(lambda v: int(255 * (v / 255) ** 1.7))
    px, lines = im.load(), ""
    for y in range(rows):
        row = "".join(ramp[px[x, y] * (len(ramp) - 1) // 255] if math.hypot((x - cols / 2 + .5) / (cols / 2), (y - rows / 2 + .5) / (rows / 2)) <= 1 else " " for x in range(cols))
        lead = len(row) - len(row.lstrip())
        row = row.strip()
        if row:
            lines += f'<text x="{26+lead*5.3:.1f}" y="{62+y*8.8:.1f}" textLength="{len(row)*5.3:.1f}" opacity="0"><animate attributeName="opacity" to="1" begin="{y*.04:.2f}s" dur=".3s" fill="freeze"/>{escape(row)}</text>'
    card("portrait", 497, 486, "portrait.txt", f'<g fill="url(#p)" font-size="8.8" font-weight="700">{lines}</g>',
         f'<linearGradient id="p" gradientUnits="userSpaceOnUse" x1="0" y1="50" x2="0" y2="480"><stop stop-color="{G}"/><stop offset="1" stop-color="{C}"/></linearGradient>')

def streaks(d):
    days = [n for w in d["weeks"] for _, n in w]
    best = run = 0
    for n in days:
        run = run + 1 if n else 0
        best = max(best, run)
    if days and not days[-1]:  # today isn't over yet
        days.pop()
    cur = 0
    while cur < len(days) and days[-1 - cur]:
        cur += 1
    return cur, best

def info(d):
    age = (dt.date.today() - dt.date.fromisoformat(d["created"])).days // 30.44
    rows = [("Role", "Backend Developer · Java"), ("Now", "RepoLens · DevOps course · Fineract"), ("Client", "freelance project, cooking in private"), ("OSS", f"Upstream PRs · {d['n_open']} open, {d['n_merged']} merged"),
            ("Uptime", f"{int(age//12)} yr, {int(age%12)} mos on GitHub"), ("Backend", "Java · Spring Boot · PostgreSQL"), ("DevOps", "Docker · GitHub Actions · Git"),
            ("AI", "Spring AI · Ollama · pgvector"), ("DSA", f"{d['lc']['Easy'] + d['lc']['Medium'] + d['lc']['Hard']} solved on LeetCode · Java"), ("Repos", f"{d['repos']} public · {d['stars']} stars"),
            ("Streak", "%dd current · %dd best" % streaks(d)), ("Hobbies", "Travelling")]
    body = text(28, 68, "$", G) + text(44, 68, "neofetch") + text(28, 98, "paras@github", C, 16, 'font-weight="700"') + text(28, 114, "-" * 14, M)
    for i, (k, v) in enumerate(rows):
        body += text(28, 136 + i * 23, k, (G, C, P, O, R)[i % 5], 14, 'font-weight="700"') + text(118, 136 + i * 23, v)
    top, x = sorted(d["langs"].items(), key=lambda a: -a[1])[:5], 28.0
    tot = sum(d["langs"].values()) or 1
    body += '<clipPath id="c"><rect x="28" y="412" width="441" height="9" rx="4.5"/></clipPath><g clip-path="url(#c)"><rect x="28" y="412" width="441" height="9" fill="#30363d"/>'
    leg = ""
    for i, (k, v) in enumerate(top):
        w, col = 441 * v / tot, COLORS.get(k, M)
        body += f'<rect x="{x:.1f}" y="412" width="{w:.1f}" height="9" fill="{col}"/>'
        lx, ly = 28 + i % 3 * 150, 443 + i // 3 * 20
        leg += f'<circle cx="{lx+4}" cy="{ly-4}" r="4" fill="{col}"/>' + text(lx + 14, ly, f"{k} {100*v/tot:.1f}%", M, 12)
        x += w
    card("info", 497, 486, "paras@github: ~", body + "</g>" + leg)

def stack():
    cx, cy, r, n, frames, dur = 248, 236, 145, len(STACK), 24, 24
    body = text(28, 68, "$", G) + text(44, 68, "ls ~/stack --3d")
    for k in (0, .5, .87):
        body += f'<ellipse cx="{cx}" cy="{cy}" rx="{r*(1-k*k)**.5 if k else r:.0f}" ry="{r}" fill="none" stroke="#21262d"/><ellipse cx="{cx}" cy="{cy+k*r*.8:.0f}" rx="{r*(1-k*k)**.5:.0f}" ry="{18*(1-k*k)**.5:.0f}" fill="none" stroke="#21262d"/>'
    for i, (s, g) in enumerate(STACK):
        y = 1 - 2 * (i + .5) / n
        rad, a = (1 - y * y) ** .5, i * 2.39996
        pts = [(cx + r * rad * math.cos(a + 2 * math.pi * f / frames), math.sin(a + 2 * math.pi * f / frames) * rad) for f in range(frames + 1)]
        yy = cy + y * r
        body += (f'<text x="{pts[0][0]:.0f}" y="{yy:.0f}" fill="{GROUPS[g][1]}" font-size="15" font-weight="700" text-anchor="middle" opacity="{.6+.4*pts[0][1]:.2f}">'
                 f'<animate attributeName="x" values="{";".join(f"{p[0]:.0f}" for p in pts)}" dur="{dur}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="{";".join(f"{.58+.42*p[1]:.2f}" for p in pts)}" dur="{dur}s" repeatCount="indefinite"/>{escape(s)}</text>')
    for i, (k, c) in enumerate(GROUPS):
        body += f'<circle cx="{72+i*100}" cy="416" r="4" fill="{c}"/>' + text(82 + i * 100, 420, k, M, 12)
    card("stack", 497, 442, "stack.sh", body)

def projects():
    body = text(28, 68, "$", G) + text(44, 68, "ls ~/projects --featured")
    for i, (n, s, t, c) in enumerate(PROJECTS):
        y = 90 + i * 112
        body += (f'<rect x="24" y="{y}" width="449" height="98" rx="8" fill="#161b22" stroke="#30363d"/><rect x="24" y="{y+14}" width="3" height="70" fill="{c}"/>'
                 + text(44, y + 30, n, c, 16, 'font-weight="700"') + text(44, y + 55, s, T, 13) + text(44, y + 79, t, M, 12))
    card("projects", 497, 442, "projects.sh", body)

def dsa(d):
    n = d["lc"]
    tot, circ, off = n["Easy"] + n["Medium"] + n["Hard"], 2 * math.pi * 72, 0
    body = text(40, 72, "$", O, 16) + text(60, 72, f"leetcode --user {LEETCODE} --stats", T, 16) + text(960, 72, f"leetcode.com/u/{LEETCODE}", M, 13, 'text-anchor="end"')
    for i, (k, c) in enumerate((("Easy", "#00b8a3"), ("Medium", "#ffc01e"), ("Hard", "#ff375f"))):
        seg, y = circ * n[k] / (tot or 1), 132 + i * 48
        body += f'<circle cx="150" cy="178" r="72" fill="none" stroke="{c}" stroke-width="13" stroke-dasharray="{max(seg-3,0):.1f} {circ:.1f}" stroke-dashoffset="{-off:.1f}" transform="rotate(-90 150 178)"/>'
        off += seg
        body += (text(280, y, k, c, 15, 'font-weight="700"') + text(640, y, n[k], T, 16, 'font-weight="700" text-anchor="end"')
                 + f'<rect x="355" y="{y-10}" width="235" height="9" rx="4.5" fill="#21262d"/><rect x="355" y="{y-10}" width="{235*n[k]/(tot or 1):.0f}" height="9" rx="4.5" fill="{c}"/>')
    body += text(150, 184, tot, T, 34, 'font-weight="700" text-anchor="middle"') + text(150, 206, "solved", M, 13, 'text-anchor="middle"')
    body += '<path d="M690 100V256" stroke="#30363d"/>' + text(725, 116, "contest rating", M, 13) + text(725, 158, f"{n['rating']:,}" if n["contests"] else "-", O, 40, 'font-weight="700"')
    body += text(725, 182, f"top {n['top']:.1f}% · {n['contests']} contests", T, 13)
    body += text(725, 222, f"{n['best']}d", O, 20, 'font-weight="700"') + text(775, 222, "best streak", M, 13) + text(725, 248, f"{n['active']} active days", M, 13)
    body += text(280, 262, f"updated {dt.date.fromisoformat(n['updated']):%d %b %Y}", M, 12)
    card("dsa", 1000, 286, "leetcode.sh", body)

def prs(d):
    rows = [(p, G) for p in d["open"]] + [(p, P) for p in d["merged"]]
    rows = rows[:6]
    body = text(40, 72, "$", P, 16) + text(60, 72, "gh pr list --author @me --upstream", T, 16) + text(960, 72, "open source", M, 13, 'text-anchor="end"')
    for i, (k, v, c) in enumerate((("open upstream", d["n_open"], G), ("merged upstream", d["n_merged"], P), ("merged in all repos", d["all_merged"], C))):
        body += text(40 + i * 230, 134, v, c, 42, 'font-weight="700"') + text(40 + i * 230, 158, k, M, 13)
    body += '<path d="M40 180H960" stroke="#30363d"/>'
    for i, ((repo, num, title, date), c) in enumerate(rows):
        y = 210 + i * 30
        title = title if len(title) < 66 else title[:64] + "…"
        body += f'<circle cx="46" cy="{y-5}" r="5" fill="{c}"/>' + text(62, y, repo[:18], T, 14, 'font-weight="700"') + text(224, y, f"#{num}", M) + text(304, y, title) + text(960, y, dt.date.fromisoformat(date).strftime("%d %b"), M, 13, 'text-anchor="end"')
    card("prs", 1000, 210 + 30 * max(len(rows), 1), "open-source.sh", body)

def skyline(d):
    weeks, days = d["weeks"], [x for w in d["weeks"] for x in w]
    peak = max(days, key=lambda x: x[1])
    pal = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
    shade = lambda c, k: "#" + "".join(f"{int(int(c[i:i+2],16)*k):02x}" for i in (1, 3, 5))
    dx, dy, body, month, mark = 13.2, 4.2, "", None, ""
    for wi, w in enumerate(weeks):
        for date, n in w:
            di = (dt.date.fromisoformat(date).weekday() + 1) % 7
            x, y = 170 + wi * dx - di * 12, 190 + wi * dy + di * 6.4
            h = 2 + 78 * (n / (peak[1] or 1)) ** .6 if n else 2
            c = pal[0 if not n else min(4, 1 + int(4 * (n / (peak[1] or 1)) ** .6))]
            a, b, e, f = (x, y - h), (x + dx - 1, y + dy - h), (x + dx - 12, y + dy + 5.8 - h), (x - 11, y + 5.8 - h)
            pt = lambda *q: " ".join(f"{i:.1f},{j:.1f}" for i, j in q)
            dn = lambda q: (q[0], q[1] + h)
            body += f'<polygon points="{pt(a,b,e,f)}" fill="{c}"/>'
            if n:
                body += f'<polygon points="{pt(f,e,dn(e),dn(f))}" fill="{shade(c,.6)}"/><polygon points="{pt(b,e,dn(e),dn(b))}" fill="{shade(c,.78)}"/>'
            if (date, n) == peak and n:
                mark = f'<path d="M{x:.0f} {y-h:.0f}v-26" stroke="{O}"/><circle cx="{x:.0f}" cy="{y-h-30:.0f}" r="5" fill="{O}"/>' + text(f"{x+12:.0f}", f"{y-h-26:.0f}", f"peak {n} · {dt.date.fromisoformat(date):%b %d}", O, 13)
        m = w[0][0][5:7]
        if m != month and month and wi < len(weeks) - 1:
            body += text(f"{170+wi*dx-98:.0f}", f"{190+wi*dy+64:.0f}", dt.date.fromisoformat(w[0][0]).strftime("%b"), M, 11)
        month = m
    cur, best = streaks(d)
    stats = [("current streak", f"{cur} days", C), ("longest streak", f"{best} days", P), ("active days", f"{sum(1 for _, n in days if n)} / {len(days)}", G)]
    body = text(40, 72, "$", G, 16) + text(60, 72, f"./skyline --user {USER} --3d", T, 16) + body + mark
    body += text(960, 106, f"{d['total']:,}", "url(#s)", 46, 'font-weight="700" text-anchor="end"') + text(960, 130, "contributions in the last year", T, 14, 'text-anchor="end"')
    for i, (k, v, c) in enumerate(stats):
        body += text(40, 400 + i * 26, k, M, 14) + text(190, 400 + i * 26, v, c, 14, 'font-weight="700"')
    card("skyline", 1000, 482, "skyline.sh", body, f'<linearGradient id="s"><stop stop-color="{G}"/><stop offset="1" stop-color="{C}"/></linearGradient>')

def build(d):
    header(); portrait(d["avatar"]); info(d); stack(); projects(); dsa(d); prs(d); skyline(d)

if __name__ == "__main__":
    build(fetch())

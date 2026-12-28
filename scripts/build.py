"""Paras Express: draws the profile cards in dist/ from live GitHub data. Runs in GitHub Actions.
Lettering: Barlow Condensed (SIL Open Font License 1.1, github.com/jpt/barlow)."""
import datetime as dt, json, math, os, re, sys, urllib.request
from html import escape

# ---- Edit your details here -------------------------------------------------
USER, NAME = "parasparte12", "PARAS PARTE"
ROLE, ABOUT = "Backend developer · Java & Spring Boot", "3rd-year IT student · India"
CONTAINERS = ["JAVA", "SPRING BOOT", "DOCKER", "POSTGRESQL", "REACT"]
TICKET = [("FROM", "3rd-year IT student"), ("TO", "Backend & DevOps engineer"), ("NOW BUILDING", "RepoLens"),
          ("CLIENT WORK", "Freelance, cooking in a private repo"), ("OFF DUTY", "Travelling")]
# Shown on the board unless you pin other repos on GitHub: (repo, display name, one line about it)
PROJECTS = [("repo-lens", "RepoLens", "Chat with any GitHub repository"), ("dynamic-pricing-genai", "Dynamic Pricing", "Pricing engine that explains itself"),
            ("java-posix-shell", "Java Shell", "POSIX-style shell in core Java")]
# -----------------------------------------------------------------------------
INK, RED, GOLD, AQUA, SAND, DEEP = "#12303a", "#b5452c", "#f2b632", "#7fd1c7", "#f1e3c6", "#0f2730"

def gql(query):
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": query}).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    out = json.load(urllib.request.urlopen(req, timeout=60))
    if out.get("errors"):
        sys.exit(json.dumps(out["errors"]))
    return out["data"]

def pick_projects(pins):
    """Your first 3 pinned repos; the list above fills any gap."""
    known = {p[0]: p for p in PROJECTS}
    out = [known.get(p["name"], (p["name"], p["name"].replace("-", " ").replace("_", " "), p["description"] or "See the repo")) for p in pins if p and p["name"] != USER]
    out += [p for p in PROJECTS if p not in out]
    return [p[1:] for p in out[:3]]

def fetch():
    born = int(gql('{user(login:"%s"){createdAt}}' % USER)["user"]["createdAt"][:4])
    cal = "contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}"
    years = " ".join(f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z"){{{cal}}}' for y in range(born, dt.date.today().year + 1))
    q = 'search(query:"author:%s type:pr -user:%s -repo:firstcontributions/first-contributions %s",type:ISSUE,first:4){issueCount nodes{... on PullRequest{title number repository{name}}}}'
    d = gql('{user(login:"%s"){createdAt repositories(ownerAffiliations:OWNER,privacy:PUBLIC){totalCount} pinnedItems(first:6,types:REPOSITORY){nodes{... on Repository{name description}}} contributionsCollection{%s} %s}'
            ' open:%s merged:%s}' % (USER, cal, years, q % (USER, USER, "is:open"), q % (USER, USER, "is:merged")))
    u, cal = d["user"], d["user"]["contributionsCollection"]["contributionCalendar"]
    last = cal["weeks"][-1]["contributionDays"][-1]["date"]
    days = {x["date"]: x["contributionCount"] for k, v in u.items() if re.fullmatch(r"y\d{4}", k) for w in v["contributionCalendar"]["weeks"] for x in w["contributionDays"]}
    days.update({x["date"]: x["contributionCount"] for w in cal["weeks"] for x in w["contributionDays"]})
    prs = lambda k, s: [(p["repository"]["name"], p["number"], p["title"], s) for p in d[k]["nodes"]]
    return dict(created=u["createdAt"][:10], repos=u["repositories"]["totalCount"], total=cal["totalContributions"], projects=pick_projects(u["pinnedItems"]["nodes"]), every_day=[days[k] for k in sorted(days) if k <= last],
                weeks=[[x["contributionCount"] for x in w["contributionDays"]] for w in cal["weeks"]],
                prs=prs("open", "OPEN") + prs("merged", "MERGED"), n_open=d["open"]["issueCount"], n_merged=d["merged"]["issueCount"])

def streaks(days):
    best = run = cur = 0
    for n in days:
        run = run + 1 if n else 0
        best = max(best, run)
    days = days[:-1] if days and not days[-1] else days  # today isn't over yet
    while cur < len(days) and days[-1 - cur]:
        cur += 1
    return cur, best

def t(x, y, s, size=20, fill=INK, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{escape(str(s))}</text>'

def save(name, w, h, label, body, css="", defs=""):
    os.makedirs("dist", exist_ok=True)
    with open(f"dist/{name}.svg", "w", encoding="utf-8") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">'
                f'<style>@font-face{{font-family:B;src:url(data:font/woff2;base64,{FONT}) format("woff2")}}text{{font-family:B,"Arial Narrow",sans-serif;font-weight:600}}'
                f'{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
                f'<defs><clipPath id="card"><rect width="{w}" height="{h}" rx="14"/></clipPath>{defs}</defs><g clip-path="url(#card)">{body}</g></svg>')

def smooth(pts):
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for (a, b), (c, e) in zip(pts, pts[1:]):
        m = (a + c) / 2
        d += f"C{m:.1f} {b:.1f} {m:.1f} {e:.1f} {c:.1f} {e:.1f}"
    return d

def hills(base, amp, waves, phase):  # tiles every 1000px, so it can scroll forever
    return smooth([(x, base - amp * (.5 + .3 * math.sin(2 * math.pi * waves * x / 1000 + phase) + .2 * math.sin(2 * math.pi * (waves + 3) * x / 1000 + 2 * phase))) for x in range(0, 2001, 25)]) + "V470H0Z"

def palm(x, y, s, c):
    leaves = "".join(f'<path d="M0 -60Q{dx*.5:.0f} {-60+dy-16:.0f} {dx} {-60+dy}Q{dx*.45:.0f} {-60+dy-5:.0f} 0 -56Z"/>' for dx, dy in ((34, 10), (28, -12), (-34, 12), (-28, -12), (20, 26), (-20, 27)))
    return f'<g transform="translate({x} {y}) scale({s})" fill="{c}"><path d="M-3 0Q4 -30 -1 -60H3Q8 -30 4 0Z"/>{leaves}</g>'

def journey(d):
    weeks = [sum(w) for w in d["weeks"]]
    top = max(weeks) or 1
    step = 1000 / (len(weeks) - 1)
    ridge = smooth([(i * step, 292 - 118 * (n / top) ** .55) for i, n in enumerate(weeks)]) + "V470H0Z"
    stars = "".join(f'<circle cx="{(i*197+61)%1000}" cy="{(i*89+17)%210}" r="{1+(i%3)*.5}" class="tw" style="animation-delay:-{i%7*.6:.1f}s"/>' for i in range(60))
    near = "".join(palm(x + k, y, s, "#0f3f3c") for k in (0, 1000) for x, y, s in ((70, 352, .95), (118, 356, .7), (420, 352, .85), (640, 354, 1.0), (690, 356, .72), (905, 353, .8)))
    arch = "".join(f'<path d="M{x} 372H{x+100}V470H{x+84}V424A34 34 0 0 0 {x+16} 424V470H{x}Z"/>' for x in range(0, 1200, 100))
    wave = "".join(f'<path d="M{(i*137)%1000} {432+i%4*10}h{26+i%3*14}" class="wv" style="animation-delay:-{i%5*.7:.1f}s"/>' for i in range(26))
    cols, wheel, train = [(RED, SAND), (GOLD, INK), ("#1d7a7d", SAND), (SAND, INK), ("#2d5580", SAND)], "", ""
    for i, s in enumerate(CONTAINERS):
        x, (c, f) = 52 + i * 140, cols[i % 5]
        train += f'<path d="M{x-8} 356h140" stroke="#0a1c22" stroke-width="7"/><rect x="{x}" y="298" width="124" height="54" rx="2" fill="{c}"/>'
        train += "".join(f'<path d="M{x+k} 302v46" stroke="#000" stroke-opacity=".13" stroke-width="3"/>' for k in range(8, 124, 9))
        train += t(x + 62, 333, s, 23, f, 'text-anchor="middle" letter-spacing=".5"')
        wheel += "".join(f'<circle cx="{x+k}" cy="363" r="8"/>' for k in (16, 36, 88, 108))
    x = 752
    train += (f'<path d="M{x-8} 356h190" stroke="#0a1c22" stroke-width="8"/><path d="M{x} 352V288q0-6 6-6h116q28 0 42 34l12 26q3 10-8 10z" fill="{RED}"/><path d="M{x} 326h167l6 13H{x}z" fill="{SAND}"/>'
              f'<path d="M{x+126} 291q18 2 27 26h-27z" fill="#123"/><path class="lit" d="M{x+126} 291q18 2 27 26h-27z" fill="#ffe39a"/>'
              + "".join(f'<rect x="{x+k}" y="294" width="20" height="18" rx="2" fill="#123"/><rect class="lit" x="{x+k}" y="294" width="20" height="18" rx="2" fill="#ffe39a"/>' for k in (14, 42, 70, 98))
              + f'<circle cx="{x+170}" cy="341" r="4" fill="#fff3c4"/>')
    wheel += "".join(f'<circle cx="{x+k}" cy="363" r="8"/>' for k in (18, 38, 58, 116, 136, 156))
    sign = (f'<path d="M90 0V34M432 0V34" stroke="#0a1c22" stroke-width="5"/><rect x="44" y="32" width="436" height="134" rx="8" fill="{GOLD}"/><rect x="51" y="39" width="422" height="120" rx="4" fill="none" stroke="#111" stroke-width="2.5"/>'
            + t(262, 101, NAME, 70, "#111", 'text-anchor="middle" letter-spacing="1.5" textLength="380" lengthAdjust="spacingAndGlyphs"') + t(262, 127, ROLE, 22, "#111", 'text-anchor="middle"') + t(262, 149, ABOUT, 17, "#111", 'text-anchor="middle"'))
    body = (f'<rect width="1000" height="470" fill="url(#sky)"/><rect class="dusk" width="1000" height="300" fill="url(#dsk)" opacity="0"/><rect class="night" width="1000" height="470" fill="#081a2e" opacity="0"/><g class="lit" fill="#fff">{stars}</g>'
            f'<g class="orbit"><circle cx="660" cy="62" r="34" fill="#fff1c0"/><circle cx="660" cy="62" r="52" fill="#fff1c0" opacity=".25"/><circle cx="660" cy="598" r="26" fill="#e8f1f2"/><circle cx="650" cy="592" r="6" fill="#c6d6d9"/><circle cx="668" cy="606" r="4" fill="#c6d6d9"/></g>'
            f'<path d="{ridge}" fill="url(#rdg)"/><g class="far"><path d="{hills(330, 60, 2, 1)}" fill="#2f7a6b"/></g><g class="mid"><path d="{hills(366, 44, 3, 4)}" fill="#1c5a50"/>{near}</g>'
            f'<rect y="414" width="1000" height="56" fill="#17606b"/><g stroke="#8fd3cf" stroke-width="2" stroke-linecap="round">{wave}</g>'
            f'<g class="near" fill="#7d3b2a">{arch}</g><rect y="368" width="1000" height="9" fill="#5a281c"/>'
            f'<rect class="shade" width="1000" height="470" fill="#061423" opacity="0"/><path class="lit" d="M{x+172} 340L1000 312V384Z" fill="url(#beam)"/>'
            f'<g class="bob">{train}</g><g fill="#0a1c22" stroke="#8fa3a6" stroke-width="1.8">{wheel}</g><g class="wheels" fill="none" stroke="#8fa3a6" stroke-width="3" stroke-dasharray="3 6.42">{wheel.replace('r="8"', 'r="4.5"')}</g>{sign}'
            f'<rect y="440" width="1000" height="30" fill="{DEEP}"/>' + t(20, 460, f"The far hills are my last 12 months on GitHub, one point per week: {d['total']:,} contributions", 17, SAND))
    css = ("@keyframes o{to{transform:rotate(330deg)}}@keyframes n{0%,34%{opacity:0}46%,86%{opacity:var(--o)}96%,to{opacity:0}}@keyframes k{0%,30%{opacity:0}39%{opacity:.9}48%,84%{opacity:0}91%{opacity:.8}98%,to{opacity:0}}"
           "@keyframes s{to{transform:translateX(-1000px)}}@keyframes a{to{transform:translateX(-100px)}}@keyframes b{50%{transform:translateY(-1.3px)}}@keyframes w{to{stroke-dashoffset:-28.26}}@keyframes tw{50%{opacity:.25}}@keyframes wv{50%{transform:translateX(-22px);opacity:.3}}"
           ".orbit{transform-origin:660px 330px;transform:rotate(-30deg);animation:o 48s linear infinite}.night{--o:.88;animation:n 48s linear infinite}.shade{--o:.42;animation:n 48s linear infinite}.lit{--o:1;opacity:0;animation:n 48s linear infinite}.dusk{animation:k 48s linear infinite}"
           ".far{animation:s 90s linear infinite}.mid{animation:s 26s linear infinite}.near{animation:a 1.1s linear infinite}.bob{animation:b .55s ease-in-out infinite}.wheels{animation:w .5s linear infinite}.tw{animation:tw 4s infinite}.wv{animation:wv 4s ease-in-out infinite}")
    save("journey", 1000, 470, f"{NAME}. {ROLE}. A train carrying {', '.join(CONTAINERS)} past hills drawn from {d['total']} contributions.", body, css,
         '<linearGradient id="sky" x2="0" y2="1"><stop stop-color="#3f93a8"/><stop offset=".45" stop-color="#a9d6cf"/><stop offset=".64" stop-color="#fbe3b0"/></linearGradient><linearGradient id="dsk" x2="0" y2="1"><stop stop-color="#5b3a63"/><stop offset=".6" stop-color="#d8663f"/><stop offset="1" stop-color="#f7b451"/></linearGradient>'
         '<linearGradient id="rdg" gradientUnits="userSpaceOnUse" x2="0" y1="170" y2="320"><stop stop-color="#4f8f8c"/><stop offset="1" stop-color="#8fc0ae"/></linearGradient><linearGradient id="beam"><stop stop-color="#ffe9a8" stop-opacity=".85"/><stop offset="1" stop-color="#ffe9a8" stop-opacity="0"/></linearGradient>')

def ticket(d):
    days = [n for w in d["weeks"] for n in w]
    cur, best = streaks(d["every_day"])
    m = int((dt.date.today() - dt.date.fromisoformat(d["created"])).days // 30.44)
    paper, body = "#cfe5da", ""
    lab = lambda x, y, k, v, s=27: t(x, y, k, 15, "#3f6a68", 'letter-spacing=".6"') + t(x, y + s, v, s, INK)
    body += f'<path d="M14 0H726a16 16 0 0 0 32 0H986q14 0 14 14V286q0 14-14 14H758a16 16 0 0 0-32 0H14q-14 0-14-14V14Q0 0 14 0Z" fill="{paper}"/><path d="M0 0H726a16 16 0 0 0 16 16V46H0z" fill="{RED}"/><path d="M758 0h242v46H742V16a16 16 0 0 0 16-16z" fill="{RED}"/>'
    body += t(28, 32, "PARAS EXPRESS", 27, SAND, 'letter-spacing="1"') + t(708, 31, "One way, no return", 19, SAND, 'text-anchor="end"') + t(770, 32, "LOGBOOK", 24, SAND, 'letter-spacing="1"')
    f = TICKET
    body += lab(28, 78, *f[0], 33) + f'<g stroke="{RED}" stroke-width="3" fill="none"><path d="M296 104h62"/><path class="go" d="M350 95l10 9-10 9"/></g>' + lab(388, 78, *f[1], 33)
    body += lab(28, 146, *f[2]) + lab(190, 146, *f[3]) + lab(590, 146, *f[4])
    x = 28.0
    for n in days[-84:]:  # the barcode is the last 12 weeks: thicker bar = busier day
        w = 1.4 + min(n, 14) * .36
        body += f'<rect x="{x:.1f}" y="206" width="{w:.1f}" height="56" fill="{INK}"/>'
        x += w + 2.3
    body += t(28, 282, "Barcode: my last 12 weeks of commits. Thicker bar, busier day.", 15, "#3f6a68")
    body += f'<path d="M742 24V280" stroke="{INK}" stroke-width="2.5" stroke-dasharray="2 8" stroke-linecap="round"/>'
    body += t(770, 100, f"{d['total']:,}", 56, INK) + t(770, 121, "contributions in 12 months", 18, "#3f6a68")
    for i, (k, v) in enumerate((("Longest streak", f"{best} days"), ("Public repos", d["repos"]), ("On GitHub", f"{m//12} yr {m%12} mo"))):
        body += t(770, 154 + i * 27, k, 19, "#3f6a68") + t(974, 154 + i * 27, v, 21, INK, 'text-anchor="end"')
    s = f"{cur}-DAY STREAK" if cur > 1 else "ON BOARD"
    body += f'<g class="stamp"><g transform="translate(872 254) rotate(-5)"><rect x="-88" y="-21" width="176" height="40" rx="5" fill="none" stroke="{RED}" stroke-width="3.5"/>' + t(0, 8, s, 27, RED, 'text-anchor="middle" letter-spacing="1"') + '</g></g>'
    save("ticket", 1000, 300, "Train ticket: " + ", ".join(f"{k.lower()} {v}" for k, v in TICKET) + f". {d['total']} contributions, longest streak {best} days, {d['repos']} public repos.", body,
         "@keyframes st{0%,4%{transform:scale(1.7);opacity:0}8%,94%{transform:scale(1);opacity:1}to{transform:scale(1);opacity:0}}@keyframes go{50%{transform:translateX(9px)}}.stamp{transform-origin:872px 254px;animation:st 9s ease-in infinite}.go{animation:go 1.6s ease-in-out infinite}")

def routes():
    A, B, C = "M70 172H930", "M110 66H344L450 172L556 278H790", "M110 278H344L450 172L556 66H930"
    lines = [(A, GOLD), (B, "#ef6a45"), (C, AQUA)]
    body = f'<rect width="1000" height="350" fill="{DEEP}"/>' + "".join(f'<path d="{p}" fill="none" stroke="{c}" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>' for p, c in lines)
    body += '<path class="dig" d="M806 278H930" stroke="#ef6a45" stroke-width="11" stroke-dasharray="13 11"/>'
    body += "".join(f'<path d="{p}" class="flow" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="3" stroke-dasharray="4 26"/>' for p, _ in lines)
    for x, y, s, dy in ((110, 172, "Java", -20), (270, 172, "Maven", -20), (650, 172, "PostgreSQL", -20), (800, 172, "JavaScript", -20), (930, 172, "React", -20),
                        (110, 66, "Git", 34), (270, 66, "GitHub Actions", 34), (650, 278, "Docker", 34), (110, 278, "Python", -20), (270, 278, "Ollama", -20), (650, 66, "Spring AI", 34), (800, 66, "pgvector", 34)):
        body += f'<circle cx="{x}" cy="{y}" r="9" fill="{DEEP}" stroke="#fff" stroke-width="4"/>' + t(x, y + dy, s, 23, "#fff", 'text-anchor="middle"')
    body += f'<circle class="hub" cx="450" cy="172" r="24" fill="none" stroke="#fff" stroke-width="3"/><circle cx="450" cy="172" r="17" fill="{DEEP}" stroke="#fff" stroke-width="6"/>' + t(450, 106, "Spring Boot", 26, "#fff", 'text-anchor="middle"')
    body += t(868, 312, "Under construction: still learning", 18, "#f3a48c", 'text-anchor="middle"')
    for i, (p, c) in enumerate(lines):
        body += f'<g class="tr" style="offset-path:path(\'{p}\');animation-duration:{17+i*4}s;animation-delay:-{i*5+3}s"><rect x="-21" y="-8" width="42" height="16" rx="8" fill="#fff"/><rect x="-14" y="-4" width="8" height="8" rx="2" fill="{c}"/><rect x="-3" y="-4" width="8" height="8" rx="2" fill="{c}"/><rect x="8" y="-4" width="8" height="8" rx="2" fill="{c}"/></g>'
    for i, (s, c) in enumerate((("Backend and web line", GOLD), ("DevOps line", "#ef6a45"), ("AI line", AQUA))):
        x = 30 + (0, 200, 320)[i]
        body += f'<rect x="{x}" y="323" width="22" height="8" rx="4" fill="{c}"/>' + t(x + 30, 333, s, 18, "#c9d8d6")
    save("routes", 1000, 350, "Skills as a metro map. Backend and web: Java, Maven, Spring Boot, PostgreSQL, JavaScript, React. DevOps: Git, GitHub Actions, Docker, still learning. AI: Python, Ollama, Spring AI, pgvector.", body,
         "@keyframes tr{from{offset-distance:0%}to{offset-distance:100%}}@keyframes fl{to{stroke-dashoffset:-60}}@keyframes h{from{r:18px;opacity:.9}to{r:42px;opacity:0}}@keyframes dg{50%{opacity:.3}}.tr{animation:tr 17s ease-in-out infinite alternate}.flow{animation:fl 2.4s linear infinite}.hub{animation:h 2.6s ease-out infinite}.dig{animation:dg 2s infinite}")

def board(d):
    clean = lambda s: re.sub(r"^\W*[A-Z]+-\d+\W+", "", s)
    rows = [(f"EXP {i+1}", n, s, "RUNNING", GOLD) for i, (n, s) in enumerate(d["projects"])]
    rows += [(f"#{n}", "Apache Fineract" if r == "fineract" else r, clean(s), st, AQUA if st == "MERGED" else "#ff9d6e") for r, n, s, st in d["prs"][:4]]
    h, body = 122 + 38 * len(rows), ""
    cols, cw = ((0, 6), (7, 16), (24, 39), (64, 7)), 13.35
    body += f'<rect width="1000" height="{h}" fill="#161a1c"/>' + t(26, 42, "DEPARTURES", 34, "#fff", 'letter-spacing="1"')
    body += t(974, 40, f"Open source: {d['n_open']} open, {d['n_merged']} merged upstream", 20, "#c3cccc", 'text-anchor="end"')
    for (c, _), s in zip(cols, ("No.", "Line", "Service", "Status")):
        body += t(f"{26+c*cw:.0f}", 72, s, 17, "#93a1a2")
    for i, r in enumerate(rows):
        y = 82 + i * 38
        for (c, n), s in zip(cols, r):
            s = s.upper()
            s = s if len(s) <= n else s[:n - 1].rstrip() + "…"
            col = r[4] if c in (0, 64) else SAND
            for k in range(n):
                x, ch = 26 + (c + k) * cw, s[k:k + 1].strip()
                body += f'<rect x="{x:.1f}" y="{y}" width="12.2" height="30" rx="2" fill="#262c2f"/>'
                if ch:
                    body += f'<text x="{x+6.1:.1f}" y="{y+22}" font-size="21" fill="{col}" text-anchor="middle" class="f" style="animation-delay:{i*.35+(c+k)*.035:.2f}s">{escape(ch)}</text>'
        body += f'<path d="M20 {y+15}H980" stroke="#161a1c" stroke-width="1.4"/>'
    body += t(26, h - 14, "Open means waiting for review. Merged means it is now part of the project.", 16, "#93a1a2")
    save("board", 1000, h, "Departures board. " + ". ".join(f"{r[1]}: {r[2]}, {r[3].lower()}" for r in rows), body,
         "@keyframes f{0%,3.4%{transform:scaleY(1)}.8%,2.4%{transform:scaleY(0)}1.6%{transform:scaleY(.7)}to{transform:scaleY(1)}}.f{transform-box:fill-box;transform-origin:center;animation:f 14s linear infinite}")

def build(d):
    journey(d); ticket(d); routes(); board(d)
    for old in ("header", "portrait", "info", "stack", "projects", "prs", "skyline"):
        if os.path.exists(f"dist/{old}.svg"):
            os.remove(f"dist/{old}.svg")

FONT = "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"

if __name__ == "__main__":
    build(fetch())

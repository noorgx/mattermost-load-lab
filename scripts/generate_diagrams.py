"""Writes docs/diagrams/architecture.drawio (9 pages). Run: python scripts/generate_diagrams.py
Export: draw.io -x -f png -p <page, from 1> -o docs/diagrams/<n>.png docs/diagrams/architecture.drawio
"""

import pathlib
from xml.sax.saxutils import escape

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "diagrams" / "architecture.drawio"

# One color meaning on every page
OURS = "#1971C2"  # built in this repo
EXT = "#E8590C"  # outside systems and people's tools
DATA = "#2B8A3E"  # data stores, queues, caches
INFRA = "#495057"  # hosting, CI, network
RED = "#C92A2A"  # failure path
GREY = "#868E96"
FILL = {OURS: "#E7F5FF", EXT: "#FFF4E6", DATA: "#EBFBEE", INFRA: "#F1F3F5", RED: "#FFF5F5"}

# AWS architecture icon colors (official categories)
AWS_COMPUTE = "#ED7100"
AWS_DB = "#C925D1"
AWS_STORAGE = "#7AA116"
AWS_NET = "#8C4FFF"
AWS_SEC = "#DD344C"
AWS_MGMT = "#E7157B"
AWS_APP = "#E7157B"


class Page:
    def __init__(self, key, name, w=1500, h=900):
        self.key, self.name, self.w, self.h = key, name, w, h
        self.cells, self.n = [], 1

    def id(self):
        self.n += 1
        return f"{self.key}{self.n}"

    def add(self, style, value="", x=0, y=0, w=120, h=60, parent="1", edge=False, src=None, tgt=None, points=None):
        cid = self.id()
        a = f'id="{cid}" value="{escape(value, {chr(34): "&quot;"})}" style="{style}" parent="{parent}"'
        if edge:
            a += ' edge="1"' + (f' source="{src}"' if src else "") + (f' target="{tgt}"' if tgt else "")
            pts = ""
            if points:
                pts = '<Array as="points">' + "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points) + "</Array>"
            geo = f'<mxGeometry relative="1" as="geometry">{pts}</mxGeometry>'
        else:
            a += ' vertex="1"'
            geo = f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/>'
        self.cells.append(f"<mxCell {a}>{geo}</mxCell>")
        return cid

    def title(self, text, sub=""):
        self.add("text;html=1;fontSize=20;fontStyle=1;align=left;verticalAlign=middle;", text, 40, 16, 1000, 32)
        if sub:
            self.add("text;html=1;fontSize=12;fontColor=#495057;align=left;verticalAlign=middle;", sub, 40, 46, 1300, 22)

    def box(self, label, x, y, w, h, color, bold=False, size=12):
        return self.add(
            f"rounded=1;arcSize=8;html=1;whiteSpace=wrap;fillColor={FILL.get(color, '#FFFFFF')};strokeColor={color};"
            f"strokeWidth=1.5;fontSize={size};{'fontStyle=1;' if bold else ''}",
            label, x, y, w, h,
        )

    def db(self, label, x, y, w=120, h=74, color=DATA):
        return self.add(
            f"shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=10;html=1;whiteSpace=wrap;fillColor={FILL[color]};"
            f"strokeColor={color};strokeWidth=1.5;fontSize=11;",
            label, x, y, w, h,
        )

    def queue(self, label, x, y, w=150, h=48):
        return self.add(
            f"shape=mxgraph.basic.layered_rect;dx=8;html=1;whiteSpace=wrap;fillColor={FILL[DATA]};strokeColor={DATA};"
            "strokeWidth=1.5;fontSize=11;",
            label, x, y, w, h,
        )

    def redis(self, label, x, y, size=54):
        # Official Redis logo shape from the draw.io "mscae" / "cisco" set is not stable; use the AWS ElastiCache icon.
        return self.aws("elasticache_for_redis", label, x, y, AWS_DB, size)

    def group(self, label, x, y, w, h, color, dashed=True):
        return self.add(
            f"rounded=1;arcSize=3;html=1;fillColor=none;{'dashed=1;' if dashed else ''}strokeColor={color};strokeWidth=2;"
            f"verticalAlign=top;align=left;spacingLeft=10;spacingTop=4;fontStyle=1;fontColor={color};fontSize=12;",
            label, x, y, w, h,
        )

    def aws_group(self, kind, label, x, y, w, h, stroke, dashed=False):
        icons = {"cloud": "group_aws_cloud_alt", "region": "group_region", "vpc": "group_vpc2",
                 "public": "group_security_group", "private": "group_security_group", "az": None}
        icon = icons.get(kind)
        style = (
            f"points=[];outlineConnect=0;html=1;whiteSpace=wrap;fontSize=12;fontStyle=1;container=1;collapsible=0;"
            f"recursiveResize=0;shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.{icon};strokeColor={stroke};fillColor=none;"
            f"verticalAlign=top;align=left;spacingLeft=30;fontColor={stroke};{'dashed=1;' if dashed else 'dashed=0;'}"
            if icon else
            f"rounded=0;html=1;fillColor=none;dashed=1;strokeColor={stroke};verticalAlign=top;align=center;fontColor={stroke};fontSize=12;fontStyle=1;"
        )
        return self.add(style, label, x, y, w, h)

    def aws(self, res, label, x, y, color, size=54):
        return self.add(
            f"sketch=0;outlineConnect=0;fontColor=#232F3E;gradientColor=none;fillColor={color};strokeColor=#ffffff;dashed=0;"
            f"verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=11;fontStyle=0;aspect=fixed;"
            f"shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.{res};labelBackgroundColor=#FFFFFF;",
            label, x, y, size, size,
        )

    def person(self, label, x, y):
        return self.add(
            "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;fontSize=12;"
            "strokeColor=#343A40;fillColor=#FFFFFF;",
            label, x, y, 30, 56,
        )

    def arrow(self, s, t, label="", color=GREY, dashed=False, points=None, both=False):
        return self.add(
            f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;strokeColor={color};strokeWidth=1.5;"
            f"fontSize=10;labelBackgroundColor=#FFFFFF;{'dashed=1;' if dashed else ''}{'startArrow=block;startFill=1;' if both else ''}",
            label, edge=True, src=s, tgt=t, points=points,
        )

    def line(self, s, t, label=""):
        return self.add(f"endArrow=none;html=1;strokeColor={GREY};fontSize=10;labelBackgroundColor=#FFFFFF;", label, edge=True, src=s, tgt=t)

    def text(self, label, x, y, w=300, h=24, size=11, bold=False, color="#212529", align="left"):
        return self.add(
            f"text;html=1;whiteSpace=wrap;align={align};verticalAlign=middle;fontSize={size};fontColor={color};"
            f"{'fontStyle=1;' if bold else ''}",
            label, x, y, w, h,
        )

    def legend(self, x, y):
        self.text("Legend", x, y, 120, 20, 12, True)
        for i, (c, t) in enumerate([(OURS, "Built in this repo"), (EXT, "Outside system / user tool"),
                                    (DATA, "Data store / queue / cache"), (INFRA, "Hosting / CI / network"),
                                    (RED, "Failure path")]):
            self.add(f"rounded=1;html=1;fillColor={FILL[c]};strokeColor={c};strokeWidth=1.5;", "", x, y + 26 + i * 22, 16, 14)
            self.text(t, x + 24, y + 21 + i * 22, 190, 22, 11)

    def table(self, title, fields, x, y, color=DATA, w=240):
        h = 26 + 16 * len(fields)
        cid = self.add(
            f"swimlane;fontStyle=1;startSize=26;fillColor={FILL.get(color, '#fff')};strokeColor={color};html=1;fontSize=12;",
            title, x, y, w, h,
        )
        self.add("text;html=1;align=left;verticalAlign=top;spacingLeft=6;fontSize=10;whiteSpace=wrap;",
                 "<br>".join(fields), 0, 26, w, h - 26, parent=cid)
        return cid

    def az(self, path, label, x, y, size=50):
        return self.add(
            f"image;aspect=fixed;html=1;points=[];align=center;fontSize=11;image=img/lib/azure2/{path}.svg;"
            "verticalLabelPosition=bottom;verticalAlign=top;labelBackgroundColor=#FFFFFF;",
            label, x, y, size, size,
        )

    def phone(self, label, x, y, color=OURS):
        return self.add(
            f"shape=mxgraph.android.phone2;strokeWidth=2;html=1;fillColor={FILL[color]};strokeColor={color};"
            "verticalLabelPosition=bottom;verticalAlign=top;fontSize=11;whiteSpace=wrap;",
            label, x, y, 50, 90,
        )

    def state(self, label, x, y, color=OURS, w=150, h=50):
        return self.add(
            f"rounded=1;arcSize=30;html=1;whiteSpace=wrap;fillColor={FILL[color]};strokeColor={color};fontSize=11;",
            label, x, y, w, h,
        )

    def dot(self, x, y):
        return self.add("ellipse;html=1;fillColor=#212529;strokeColor=none;", "", x, y, 20, 20)

    def xml(self):
        edges = [c for c in self.cells if 'edge="1"' in c]
        others = [c for c in self.cells if 'edge="1"' not in c]
        body = '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(edges + others)
        return (
            f'<diagram id="{self.key}" name="{escape(self.name)}"><mxGraphModel dx="{self.w}" dy="{self.h}" grid="1" gridSize="10" '
            f'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.w}" '
            f'pageHeight="{self.h}" math="0" shadow="0"><root>{body}</root></mxGraphModel></diagram>'
        )


pages = []


def msg(p, xs, a, b, label, y, color="#212529"):
    p.add(f"endArrow=block;endFill=1;html=1;strokeColor={color};fontSize=10;labelBackgroundColor=#FFFFFF;fontColor={color};", label, edge=True)
    p.cells[-1] = p.cells[-1].replace('<mxGeometry relative="1" as="geometry"></mxGeometry>',
        f'<mxGeometry relative="1" as="geometry"><mxPoint x="{xs[a]}" y="{y}" as="sourcePoint"/><mxPoint x="{xs[b]}" y="{y}" as="targetPoint"/></mxGeometry>')


def lifelines(p, cols, top=90, gap=300, x0=80, height=740):
    xs = []
    for i, (n, c) in enumerate(cols):
        x = x0 + i * gap
        xs.append(x + 90)
        p.box(f"<b>{n}</b>", x, top, 180, 40, c)
        p.add(f"line;strokeWidth=1;direction=south;html=1;dashed=1;strokeColor={GREY};", "", x + 89, top + 40, 2, height)
    return xs


# ---------- 1. Context ----------
p = Page("ctx", "1 System context", 1400, 700)
p.title("System context (C4 level 1)", "A load-testing lab around a self-hosted Mattermost")
eng = p.person("Performance engineer", 70, 160)
dev = p.person("Developer", 70, 430)
lab = p.box("<b>Load lab</b><br>k6 (REST + websockets), Locust, JMeter,<br>SLO thresholds, bottleneck report", 300, 270, 300, 100, OURS)
mm = p.box("<b>Mattermost Team Edition 12.2</b><br>REST API, websocket events", 720, 200, 300, 80, EXT)
pg = p.db("Postgres 17", 820, 380, 120, 90)
mon = p.box("<b>Prometheus + Grafana</b><br>k6 metrics, cAdvisor, postgres-exporter", 720, 520, 300, 70, DATA)
gh = p.box("<b>GitHub Actions</b><br>SLO gate on every push", 300, 90, 300, 60, INFRA)
p.arrow(eng, lab, "runs profiles, reads dashboards")
p.arrow(dev, gh, "push / PR")
p.arrow(gh, lab, "ci profile")
p.arrow(lab, mm, "HTTP + WS")
p.arrow(mm, pg, "SQL")
p.arrow(lab, mon, "remote write")
p.legend(1150, 420)
pages.append(p)

# ---------- 2. Containers ----------
p = Page("cnt", "2 Containers", 1600, 820)
p.title("Containers (C4 level 2)", "docker compose; fixed limits: Mattermost 2 CPU / 2 GB, Postgres 2 CPU / 1 GB")
p.group("System under test", 40, 90, 640, 400, EXT)
mm = p.box("<b>mattermost</b> :8065<br>Team Edition 12.2.0<br>pool: 100 (stock) / 20 (tuned)", 80, 140, 300, 80, EXT)
pg = p.db("postgres 17.12<br>pg_stat_statements", 470, 130, 170, 100)
p.arrow(mm, pg, "SQL")
p.text("No /metrics on Team Edition (Enterprise only)", 80, 250, 400, 22, 11, color=RED)
p.group("Load generators", 40, 530, 640, 250, OURS)
k6 = p.box("<b>k6 1.8</b><br>posters, readers (open model)<br>websocket listeners", 70, 580, 280, 80, OURS)
lo = p.box("<b>Locust 2.48</b><br>REST mix", 380, 580, 130, 60, OURS)
jm = p.box("<b>JMeter 5.6</b><br>REST mix", 530, 580, 130, 60, OURS)
seed = p.box("seed.py: 240 users, 20 channels,<br>4,000 posts", 70, 690, 280, 50, OURS)
p.arrow(k6, mm, "REST + WS", points=[(210, 510), (230, 510)])
p.arrow(seed, mm, "", dashed=True, points=[(40, 715), (25, 715), (25, 180), (80, 180)])
p.group("Monitoring", 740, 90, 820, 690, DATA)
prom = p.box("<b>Prometheus 3.17</b> :9090<br>remote-write receiver", 780, 140, 260, 70, DATA)
gf = p.box("<b>Grafana 13.2</b> :3001<br>provisioned dashboard", 1100, 140, 260, 70, DATA)
cad = p.box("<b>cAdvisor 0.61</b><br>CPU, throttling, memory", 780, 320, 260, 70, DATA)
pge = p.box("<b>postgres-exporter 0.21</b><br>activity, tps, statements (15 s)", 1100, 320, 300, 70, DATA)
p.arrow(gf, prom, "PromQL")
p.arrow(prom, cad, "scrape 5 s")
p.arrow(prom, pge, "scrape 15 s", points=[(1000, 265), (1250, 265)])
p.arrow(pge, pg, "SQL", points=[(1250, 450), (555, 450)])
p.arrow(k6, prom, "k6 metrics (remote write)", points=[(365, 620), (365, 755), (715, 755), (715, 175)])
p.legend(1250, 560)
pages.append(p)

# ---------- 3. Deployment (CI) ----------
p = Page("dep", "3 CI deployment", 1500, 700)
p.title("Deployment: GitHub Actions SLO gate", "Same compose files on a 4-vCPU runner; k6 exit code 99 fails the build")
steps = ["compose up (tuned) --wait", "mmctl: admin user", "seed.py (240 users, 4,000 posts)", "k6 ci profile: 50 listeners, 10 posts/s, 20 reads/s, 2 min",
         "SLO thresholds -> exit 99 = red build", "Locust 1 min, JMeter 1 min (error rate < 1%)", "artifacts: k6 summary, JMeter HTML report"]
prev = None
for i, s_ in enumerate(steps):
    b = p.box(s_, 80, 100 + i * 75, 520, 50, RED if "exit 99" in s_ else INFRA, bold="exit 99" in s_)
    if prev:
        p.arrow(prev, b, "")
    prev = b
p.group("config job", 700, 100, 520, 200, INFRA)
p.box("compose config -q (both files)", 730, 140, 460, 40, INFRA)
p.box("promtool check config", 730, 195, 460, 40, INFRA)
p.box("dashboard JSON parses", 730, 250, 220, 36, INFRA)
p.text("Heavier profiles (load, stress) via workflow_dispatch input.", 700, 340, 520, 24, 11)
pages.append(p)

# ---------- 4. Data flow ----------
p = Page("df", "4 Data flow", 1600, 700)
p.title("Data flow: how one run turns into a verdict")
k6 = p.box("k6 VUs", 40, 150, 140, 60, OURS)
mm = p.box("Mattermost", 260, 150, 160, 60, EXT)
pg = p.db("Postgres", 500, 130, 120, 100)
ws = p.box("websocket 'posted' events", 260, 300, 220, 50, EXT)
dl = p.box("ws_delivery_ms<br>= arrival - send", 40, 290, 170, 70, OURS)
prom = p.db("Prometheus", 760, 130, 150, 100, DATA)
gf = p.box("Grafana dashboard", 1000, 150, 200, 60, DATA)
th = p.box("<b>k6 thresholds</b><br>(SLOs)", 760, 330, 200, 60, RED)
out = p.box("exit 0 / 99,<br>results/*.json", 1040, 330, 180, 60, INFRA)
rep = p.box("bottleneck report<br>(stage table, queries)", 1260, 150, 220, 60, OURS)
p.arrow(k6, mm, "POST /posts (lt:send_ms)")
p.arrow(mm, pg, "INSERT, UPDATE Channels")
p.arrow(mm, ws, "fan-out")
p.arrow(ws, dl, "")
p.arrow(k6, prom, "remote write", points=[(110, 100), (835, 100)])
p.arrow(pg, prom, "exporter", dashed=True)
p.arrow(prom, gf, "")
p.arrow(gf, rep, "")
p.arrow(dl, th, "", points=[(125, 430), (860, 430)])
p.arrow(th, out, "")
p.legend(1260, 380)
pages.append(p)

# ---------- 5. Sequence ----------
p = Page("seq", "5 Sequence", 1600, 900)
p.title("Sequence: one message, measured end to end", "Normal path in black; overload path in red")
xs = lifelines(p, [("k6 poster", OURS), ("Mattermost", EXT), ("Postgres", DATA), ("k6 listener (WS)", OURS)], gap=330)
msg(p, xs, 3, 1, "WS connect + authentication_challenge(token)", 160)
msg(p, xs, 0, 1, "POST /api/v4/posts {message: 'lt:1765720000123 ...'}", 220)
msg(p, xs, 1, 2, "INSERT INTO Posts", 260)
msg(p, xs, 1, 2, "UPDATE Channels SET TotalMsgCount = +1 (hot row)", 300)
msg(p, xs, 2, 1, "commit", 340)
msg(p, xs, 1, 0, "201 (create_post p95 13 ms tuned)", 380)
msg(p, xs, 1, 3, "event 'posted' to channel members", 420)
p.text("listener: ws_delivery_ms = now - 1765720000123", xs[3] - 200, 435, 400, 22, 10)
p.add(f"rounded=1;arcSize=4;html=1;whiteSpace=wrap;fillColor=none;strokeColor={RED};strokeWidth=1.5;fontSize=12;align=left;verticalAlign=top;spacingLeft=12;spacingTop=6;",
      "<b>alt: stock pool (100 connections) past ~420 req/s</b>", 50, 490, 1400, 360)
msg(p, xs, 0, 1, "POST /posts", 540, RED)
msg(p, xs, 1, 2, "up to 100 backends compete for 2 CPUs and 20 hot channel rows", 580, RED)
p.text("CPU quota used up -> cgroup throttles Postgres 70-100% of periods -> every backend stalls", xs[1] + 20, 595, 800, 22, 10, color=RED)
msg(p, xs, 2, 1, "commit after ~400 ms", 650, RED)
msg(p, xs, 1, 0, "201 late (p95 417 ms at stage 4): SLO broken", 690, RED)
msg(p, xs, 1, 3, "event late (delivery p95 1.46 s)", 730, RED)
p.text("Tuned: 20 connections, same 2 CPUs -> stays under 17 ms up to ~840 req/s", 120, 790, 900, 22, 11, color=DATA)
pages.append(p)

# ---------- 6. Use cases ----------
p = Page("uc", "6 Use cases", 1400, 700)
p.title("Use cases")
eng = p.person("Performance engineer", 80, 250)
ci = p.person("CI", 1250, 300)
p.group("Load lab", 260, 90, 900, 560, OURS)
items = [("Run smoke / load / stress / soak", 290, 120), ("Find the first bottleneck", 290, 200), ("Compare a config change (A/B/A)", 290, 280),
         ("Read Grafana during a run", 290, 360), ("Compare tools (k6, Locust, JMeter)", 290, 440), ("Write the bottleneck report", 290, 520),
         ("Gate a change on SLOs", 740, 220), ("Validate configs", 740, 320), ("Keep run artifacts", 740, 420)]
els = [p.add(f"ellipse;html=1;whiteSpace=wrap;fillColor={FILL[OURS]};strokeColor={OURS};fontSize=11;", t, x, y, 380, 56) for t, x, y in items]
for i in range(6):
    p.line(eng, els[i])
for i in range(6, 9):
    p.line(ci, els[i])
pages.append(p)

# ---------- 7. Modules ----------
p = Page("mod", "7 Modules", 1500, 760)
p.title("Modules and scripts")
chat = p.table("k6/chat.js", ["PROFILES: smoke, ci, load, probe, stress, soak", "setup(): login 240 users (batches of 25)", "post(), read(), listen()", "thresholds = SLOs; stage tags in stress"], 60, 110, OURS, 380)
k6sh = p.table("scripts/k6.sh", ["docker run grafana/k6 on compose network", "remote write to Prometheus", "results/<label>.json + .txt"], 60, 330, INFRA, 380)
seed = p.table("seed/seed.py", ["team, 20 channels, 240 users", "5 channels per user, 4,000 posts", "idempotent, users.json"], 520, 110, OURS, 340)
lo = p.table("locust/locustfile.py", ["ChatUser (FastHttpUser)", "quitting hook: SLO -> exit 1"], 520, 330, OURS, 340)
jm = p.table("jmeter/mattermost.jmx", ["CSV users, login once, token regex", "post + 2 reads, assertions"], 520, 480, OURS, 340)
mon = p.table("monitoring/", ["prometheus.yml (scrape intervals)", "grafana provisioning + dashboard", "postgres/init.sql"], 940, 110, DATA, 340)
cmp = p.table("compose.yaml / compose.tuned.yaml", ["stock: pool 100", "tuned: pool 20 (same limits)"], 940, 330, INFRA, 340)
p.arrow(k6sh, chat, "")
p.arrow(chat, seed, "users.json", dashed=True)
p.arrow(lo, seed, "", dashed=True)
pages.append(p)

# ---------- 8. ERD ----------
p = Page("erd", "8 ERD", 1500, 700)
p.title("Mattermost tables on the hot path", "Every post writes Posts and updates its Channels row; reads join ChannelMembers")
posts = p.table("Posts", ["<b>Id</b>", "<i>ChannelId</i>, <i>UserId</i>", "CreateAt, Message, Props", "indexes incl. full-text on Message"], 60, 110, EXT, 300)
ch = p.table("Channels", ["<b>Id</b>", "<i>TeamId</i>", "LastPostAt, TotalMsgCount", "<b>hot row: +1 per post</b>"], 460, 110, RED, 280)
cm = p.table("ChannelMembers", ["<b>ChannelId, UserId</b>", "LastViewedAt, MsgCount", "MentionCount"], 840, 110, EXT, 280)
us = p.table("Users", ["<b>Id</b>", "Username, Password (bcrypt)"], 840, 380, EXT, 280)
tm = p.table("Teams / TeamMembers", ["loadtest team, 240 members"], 460, 380, EXT, 280)
rel = f"edgeStyle=entityRelationEdgeStyle;html=1;endArrow=ERmandOne;startArrow=ERzeroToMany;strokeColor={GREY};"
p.add(rel, edge=True, src=posts, tgt=ch)
p.add(rel, edge=True, src=cm, tgt=ch)
p.add(rel, edge=True, src=cm, tgt=us)
p.add(rel, edge=True, src=ch, tgt=tm)
p.text("Top statements under load (pg_stat_statements): INSERT Posts 19%, UPDATE Channels 19%, post reads 27%, ChannelMembers 19%", 60, 600, 1300, 24, 11)
pages.append(p)

# ---------- 9. States ----------
p = Page("st", "9 State machines", 1500, 700)
p.title("State machines", "Top: a websocket listener. Bottom: system health as load rises (stock pool)")
s0 = p.dot(40, 165)
con = p.state("connecting", 100, 150)
auth = p.state("authenticating", 330, 150)
lis = p.state("listening<br>(records delivery)", 560, 150, DATA, 170)
clo = p.state("closed<br>(after 60 s)", 820, 150, INFRA)
fai = p.state("connect failed<br>(ws_connect_failed)", 330, 270, RED, 180)
p.arrow(s0, con)
p.arrow(con, auth, "open")
p.arrow(auth, lis, "token ok")
p.arrow(lis, clo, "timer")
p.arrow(clo, con, "reconnect", dashed=True, points=[(895, 110), (175, 110)])
p.arrow(con, fai, "error", points=[(175, 295)])
h0 = p.dot(40, 495)
ok = p.state("healthy<br>p95 < 20 ms", 100, 480, DATA)
deg = p.state("degraded<br>p99 spikes", 360, 480, EXT)
brk = p.state("SLO broken<br>p95 > 300 ms", 620, 480, RED)
sat = p.state("saturated<br>throughput flat ~600 req/s", 880, 480, RED, 190)
p.arrow(h0, ok)
p.arrow(ok, deg, "~420 req/s")
p.arrow(deg, brk, "~630 req/s")
p.arrow(brk, sat, "Postgres CPU 2.0, throttled 100%")
p.text("Tuned pool: healthy holds to ~840 req/s", 100, 580, 600, 22, 11, color=DATA)
pages.append(p)

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text('<mxfile host="generate_diagrams.py">' + "".join(pg.xml() for pg in pages) + "</mxfile>\n", encoding="utf-8")
print(f"wrote {OUT} ({len(pages)} pages)")

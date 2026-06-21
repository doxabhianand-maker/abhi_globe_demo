"""Generate a standard PPTX explaining the int-tks-demo microservice & architecture."""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

# ---- palette ---------------------------------------------------------------
NAVY = RGBColor(0x1F, 0x2A, 0x44)
BLUE = RGBColor(0x25, 0x63, 0xEB)
LBLUE = RGBColor(0xDB, 0xEA, 0xFE)
GREEN = RGBColor(0x16, 0xA3, 0x4A)
ORANGE = RGBColor(0xF5, 0x9E, 0x0B)
PURPLE = RGBColor(0x7C, 0x3A, 0xED)
GREY = RGBColor(0x64, 0x74, 0x8B)
LGREY = RGBColor(0xF1, 0xF5, 0xF9)
DGREY = RGBColor(0x33, 0x41, 0x55)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x0F, 0x17, 0x2A)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]


def slide():
    return prs.slides.add_slide(BLANK)


def box(s, x, y, w, h, fill=None, line=None, line_w=1.0, shape=MSO_SHAPE.RECTANGLE, round_=False):
    shp = s.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if round_ else shape,
        Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_w)
    shp.shadow.inherit = False
    return shp


def text(s, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, wrap=True):
    """runs: list of paragraphs; each paragraph is list of (txt, size, color, bold, italic)."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if isinstance(para, dict):
            p.space_after = Pt(para.get("space_after", 4))
            p.space_before = Pt(para.get("space_before", 0))
            if "level" in para:
                p.level = para["level"]
            parts = para["parts"]
        else:
            p.space_after = Pt(4)
            parts = para
        for (txt, size, color, bold, italic) in parts:
            r = p.add_run()
            r.text = txt
            r.font.size = Pt(size)
            r.font.color.rgb = color
            r.font.bold = bold
            r.font.italic = italic
            r.font.name = "Segoe UI"
    return tb


def title_bar(s, title, kicker=None):
    box(s, 0, 0, 13.333, 1.15, fill=NAVY)
    box(s, 0, 1.15, 13.333, 0.06, fill=BLUE)
    text(s, 0.6, 0.18, 12, 0.8,
         [[(title, 28, WHITE, True, False)]], anchor=MSO_ANCHOR.MIDDLE)
    if kicker:
        text(s, 0.62, 0.74, 12, 0.35, [[(kicker, 12, LBLUE, False, True)]])


def bullets(s, items, x=0.7, y=1.5, w=12, h=5.6, size=16, gap=8):
    runs = []
    for it in items:
        if isinstance(it, tuple):
            txt, lvl = it
        else:
            txt, lvl = it, 0
        bullet = "•   " if lvl == 0 else "–   "
        color = DGREY if lvl == 0 else GREY
        sz = size if lvl == 0 else size - 2
        runs.append({"parts": [(bullet + txt, sz, color, False, False)],
                     "space_after": gap, "level": lvl})
    text(s, x, y, w, h, runs)


def chip(s, x, y, w, h, label, fill, fg=WHITE, size=12, bold=True, sub=None):
    b = box(s, x, y, w, h, fill=fill, line=None, round_=True)
    runs = [[(label, size, fg, bold, False)]]
    if sub:
        runs.append([(sub, size - 3, fg, False, False)])
    text(s, x, y, w, h, runs, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    return b


def arrow(s, x1, y1, x2, y2, color=GREY, w=2.0):
    conn = s.shapes.add_connector(2, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    conn.line.color.rgb = color
    conn.line.width = Pt(w)
    line_elem = conn.line._get_or_add_ln()
    tail = line_elem.makeelement(qn('a:tailEnd'),
                                 {'type': 'triangle', 'w': 'med', 'len': 'med'})
    line_elem.append(tail)
    return conn


# ===========================================================================
# 1. TITLE
# ===========================================================================
s = slide()
box(s, 0, 0, 13.333, 7.5, fill=NAVY)
box(s, 0, 5.0, 13.333, 0.08, fill=BLUE)
text(s, 0.9, 1.9, 11.5, 1.6,
     [[("int-tks-demo", 50, WHITE, True, False)],
      [("A Database-Backed Microservice on OpenShift", 26, LBLUE, False, False)]])
text(s, 0.92, 5.25, 11.5, 1.5,
     [[("Code & Architecture Overview", 18, WHITE, False, False)],
      [("Python web service  •  PostgreSQL  •  In-cluster build  •  Nexus registry", 14, GREY, False, False)]])
chip(s, 0.9, 3.55, 2.2, 0.55, "OpenShift", BLUE)
chip(s, 3.25, 3.55, 2.2, 0.55, "PostgreSQL", GREEN)
chip(s, 5.6, 3.55, 2.2, 0.55, "Python (stdlib)", PURPLE)
chip(s, 7.95, 3.55, 2.2, 0.55, "Nexus", ORANGE)

# ===========================================================================
# 2. AGENDA
# ===========================================================================
s = slide()
title_bar(s, "Agenda", "What this deck covers")
bullets(s, [
    "Objective – what we built and why",
    "High-level architecture",
    "Application code walkthrough (app.py)",
    "Database & configuration model",
    "Containerization (Dockerfile)",
    "Build & deploy pipeline (in-cluster build → Nexus → deploy)",
    "Cluster constraints & key design decisions",
    "Nexus registry: lessons learned",
    "Endpoints, source control & next steps",
], y=1.5, gap=12, size=18)

# ===========================================================================
# 3. OBJECTIVE
# ===========================================================================
s = slide()
title_bar(s, "Objective", "Goal of the exercise")
bullets(s, [
    "Deploy a real web application as a microservice on the OpenShift cluster.",
    "The app must talk to a database and return results.",
    "Database connection details must be configurable (no rebuild to change them).",
    "Work within a locked-down enterprise cluster:",
    ("No integrated OpenShift image registry", 1),
    ("Pods cannot reach public PyPI", 1),
    ("App images come from an internal Nexus registry", 1),
    "Keep everything reproducible and under source control (GitHub).",
], y=1.5, gap=9)
chip(s, 9.7, 1.55, 3.0, 0.7, "Result: LIVE", GREEN, size=15,
     sub="2 web pods + PostgreSQL")

# ===========================================================================
# 4. ARCHITECTURE DIAGRAM
# ===========================================================================
s = slide()
title_bar(s, "High-Level Architecture", "Runtime request flow + supporting config")
# cluster boundary
box(s, 3.05, 1.5, 10.05, 5.7, fill=LGREY, line=GREY, line_w=1.0, round_=True)
text(s, 3.2, 1.55, 6, 0.35, [[("OpenShift project:  int-tks-demo", 12, GREY, True, True)]])

# user/browser
chip(s, 0.35, 3.3, 2.2, 0.9, "User / Browser", DGREY, sub="HTTPS")
# route
chip(s, 3.4, 3.3, 1.85, 0.9, "Route", BLUE, sub="edge TLS")
# service
chip(s, 5.5, 3.3, 1.7, 0.9, "Service", BLUE, sub="ClusterIP :80")
# web pods
box(s, 7.45, 2.7, 2.9, 2.15, fill=WHITE, line=PURPLE, line_w=1.5, round_=True)
text(s, 7.5, 2.78, 2.8, 0.3, [[("Web Deployment (x2)", 11, PURPLE, True, False)]], align=PP_ALIGN.CENTER)
chip(s, 7.65, 3.15, 2.5, 0.62, "web pod", PURPLE, size=11, sub="python3 app.py")
chip(s, 7.65, 3.95, 2.5, 0.62, "web pod", PURPLE, size=11, sub="psql client")
# postgres
box(s, 10.7, 2.7, 2.2, 2.15, fill=WHITE, line=GREEN, line_w=1.5, round_=True)
text(s, 10.72, 2.78, 2.15, 0.3, [[("PostgreSQL", 11, GREEN, True, False)]], align=PP_ALIGN.CENTER)
chip(s, 10.9, 3.25, 1.8, 1.2, "items table", GREEN, size=11, sub="appdb")
# config + secret
chip(s, 7.55, 5.25, 2.45, 0.7, "ConfigMap: db-config", ORANGE, size=11, sub="PGHOST / PGPORT / PGDATABASE")
chip(s, 10.25, 5.25, 2.6, 0.7, "Secret: db-credentials", ORANGE, size=11, sub="PGUSER / PGPASSWORD")
# nexus
chip(s, 3.35, 5.35, 3.4, 1.2, "Nexus Registry", ORANGE, size=13,
     sub="incetks2000:6009\nimage pulled by pods")

# arrows
arrow(s, 2.55, 3.75, 3.4, 3.75)
arrow(s, 5.25, 3.75, 5.5, 3.75)
arrow(s, 7.2, 3.75, 7.45, 3.75)
arrow(s, 10.35, 3.78, 10.7, 3.78)
arrow(s, 8.9, 5.25, 8.9, 4.85, color=ORANGE)   # config -> web
arrow(s, 11.0, 5.25, 9.3, 4.9, color=ORANGE)   # secret -> web
arrow(s, 5.05, 5.35, 8.5, 4.85, color=ORANGE)  # nexus -> web (pull)
text(s, 0.35, 4.25, 2.2, 0.3, [[("request", 10, GREY, False, True)]], align=PP_ALIGN.CENTER)

# ===========================================================================
# 5. COMPONENTS
# ===========================================================================
s = slide()
title_bar(s, "Components", "Kubernetes/OpenShift objects in the project")
rows = [
    ("Object", "Name", "Purpose", True),
    ("Deployment", "int-tks-demo-web", "Python web app, 2 replicas, image from Nexus", False),
    ("Deployment", "int-tks-demo-db", "Demo PostgreSQL 15 (ephemeral storage)", False),
    ("Service", "int-tks-demo-web / -db", "Stable in-cluster networking", False),
    ("Route", "int-tks-demo-web", "Public HTTPS endpoint (edge TLS)", False),
    ("ConfigMap", "db-config", "PGHOST, PGPORT, PGDATABASE", False),
    ("Secret", "db-credentials", "PGUSER, PGPASSWORD", False),
    ("Secret", "nexus-6009", "Push/pull credential for Nexus :6009", False),
    ("BuildConfig", "abhi-globe-demo", "In-cluster Docker build → Nexus", False),
]
y = 1.45
for c0, c1, c2, hdr in rows:
    fill = NAVY if hdr else (LGREY if (rows.index((c0, c1, c2, hdr)) % 2 == 0) else WHITE)
    box(s, 0.6, y, 3.0, 0.5, fill=fill, line=RGBColor(0xE2, 0xE8, 0xF0))
    box(s, 3.6, y, 3.7, 0.5, fill=fill, line=RGBColor(0xE2, 0xE8, 0xF0))
    box(s, 7.3, y, 5.4, 0.5, fill=fill, line=RGBColor(0xE2, 0xE8, 0xF0))
    fg = WHITE if hdr else DGREY
    text(s, 0.7, y, 2.9, 0.5, [[(c0, 12, fg, hdr, False)]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, 3.7, y, 3.6, 0.5, [[(c1, 12, fg, hdr, False)]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, 7.4, y, 5.3, 0.5, [[(c2, 12, fg, hdr, False)]], anchor=MSO_ANCHOR.MIDDLE)
    y += 0.5

# ===========================================================================
# 6. APPLICATION CODE
# ===========================================================================
s = slide()
title_bar(s, "Application Code — app.py", "Pure Python standard library, no third-party packages")
bullets(s, [
    "HTTP server: http.server.ThreadingHTTPServer (stdlib) on port 8080.",
    "DB access: shells out to the psql CLI via subprocess — no driver / pip needed.",
    "Reads connection info from PG* environment variables at runtime.",
    "Seeds an items table on startup (idempotent, with retry until DB is ready).",
    "Safe queries: user input escaped into SQL literals (no psql var injection).",
], y=1.45, gap=8, w=7.1)
# endpoints panel
box(s, 8.1, 1.5, 4.6, 5.3, fill=DARK, round_=True)
text(s, 8.35, 1.65, 4.2, 0.4, [[("Endpoints", 15, WHITE, True, False)]])
ep = [
    ("GET /", "HTML dashboard + table"),
    ("GET /api/items", "all rows as JSON"),
    ("GET /api/items?q=", "server-side filter"),
    ("GET /healthz", "SELECT 1 (probes)"),
]
yy = 2.2
for a, b in ep:
    text(s, 8.35, yy, 4.1, 0.4, [[(a, 13, RGBColor(0x7D,0xD3,0xFC), True, False)]])
    text(s, 8.35, yy + 0.34, 4.1, 0.4, [[(b, 11, LBLUE, False, True)]])
    yy += 0.92
text(s, 8.35, 6.05, 4.1, 0.6, [[("stdlib only → runs on any Python image, even offline", 11, GREEN, False, True)]])

# ===========================================================================
# 7. DATABASE & CONFIG
# ===========================================================================
s = slide()
title_bar(s, "Database & Configuration", "Connection details are fully externalized")
bullets(s, [
    "App reads only standard PG* env vars — never hard-coded.",
    "ConfigMap db-config → PGHOST, PGPORT, PGDATABASE.",
    "Secret db-credentials → PGUSER, PGPASSWORD.",
    "Injected into the container via envFrom (configMapRef + secretRef).",
    "Point the app at ANY PostgreSQL with no code or image change:",
], y=1.45, gap=9, w=7.0)
box(s, 0.7, 5.0, 7.0, 1.7, fill=DARK, round_=True)
text(s, 0.95, 5.15, 6.6, 1.5,
     [[("oc edit configmap db-config", 13, RGBColor(0x7D,0xD3,0xFC), False, False)],
      [("oc edit secret db-credentials", 13, RGBColor(0x7D,0xD3,0xFC), False, False)],
      [("oc rollout restart deployment/int-tks-demo-web", 13, RGBColor(0x86,0xEF,0xAC), False, False)]])
# right diagram
chip(s, 8.3, 1.8, 4.3, 0.85, "ConfigMap: db-config", ORANGE, sub="host • port • database")
chip(s, 8.3, 2.95, 4.3, 0.85, "Secret: db-credentials", ORANGE, sub="user • password")
chip(s, 8.3, 4.4, 4.3, 1.0, "Web container", PURPLE, sub="envFrom → PG* variables")
arrow(s, 10.45, 2.65, 10.45, 4.4, color=ORANGE)
arrow(s, 10.45, 3.8, 10.45, 4.4, color=ORANGE)

# ===========================================================================
# 8. CONTAINERIZATION
# ===========================================================================
s = slide()
title_bar(s, "Containerization — Dockerfile", "Base image chosen to avoid extra dependencies")
bullets(s, [
    "Base: registry.redhat.io/rhel9/postgresql-15.",
    "Why this base? It already ships BOTH python3 and the psql client.",
    "No pip install required → works even though pods can't reach PyPI.",
    "Build just copies app.py in and sets the start command.",
], y=1.45, gap=9, w=7.0)
box(s, 0.7, 4.4, 11.9, 2.3, fill=DARK, round_=True)
text(s, 0.95, 4.55, 11.5, 2.1,
     [[("# db-app/Dockerfile", 13, GREY, False, True)],
      [("FROM registry.redhat.io/rhel9/postgresql-15", 14, RGBColor(0x7D,0xD3,0xFC), False, False)],
      [("COPY app.py /app/app.py", 14, WHITE, False, False)],
      [("EXPOSE 8080", 14, WHITE, False, False)],
      [('CMD ["python3", "/app/app.py"]', 14, RGBColor(0x86,0xEF,0xAC), False, False)]])

# ===========================================================================
# 9. BUILD & DEPLOY PIPELINE
# ===========================================================================
s = slide()
title_bar(s, "Build & Deploy Pipeline", "From local source to running pods — no local Docker")
steps = [
    ("1", "Local source", "app.py + Dockerfile", DGREY),
    ("2", "oc binary build", "Docker strategy\nin-cluster build nodes", BLUE),
    ("3", "Nexus registry", "push image\nincetks2000:6009", ORANGE),
    ("4", "Deploy", "oc set image\n+ pull secret", PURPLE),
    ("5", "Pods running", "2 replicas\nserving DB results", GREEN),
]
x = 0.55
for num, t, sub, col in steps:
    chip(s, x, 2.6, 2.25, 1.7, t, col, size=14, sub="\n" + sub)
    box(s, x + 0.0, 2.25, 0.55, 0.55, fill=col, round_=True)
    text(s, x, 2.27, 0.55, 0.5, [[(num, 16, WHITE, True, False)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    if num != "5":
        arrow(s, x + 2.3, 3.45, x + 2.5, 3.45, color=GREY, w=2.5)
    x += 2.5
bullets(s, [
    "Build runs on cluster build nodes (binary input uploaded with --from-dir).",
    "Image pushed to a hosted Nexus repo; pods pull it back to run.",
    "Iterate: oc start-build … --follow  then  oc rollout restart.",
], y=4.7, gap=9)

# ===========================================================================
# 10. CONSTRAINTS & DECISIONS
# ===========================================================================
s = slide()
title_bar(s, "Cluster Constraints → Design Decisions", "Why the solution looks the way it does")
pairs = [
    ("No integrated OpenShift registry", "Push images to the internal Nexus registry instead"),
    ("Pods can't reach public PyPI", "Use Python stdlib only; talk to DB via bundled psql"),
    ("Need both python3 + psql in one image", "Base the image on rhel9/postgresql-15"),
    ("DB details must be changeable", "Externalize via ConfigMap + Secret (PG* env vars)"),
    ("No local Docker/Podman on workstation", "Build inside the cluster (oc binary build)"),
]
y = 1.55
box(s, 0.6, y, 5.7, 0.5, fill=NAVY); text(s, 0.7, y, 5.6, 0.5, [[("Constraint", 13, WHITE, True, False)]], anchor=MSO_ANCHOR.MIDDLE)
box(s, 6.5, y, 6.2, 0.5, fill=BLUE); text(s, 6.6, y, 6.1, 0.5, [[("Decision", 13, WHITE, True, False)]], anchor=MSO_ANCHOR.MIDDLE)
y += 0.5
for i, (c, d) in enumerate(pairs):
    fill = LGREY if i % 2 == 0 else WHITE
    box(s, 0.6, y, 5.7, 0.92, fill=fill, line=RGBColor(0xE2,0xE8,0xF0))
    box(s, 6.5, y, 6.2, 0.92, fill=fill, line=RGBColor(0xE2,0xE8,0xF0))
    text(s, 0.75, y, 5.5, 0.92, [[(c, 13, DGREY, False, False)]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, 6.65, y, 6.0, 0.92, [[(d, 13, GREEN, False, False)]], anchor=MSO_ANCHOR.MIDDLE)
    y += 0.92

# ===========================================================================
# 11. NEXUS LESSONS
# ===========================================================================
s = slide()
title_bar(s, "Nexus Registry — Lessons Learned", "Two gotchas that blocked the first push attempts")
box(s, 0.6, 1.5, 6.0, 5.3, fill=LGREY, line=GREY, round_=True)
text(s, 0.8, 1.62, 5.6, 0.5, [[("1 · Group vs Hosted repos", 16, NAVY, True, False)]])
bullets(s, [
    "Port :5024 is a group repo (read-only aggregate).",
    "Push was denied – you cannot push to a group.",
    "Must push to a hosted repo with writePolicy=ALLOW.",
    "Used tks-ci-docker → port :6009.",
], x=0.85, y=2.15, w=5.5, gap=8, size=14)
box(s, 6.9, 1.5, 5.8, 5.3, fill=LGREY, line=GREY, round_=True)
text(s, 7.1, 1.62, 5.4, 0.5, [[("2 · Credentials are keyed by host:port", 16, NAVY, True, False)]])
bullets(s, [
    "Docker creds match on host AND port.",
    "Original secret only had an entry for :5024.",
    "Pushing to :6009 → fell back to anonymous → 401.",
    "Fix: created nexus-6009 secret (same admin creds, keyed to :6009).",
    "Push then succeeded; pods pull from the same hosted port.",
], x=7.15, y=2.15, w=5.4, gap=8, size=14)

# ===========================================================================
# 12. ENDPOINTS / SOURCE / NEXT
# ===========================================================================
s = slide()
title_bar(s, "Access, Source Control & Next Steps", "Where it lives and what could come next")
text(s, 0.7, 1.5, 12, 0.4, [[("Live endpoint", 15, NAVY, True, False)]])
box(s, 0.7, 1.9, 12, 0.7, fill=DARK, round_=True)
text(s, 0.95, 1.9, 11.6, 0.7,
     [[("https://int-tks-demo-web-int-tks-demo.apps.indelocptks408.ocpd.corp.amdocs.com", 13, RGBColor(0x7D,0xD3,0xFC), False, False)]],
     anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.7, 2.75, 12, 0.4, [[("Source control", 15, NAVY, True, False)]])
text(s, 0.7, 3.1, 12, 0.5, [[("GitHub: github.com/doxabhianand-maker/abhi_globe_demo  (private) — app code, Dockerfiles, manifests, README", 13, DGREY, False, False)]])
text(s, 0.7, 3.75, 12, 0.4, [[("Image", 15, NAVY, True, False)]])
text(s, 0.7, 4.1, 12, 0.5, [[("incetks2000.corp.amdocs.com:6009/int-tks-demo/abhi-globe-demo:1.0", 13, DGREY, False, False)]])
text(s, 0.7, 4.8, 12, 0.4, [[("Next steps", 15, NAVY, True, False)]])
bullets(s, [
    "Use a dedicated Nexus account/repo + versioned image tags (avoid shared admin & :1.0).",
    "Add persistent storage (PVC) for PostgreSQL instead of ephemeral emptyDir.",
    "Add write endpoints and automated tests; wire an internal CI pipeline.",
], y=5.15, gap=8, size=14)

# ---- footers ---------------------------------------------------------------
for idx, sl in enumerate(prs.slides):
    if idx == 0:
        continue
    text(sl, 11.7, 7.05, 1.5, 0.3, [[("%d" % (idx + 1), 10, GREY, False, False)]], align=PP_ALIGN.RIGHT)
    text(sl, 0.6, 7.05, 6, 0.3, [[("int-tks-demo · architecture overview", 9, GREY, False, True)]])

out = r"c:\Users\abanand\Downloads\outlook_mcp_server_v4\microservice-demo\int-tks-demo-architecture.pptx"
prs.save(out)
print("SAVED:", out)
print("slides:", len(prs.slides._sldIdLst))

"""Build the whole site in docs/. Python stdlib only.
  python tools/build.py --repo "C:/path/to/2027 Commission Lab"
--repo   repo whose skills feed our own maps (registry entries with "kind": "visual")
--visual path to the /visual skill's visual.py (default: REPO/.claude/skills/visual/scripts/visual.py)
Without --repo our own maps are not rebuilt; only their nav bar is refreshed.
Every page in docs/_shared/maps.json gets a nav link and a home-page card. Each map page
shows the date of its last change (see last_change)."""
import argparse, base64, datetime, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SH = DOCS / "_shared"
REG = json.loads((SH / "maps.json").read_text(encoding="utf-8"))


def run(*args):
    print(">", " ".join(str(a) for a in args))
    subprocess.run([sys.executable, *map(str, args)], check=True)


def uri(rel):
    raw = (DOCS / rel).read_bytes()
    return "data:image/png;base64," + base64.b64encode(raw).decode()


# Same nav markup as build_skillmap.py makes for the category pages.
SKILL_ICON = '<svg class="ni" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="6" r="2.2"/><circle cx="18" cy="6" r="2.2"/><circle cx="12" cy="18" r="2.2"/><path d="M8 7l3 9M16 7l-3 9M8.2 6h7.6"/></svg>'


def nav(current, up="../"):
    def item(r):
        ic = '<img class="ni nimg" alt="" src="%s">' % uri(r["logo"]) if r.get("logo") else SKILL_ICON
        lab = r["short"] + ('<span class="hide-s"> map</span>' if r["label"].endswith(" map") and r["label"] != r["short"] else "")
        cur = ' aria-current="page"' if r["id"] == current else ""
        return '<a class="lk" href="../%s"%s>%s<span class="nl">%s</span></a>' % (r["path"], cur, ic, lab)
    t = (SH / "sitenav.html").read_text(encoding="utf-8").replace("%%MAPNAV%%", "\n  ".join(item(r) for r in REG if r.get("nav")))
    return t.replace('href="../', 'href="' + up)


# The skill map page has its own CSS, so the nav rules from shell.css are scoped to #cjmnav
# and mapped onto the page's own colour tokens.
NAV_CSS = """#cjmnav{--fg:var(--text);--bg2:var(--panel-2);border-bottom:1px solid var(--border);background:var(--bg);font:15px/1.5 var(--sans)}
#cjmnav .in{max-width:1440px;margin:0 auto;padding:12px 16px;display:flex;align-items:center;gap:12px}
#cjmnav a{text-decoration:none}
#cjmnav .logo{display:inline-flex;align-items:center;gap:8px;font-weight:700;color:var(--fg)}
#cjmnav .logo svg{width:24px;height:24px;display:block}
#cjmnav .sp{flex:1}
#cjmnav .lk{font-size:14px;color:var(--fg);display:inline-flex;align-items:center;gap:6px;padding:6px 8px;border-radius:6px}
#cjmnav .lk:hover{background:var(--bg2)}
#cjmnav .lk[aria-current=page]{color:var(--accent);font-weight:600;text-decoration:underline;text-underline-offset:6px}
#cjmnav .ni{width:16px;height:16px;flex:none;display:block}#cjmnav .nimg{border-radius:4px}
@media (max-width:640px){#cjmnav .nl{display:none}#cjmnav .in{gap:4px}#cjmnav .lk{padding:6px}}
body.map-mode{display:flex;flex-direction:column}body.map-mode .mapapp{flex:1 1 auto;min-height:0;height:auto;width:100%}"""


def add_nav_to_visual(page, current):
    html = page.read_text(encoding="utf-8")
    html = re.sub(r'<style id="cjmnav-css">.*?</style>', "", html, flags=re.S)
    html = re.sub(r'<div id="cjmnav">.*?</div><!--/cjmnav-->', "", html, flags=re.S)
    bar = nav(current)
    bar = re.sub(r'\s*<button class="btn" id="sbtt".*?</button>', "", bar, flags=re.S)  # the map has its own theme button
    bar = bar.replace('<header class="top wide">', '<header>')
    date = last_change(page.parent / "map.json")
    css = NAV_CSS + '\n.mbrand::after{content:"Updated %s";font:600 11px var(--mono);color:var(--muted);border:1px solid var(--border);border-radius:999px;padding:1px 7px;margin-left:8px;white-space:nowrap}' % date
    html = html.replace("</head>", '<style id="cjmnav-css">' + css + "</style></head>", 1)
    html = re.sub(r"(<body[^>]*>)", lambda m: m[1] + '\n<div id="cjmnav">' + bar + "</div><!--/cjmnav-->", html, count=1)
    page.write_text(html, encoding="utf-8")


def last_change(data):
    """Date of the last commit that changed the map's data file; today if it has changes not yet committed."""
    rel = data.relative_to(ROOT).as_posix()
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    if git("status", "--porcelain", "--", rel):
        return datetime.date.today().isoformat()
    return git("log", "-1", "--format=%cs", "--", rel) or datetime.date.today().isoformat()


def build_visual_map(m, repo, visual):
    """Our own map: REPO/<skills> -> visual.py skeleton -> the map's enrich.py -> rendered page."""
    out = DOCS / m["dir"]
    enrich = ROOT / m["enrich"]
    skel = out / "skeleton.json"
    run(visual, "skillmap", repo / m["skills"], "--out", skel)
    run(enrich, repo, skel, out / "map.json")
    skel.unlink()
    page = out / "index.html"
    run(visual, "render", "--map", out / "map.json", "--out", page, "--no-open", "--no-optimize", "--no-check")
    run(enrich, "paint", page)
    add_nav_to_visual(page, m["id"])


def drop_offsite_compare(m):
    """The copied build_skillmap.py links compare members of packs with a page (impeccable) to
    ../<pack>/. Drop members whose pack page is not on this site, and the 'best' cases they win."""
    page = DOCS / m["dir"] / "index.html"
    html = page.read_text(encoding="utf-8")
    hit = re.search(r"window\.SMCOMPARE=(.*?);\n", html)
    if not hit:
        return
    cmp = json.loads(hit[1])
    site = {r["id"] for r in REG}
    gone = {k for k, v in cmp["packs"].items() if v.get("path") and k not in site}
    for groups in cmp["groups"].values():
        for g in groups:
            g["members"] = [x for x in g["members"] if x["pack"] not in gone]
            for r in g.get("rows", []):
                for key in ("values", "details", "detail"):
                    for k in gone:
                        r.get(key, {}).pop(k, None)
            for k in gone:
                g.get("pick", {}).pop(k, None)
            best = g.get("best")
            if best:
                best["cases"] = [c for c in best.get("cases", []) if c["winner"] not in gone]
                if best.get("overall") in gone:
                    del g["best"]
    for k in gone:
        del cmp["packs"][k]
    new = "window.SMCOMPARE=" + json.dumps(cmp, ensure_ascii=False).replace("</", "<\\/") + ";\n"
    page.write_text(html[:hit.start()] + new + html[hit.end():], encoding="utf-8")


def add_date_to_category(m):
    page = DOCS / m["dir"] / "index.html"
    html = page.read_text(encoding="utf-8")
    pill = '<span class="vpill">'
    if html.count(pill) != 1:
        sys.exit(f"{page}: expected one version pill to put the date next to, found {html.count(pill)}")
    date = last_change(DOCS / m["dir"] / "map.json")
    page.write_text(html.replace(pill, '<span class="vpill">Updated ' + date + "</span>" + pill), encoding="utf-8")


LANDING = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CJM skill maps</title>
<style>
%%SHELLCSS%%
main{max-width:1040px;margin:0 auto;padding:28px 16px 48px}
h1{font-size:28px;margin:0 0 6px}.sub{color:var(--muted);margin:0 0 20px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px}
.pcard{display:block;border:1px solid var(--border);border-radius:10px;overflow:hidden;color:var(--fg)!important;text-decoration:none!important;background:var(--bg)}
.pcard:hover{border-color:var(--accent)}
.pcard img{display:block;width:100%;aspect-ratio:16/10;object-fit:cover;object-position:top left;border-bottom:1px solid var(--border);background:var(--bg2)}
.pcard .b{padding:12px 14px}.pcard h3{margin:0 0 4px;font-size:16px}.pcard p{margin:0 0 8px;color:var(--muted);font-size:14px}.pcard .go{color:var(--accent);font-size:14px}
</style></head><body>
%%NAV%%
<main>
<h1>Skill maps</h1>
<p class="sub">How the skills in the 2027_CL repo fit together, next to the Matt Pocock and pstack skill packs.</p>
<div class="cards">
    <!-- explore:start (generated from _shared/maps.json by _shared/sync_explore.py; do not edit by hand) -->
    <!-- explore:end -->
</div>
</main>
<script>
%%THEMEJS%%
</script></body></html>
"""


def build_landing():
    shell_js = (SH / "shell.js").read_text(encoding="utf-8")
    theme = "(function(){var root=document.documentElement;\n" + "\n".join(l for l in shell_js.splitlines() if "sb-theme" in l) + "\n})();"
    t = LANDING.replace("%%SHELLCSS%%", (SH / "shell.css").read_text(encoding="utf-8")).replace("%%NAV%%", nav(None, up="./")).replace("%%THEMEJS%%", theme)
    (DOCS / "index.html").write_text(t, encoding="utf-8")
    run(SH / "sync_explore.py")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", type=Path)
    ap.add_argument("--visual", type=Path)
    a = ap.parse_args()
    build_landing()
    for m in REG:
        if m["kind"] == "visual":
            if a.repo:
                build_visual_map(m, a.repo, a.visual or a.repo / ".claude/skills/visual/scripts/visual.py")
            else:  # keep the page, but refresh its nav so a newly added page gets a link
                print(f"{m['id']}: no --repo given, so only its nav is refreshed")
                add_nav_to_visual(DOCS / m["dir"] / "index.html", m["id"])
        elif m["kind"] == "map":
            run(SH / "build_skillmap.py", m["dir"])
            drop_offsite_compare(m)
            add_date_to_category(m)


if __name__ == "__main__":
    main()

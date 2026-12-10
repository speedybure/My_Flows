"""List skills that exist at a source but are missing from a page's data. Python stdlib only.
  python tools/check.py --repo "C:/path/to/2027 Commission Lab"
Exit 1: a skill is missing from a page. Exit 2: nothing missing, but a source was SKIPPED
(not reachable, or no --repo for our own maps). Exit 0: every source checked, nothing missing.
Our own maps are the docs/_shared/maps.json entries with "kind": "visual" and a "skills" folder."""
import argparse, json, sys, urllib.request
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
POCOCK = "https://raw.githubusercontent.com/mattpocock/skills/main/.claude-plugin/plugin.json"
PSTACK = "https://api.github.com/repos/cursor/plugins/contents/pstack/skills"


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "skill-map-check", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def local_skills(d):
    if not d.is_dir():
        raise OSError(f"{d} is not a folder")
    return {p.parent.name for p in d.glob("*/SKILL.md")}


def page_ids(page):
    d = json.loads((DOCS / page / "map.json").read_text(encoding="utf-8"))
    return {n["id"] for n in d["nodes"]} if "nodes" in d else set(d["skills"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", type=Path, help="repo whose .claude/skills feed the skill map")
    a = ap.parse_args()
    reg = json.loads((DOCS / "_shared" / "maps.json").read_text(encoding="utf-8"))
    sources = [(m["id"], "REPO/" + m["skills"], (lambda m=m: local_skills(a.repo / m["skills"])) if a.repo else None)
               for m in reg if m["kind"] == "visual" and m.get("skills")]
    sources += [
        ("mattpocock", "mattpocock/skills plugin.json", lambda: {s.rstrip("/").rsplit("/", 1)[-1] for s in get_json(POCOCK)["skills"]}),
        ("pstack", "cursor/plugins pstack/skills", lambda: {e["name"] for e in get_json(PSTACK) if e["type"] == "dir"}),
    ]
    missing_any = skipped = False
    for page, label, load in sources:
        if load is None:
            print(f"SKIPPED {page}: no --repo given, so {label} was not checked")
            skipped = True
            continue
        try:
            have = load()
        except Exception as e:
            print(f"SKIPPED {page}: could not read {label}: {e}")
            skipped = True
            continue
        missing = sorted(have - page_ids(page))
        if missing:
            missing_any = True
            print(f"MISSING from docs/{page}/map.json ({len(missing)} of {len(have)} in {label}):")
            for s in missing:
                print("  -", s)
        else:
            print(f"OK {page}: all {len(have)} skills in {label} are on the page")
    sys.exit(1 if missing_any else 2 if skipped else 0)


if __name__ == "__main__":
    main()

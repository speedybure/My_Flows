"""Shape the visual.py skeleton into the 2027_CL skill map.
  python enrich.py REPO skeleton.json out.json -> map model for `visual.py render --map`
      REPO is the repo whose .claude/skills the skeleton was made from
  Run by tools/build.py; see docs/_shared/maps.json for which map uses this file.
  python enrich.py paint page.html          -> colour each skill card by its stage
The flow comes from AGENTS.md "Flow" and .claude/skills/ask-matt/SKILL.md. No authors: many skills carry local edits."""
import json, re, sys
from pathlib import Path

# Stage colours. On-ramps take the colour of the stage they join.
STAGES = {
    "#0969da": ["reframe", "grill-with-docs", "prototype"],                 # 1 Shape the idea: blue
    "#1a7f37": ["to-spec", "check-premise", "to-tickets", "wayfinder"],     # 2 Plan: green
    "#6e7781": ["implement", "implement-spec", "triage", "bughunter", "diagnosing-bugs"],  # 3 Build: grey
    "#b5470f": ["code-review", "verify"],                                   # 4 Check: dark burnt orange
    "#d4a72c": ["retrocorrect"],                                            # 5 Learn: yellow
}

if sys.argv[1] == "paint":
    page = Path(sys.argv[2])
    css = "".join(f'.node[data-id="{i}"]{{--k-public:{c};--k-public-f:color-mix(in srgb,{c} 14%,var(--panel))}}'
                  for c, ids in STAGES.items() for i in ids)
    html = re.sub(r"<style id=\"stage-colours\">.*?</style>", "", page.read_text(encoding="utf-8"), flags=re.S)
    page.write_text(html.replace("</head>", f'<style id="stage-colours">{css}</style></head>', 1), encoding="utf-8")
    sys.exit()

repo = Path(sys.argv[1])
d = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
nodes = {n["id"]: n for n in d["nodes"]}

# what / when from each SKILL.md description; how = first body paragraph
for n in d["nodes"]:
    src = n.get("source")
    if not src:
        continue
    text = (repo / src).read_text(encoding="utf-8")
    m = re.search(r"^description:\s*(.*?)\n(?=\S+:|---)", text, re.S | re.M)
    desc = " ".join(m[1].split()).strip("\"'") if m else ""
    w = re.search(r"\b(Use (?:it |this )?(?:when|before|after|for|at)\b.*)$", desc)
    n["what"] = (desc[: w.start()].strip() if w else desc) or n.get("what", "")
    n["when"] = w[1] if w else n.get("when", "")
    body = text.split("---", 2)[-1]
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip() and not p.lstrip().startswith(("#", "```", "|"))]
    n["how"] = paras[0] if paras else n.get("how", "")
    del n["source"]  # no source links on the page

verify = {"id": "verify", "label": "verify", "kind": "step", "change": "planned",
          "what": "Run the change for real and look at the result. Say VERIFIED, NOT VERIFIED or INCONCLUSIVE.",
          "when": "After code-review passes. Done by hand for now; a verify skill is planned in BUILD-IDEAS.md.",
          "how": "When the change alters an output, run the old and the new code with the same command and data, and compare the raw outputs. Save that command as a script in the change."}
flow = ["reframe", "grill-with-docs", "prototype", "to-spec", "check-premise", "to-tickets",
        "implement", "implement-spec", "code-review", "verify", "retrocorrect",
        "triage", "diagnosing-bugs", "bughunter", "wayfinder"]
gone = [i for i in flow if i not in nodes and i != "verify"]
if gone:
    sys.exit(f"main flow names skills that are not in the repo any more: {', '.join(gone)}. Fix `flow` in {__file__}")
E = lambda f, t, l, w="": {"from": f, "to": t, "label": l, "when": w}
edges = [
    E("reframe", "grill-with-docs", "goal named", "when you could not name the goal"),
    E("grill-with-docs", "prototype", "needs a runnable answer", "out and back through /thehandoff"),
    E("grill-with-docs", "to-spec", "multi-session build"),
    E("grill-with-docs", "implement", "fits one session"),
    E("to-spec", "check-premise", "touches a paid figure"),
    E("to-spec", "to-tickets", "no paid figure"),
    E("check-premise", "to-tickets", "premise holds"),
    E("to-tickets", "implement", "one ticket at a time", "a loop: /clear between tickets"),
    E("to-tickets", "implement-spec", "whole spec at once", "a graph: parallel implementers, one integration branch"),
    E("implement", "code-review", "per ticket"),
    E("implement-spec", "code-review", "one review"),
    E("code-review", "verify", "review passed"),
    E("verify", "retrocorrect", "run checked"),
    E("triage", "implement", "agent-ready issue"),
    E("bughunter", "diagnosing-bugs", "confirmed bug"),
    E("diagnosing-bugs", "retrocorrect", "after the fix"),
    E("wayfinder", "to-spec", "map cleared"),
]
for v in d["views"]:
    if v["parent"] is None:
        v.update(id="all-skills", parent="main-flow", title="All skills", caption="Every skill in .claude/skills and what it calls.")
    else:
        v["parent"] = "main-flow"
root = {"id": "main-flow", "parent": None, "title": "Main flow: idea to ship",
        "caption": "Blue: shape the idea. Green: plan. Grey: build. Orange: check. Yellow: learn. Bugs, issues and huge efforts join from below.",
        "nodeIds": flow, "nodes": [verify], "edges": edges,
        "layout": {"reframe": [0, 0], "grill-with-docs": [1, 0], "prototype": [2, 1], "to-spec": [3, 0], "check-premise": [4, 0],
                   "to-tickets": [5, 0], "implement": [6, 0], "implement-spec": [6, 1], "code-review": [7, 0], "verify": [8, 0],
                   "retrocorrect": [9, 0], "wayfinder": [2, 2], "triage": [5, 2], "bughunter": [7, 2], "diagnosing-bugs": [8, 2]},
        "nodeOverrides": {i: {"emphasis": True} for i in ["grill-with-docs", "to-spec", "to-tickets", "implement", "code-review", "retrocorrect"]}}
d.update(title="2027_CL skill map", root="main-flow",
         subtitle="The skills in this repo and the main flow that joins them. Click a skill for details; double-click a stacked skill to open what it calls.")
d["views"].insert(0, root)
d.setdefault("meta", {})["project"] = repo.name  # page header shows the source repo, not the folder the build ran in
Path(sys.argv[3]).write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
print(len(d["nodes"]), "nodes,", len(d["views"]), "views")

# My_Flows

Skill maps, published at https://speedybure.github.io/My_Flows/

- **Skill map**: the skills in the 2027_CL repo and the main flow that joins them.
- **Matt Pocock map** and **pstack map**: category pages copied from
  [super-board](https://github.com/EricTechPro/super-board) (MIT, see `THIRD_PARTY_NOTICES.md`).

The site is the `docs/` folder. Python 3 stdlib only.

## Rebuild

```
python tools/build.py --repo "C:/path/to/2027 Commission Lab"
```

This rebuilds all pages. Our own maps come from `REPO/.claude/skills`, rendered by the
`/visual` skill in that repo (`--visual PATH` to use another copy of `visual.py`). Without
`--repo`, our own maps are not rebuilt; only their nav bar is refreshed.

Each page shows "Updated YYYY-MM-DD": the date of the last commit that changed its `map.json`
(today, if that file has changes not yet committed). Old versions stay in git history.

The Matt Pocock and pstack pages come from `docs/mattpocock/map.json` and
`docs/pstack/map.json`. Edit those files to add a skill, then rebuild.

The pstack data was refreshed from upstream on 2026-12-10: cursor/plugins 5d58281 (pstack
0.15.51) and the pstack-claude port 57e5f8d (0.9.185). The Matt Pocock data is still
super-board's copy.

## Add one of our own maps

1. Make `tools/maps/<id>/enrich.py`. Copy `tools/maps/skill-map/enrich.py` and change its flow,
   layout and stage colours. It takes `REPO skeleton.json out.json` and `paint page.html`.
2. Add an entry to `docs/_shared/maps.json` with `"kind": "visual"`, `"dir": "<id>"`,
   `"path": "<id>/"`, `"skills": ".claude/skills"`, `"enrich": "tools/maps/<id>/enrich.py"`,
   `"nav": true`, a label, a blurb and a thumb (`assets/<id>.png`, a screenshot of the page).
3. Run the build. The new map gets its own link in the top bar and a card on the home page.

The card pictures on the home page are `docs/assets/*.png`. They are screenshots of the pages.

## Check for missing skills

```
python tools/check.py --repo "C:/path/to/2027 Commission Lab"
```

It lists each skill that is in a source but not on its page:

- Our own maps (`"kind": "visual"`): folders in `REPO/<skills>`.
- Matt Pocock map: the `skills` list in mattpocock/skills `.claude-plugin/plugin.json`.
- pstack map: folders in cursor/plugins `pstack/skills`.

Exit 1: a skill is missing. Exit 2: nothing missing, but a source was `SKIPPED` (not
reachable, or no `--repo`). Exit 0: all sources checked, nothing missing.

## View locally

```
python -m http.server 8000 --directory docs
```

Then open http://localhost:8000/

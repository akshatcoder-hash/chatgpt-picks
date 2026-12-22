"""Rebuild the report pages from answers/<slug>/<n>.json.

Each answer file is {"text": "...", "sources": [{"label": "...", "url": "..."}]}.
Swap in the Manicule run by replacing those files and the "asked" line below, then: python3 build.py
"""
import json, pathlib, re
ROOT = pathlib.Path(__file__).parent
CFG = json.loads((ROOT / "report.json").read_text())

def esc(s):
    s = re.sub(r"([\\`*_{}<>\[\]#|$~])", r"\\\1", s)
    return re.sub(r"(?m)^(\s*)([-+=])", r"\1\\\2", s)

def named(name, text):
    return re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text)

def load(slug):
    files = sorted((ROOT / "answers" / slug).glob("*.json"), key=lambda p: int(p.stem))
    return [json.loads(f.read_text()) for f in files]

rows = []
for c in CFG["companies"]:
    ans = load(c["slug"])
    n = len(ans)
    hits = sum(bool(named(c["name"], a["text"])) for a in ans)
    counts = {r: sum(bool(named(r, a["text"])) for a in ans) for r in c["others"]}
    order = sorted(counts, key=lambda r: -counts[r])
    firsts = [min((r for r in [c["name"], *c["others"]] if named(r, a["text"])), key=lambda r: named(r, a["text"]).start()) for a in ans]
    top = max(set(firsts), key=firsts.count)
    rows.append((c, n, hits, top, firsts.count(top)))
    out = ["---", f'title: "{c["name"]}"', f'description: "Named in {hits} of {n} ChatGPT answers to: {c["question"]}"', "---", "",
           f'**Question:** {c["question"]}', "", f'{c["name"]} was named in **{hits} of {n}** answers. {top} was named first in {firsts.count(top)}.', "",
           "| Named | Answers |", "| --- | --- |", f'| {c["name"]} | {hits} of {n} |',
           *[f"| {r} | {counts[r]} of {n} |" for r in order], "", "## Every answer", "", "<AccordionGroup>"]
    for i, a in enumerate(ans, 1):
        seen = sorted((r for r in c["others"] + [c["name"]] if named(r, a["text"])), key=lambda r: named(r, a["text"]).start())
        out += [f'<Accordion title="Answer {i}: {", ".join(seen[:4])}">', "", esc(a["text"].strip()), ""]
        if a.get("sources"):
            out += ["**Pages it cited**", ""] + [f'- [{esc(s["label"] or s["url"])}]({s["url"].replace("(", "%28").replace(")", "%29")})' for s in a["sources"]] + [""]
        out += ["</Accordion>"]
    out += ["</AccordionGroup>", ""]
    (ROOT / "docs" / f'{c["slug"]}.mdx').write_text("\n".join(out))

home = ["---", 'title: "What ChatGPT tells founders to buy"', 'description: "The same buying question, asked 13 times, for four companies it never named."', "---", "",
        f'Four companies on [YC\'s 2026 top companies list](https://www.ycombinator.com/top-companies) never came up when ChatGPT was asked what to buy in their category.', "",
        "| Company | Question | Named | Named first most often |", "| --- | --- | --- | --- |",
        *[f'| [{c["name"]}](/{c["slug"]}) | {c["question"]} | {h} of {n} | {t} ({k} of {n}) |' for c, n, h, t, k in rows], "",
        "## How this was done", "", *[l + "\n" for l in CFG["method"]],
        "## Check your own", "", CFG["contact"], ""]
(ROOT / "docs" / "index.mdx").write_text("\n".join(home))
al = ["---", 'title: "All 32 companies"', 'description: "How often ChatGPT named each company checked."', "---", "",
      f'Each question ran {CFG["all_runs"]} times, so treat these as a first look. The four companies at zero were then asked about 13 times.', "",
      "| Company | Question | Named |", "| --- | --- | --- |", *[f"| {a} | {q} | {h} of {n} |" for a, q, h, n in CFG["all"]], ""]
(ROOT / "docs" / "all.mdx").write_text("\n".join(al))
(ROOT / "docs" / "docs.json").write_text(json.dumps({"name": "ChatGPT picks", "description": home[2][14:-1], "colors": {"primary": "#0F766E"},
    "navigation": {"groups": [{"group": "Report", "pages": ["index", "all"]}, {"group": "Every answer", "pages": [c["slug"] for c in CFG["companies"]]}]}}, indent=2) + "\n")
for c, n, h, t, k in rows: print(c["name"], f"{h}/{n}", "first:", t, f"{k}/{n}")

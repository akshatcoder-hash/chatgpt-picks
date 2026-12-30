"""Builds the "Best of 2026" pages from 2026/answers/<slug>/<n>.json and 2026/picks.json.

picks.json: [{"slug", "what", "question", "picks": ["Cursor", "Cursor", null, ...]}], one pick per answer in order.
Run after build.py: python3 build.py && python3 build2026.py
"""
import collections, json, pathlib, re
ROOT = pathlib.Path(__file__).parent
SURE = 4

def esc(s):
    s = re.sub(r"([\\`*_{}<>\[\]#|$~])", r"\\\1", s)
    return re.sub(r"(?m)^(\s*)([-+=])", r"\1\\\2", s)

def result(c):
    name, n = (collections.Counter(p for p in c["picks"] if p).most_common(1) or [(None, 0)])[0]
    return name, n

cats = json.loads((ROOT / "2026" / "picks.json").read_text())
runs = len(cats[0]["picks"]); assert all(len(c["picks"]) == runs for c in cats)
won = sorted((c for c in cats if result(c)[1] >= SURE), key=lambda c: -result(c)[1]); split = [c for c in cats if result(c)[1] < SURE]
out = ROOT / "docs" / "2026"; out.mkdir(exist_ok=True)

def others(c):
    top = result(c)[0]; rest = collections.Counter(p for p in c["picks"] if p and p != top).most_common()
    return ", ".join(f"{p} ({k})" for p, k in rest) or "none"

home = ["---", 'title: "Best of 2026, according to ChatGPT"', f'description: "{len(cats)} software categories, each asked {runs} times. {len(won)} had a clear winner."', "---", "",
        f"ChatGPT was asked for the best of 2026 in {len(cats)} software categories, {runs} times each. It gave the same answer at least {SURE} times in {len(won)} of them.", "",
        "## Clear winners", "", "| Category | ChatGPT's pick | Picked | Also picked |", "| --- | --- | --- | --- |",
        *[f'| [{c["what"]}](/2026/{c["slug"]}) | **{result(c)[0]}** | {result(c)[1]} of {runs} | {others(c)} |' for c in won], ""]
if split:
    home += ["## No clear winner", "", "| Category | What it picked |", "| --- | --- |",
             *[f'| [{c["what"]}](/2026/{c["slug"]}) | {", ".join(f"{p or "no single pick"} ({k})" for p, k in collections.Counter(c["picks"]).most_common())} |' for c in split], ""]
home += ["## How this was done", "", json.loads((ROOT / "2026" / "method.json").read_text())["method"], "", "Every category page also has a screenshot of the same question asked again on December 30, 2026, logged out. ChatGPT does not always give the same pick twice, which is why each question was asked five times.", ""]
(ROOT / "docs" / "best-of-2026.mdx").write_text("\n".join(home))

for c in cats:
    name, n = result(c)
    page = ["---", f'title: "Best {c["what"]} of 2026"', f'description: "ChatGPT picked {name} in {n} of {runs} answers."', "---", "", f'**Question:** {c["question"]}', "", "**Asked again on December 30, 2026, logged out:**", "", f'![ChatGPT answer for {c["what"]}](/images/2026/{c["slug"]}.png)', "", "<AccordionGroup>"]
    for i, pick in enumerate(c["picks"], 1):
        a = json.loads((ROOT / "2026" / "answers" / c["slug"] / f"{i}.json").read_text())
        page += [f'<Accordion title="Answer {i}: {pick or "no single pick"}">', "", esc(a["text"].strip()), ""]
        if a.get("sources"):
            page += ["**Pages it cited**", ""] + [f'- [{esc(s.get("label") or s["url"])}]({s["url"].replace("(", "%28").replace(")", "%29")})' for s in a["sources"] if s.get("url", "").startswith("http")] + [""]
        page += ["</Accordion>"]
    (out / f'{c["slug"]}.mdx').write_text("\n".join(page + ["</AccordionGroup>", ""]))

nav = json.loads((ROOT / "docs" / "docs.json").read_text())
nav["navigation"]["groups"] = [{"group": "2026", "pages": ["best-of-2026"]}] + [g for g in nav["navigation"]["groups"] if not g["group"].startswith(("2026", "Every 2026"))] + [{"group": "Every 2026 answer", "pages": [f'2026/{c["slug"]}' for c in cats]}]
(ROOT / "docs" / "docs.json").write_text(json.dumps(nav, indent=2) + "\n")
print(len(won), "winners:", ", ".join(f"{result(c)[0]} {result(c)[1]}/{runs}" for c in won)); print("split:", ", ".join(c["what"] for c in split))

#!/usr/bin/env python3
"""Build the two positioning pages from template + data.

  artifact/<cat>.html  page body for publishing as a Claude artifact (the
                       Artifact tool adds the document skeleton itself)
  site/<cat>.html      the same page as a complete HTML document (GitHub Pages
                       or local viewing)

Usage: python build_pages.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

CONFIGS = {
    "noncomm": {
        "title": "COT Non-commercial Positioning",
        "category": "noncomm",
        "category_label": "Non-commercial (Legacy report)",
        "category_note": ("Non-commercial = all reportable traders not classified as commercial hedgers. "
                          "For financial contracts this includes asset managers as well as leveraged funds."),
    },
    "spec": {
        "title": "COT Speculator Positioning",
        "category": "spec",
        "category_label": "Leveraged funds (TFF) / Managed money (Disaggregated)",
        "category_note": ("Leveraged funds from the Traders in Financial Futures report for financial contracts "
                          "and managed money from the Disaggregated report for gold, copper and WTI: the "
                          "narrowest speculator definitions the CFTC publishes."),
    },
}

SKELETON_HEAD = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
                 '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
                 '<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}'
                 'body{margin:0;font:14px system-ui,sans-serif}img{max-width:100%}[hidden]{display:none!important}</style>'
                 '</head><body>')
SKELETON_TAIL = '</body></html>'


def embed_json(obj):
    # Keep JSON safe inside a <script> block.
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")


INDEX = """<title>COT Positioning</title>
<style>
  :root { --bg:#f5f7f4; --fg:#1b2420; --muted:#5f6b65; --line:#d9dfd9; --card:#ffffff; --link:#1d6fb8; }
  @media (prefers-color-scheme: dark) { :root { --bg:#121715; --fg:#e6ebe7; --muted:#99a59e; --line:#2c3530; --card:#1a211d; --link:#5ea4e8; color-scheme: dark } }
  body { background: var(--bg); color: var(--fg); font: 15px/1.5 "IBM Plex Sans", system-ui, sans-serif; margin: 0; padding: 32px max(16px, 4vw) 48px; }
  main { max-width: 760px; margin: 0 auto; }
  h1 { font-size: 26px; margin: 0 0 6px; letter-spacing: -0.01em; }
  p { max-width: 70ch; } .muted { color: var(--muted); }
  .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; margin: 22px 0; }
  a.card { display: block; background: var(--card); border: 1px solid var(--line); border-radius: 8px; padding: 16px 18px; color: inherit; text-decoration: none; }
  a.card:hover { border-color: var(--link); }
  a.card h2 { font-size: 17px; margin: 0 0 6px; color: var(--link); }
  a.card p { margin: 0; font-size: 14px; color: var(--muted); }
  a { color: var(--link); }
  ul { padding-left: 20px; } li { margin-bottom: 4px; }
</style>
<main>
  <h1>CFTC Commitments of Traders: speculative positioning</h1>
  <p class="muted">Positions as of Tuesday __AS_OF__ (data pulled __GENERATED__ UTC). Rebuilt automatically after each weekly CFTC release.</p>
  <div class="cards">
    <a class="card" href="noncomm.html"><h2>Non-commercial</h2><p>Legacy report. All reportable traders not classified as commercial hedgers, which for financial contracts includes asset managers as well as leveraged funds.</p></a>
    <a class="card" href="spec.html"><h2>Leveraged funds / Managed money</h2><p>Traders in Financial Futures leveraged funds for financial contracts; Disaggregated managed money for gold, copper and WTI. The narrowest speculator definitions the CFTC publishes.</p></a>
  </div>
  <p>Each page ranks 30 futures contracts (FX, rates, equities, gold, copper, WTI, bitcoin, ether) by net position as a share of open interest and by a 3-year z-score, with weekly movers, a sortable table and five-year histories. The as-of week and the z-score basis can be changed on the page.</p>
  <ul class="muted">
    <li>Net = long &minus; short of the category, spreads excluded; % OI = net / total open interest.</li>
    <li>z-scores over trailing 52- and 156-week calendar windows including the current week.</li>
    <li>Source: CFTC Public Reporting Environment. Weekly data from 2018. Not investment advice.</li>
    <li>Pipeline and method: <a href="https://github.com/StephenKirchner/cot-data">github.com/StephenKirchner/cot-data</a></li>
  </ul>
</main>
"""


def main():
    template = (HERE / "cot_live.html").read_text(encoding="utf-8")
    universe = json.loads((HERE / "universe.json").read_text(encoding="utf-8"))
    (HERE / "artifact").mkdir(exist_ok=True)
    (HERE / "site").mkdir(exist_ok=True)
    built = {}
    for cat, cfg in CONFIGS.items():
        data_path = HERE / "data" / f"{cat}.json"
        if not data_path.exists():
            print(f"no data for {cat} ({data_path}); skipped")
            continue
        data = json.loads(data_path.read_text(encoding="utf-8"))
        config = dict(cfg, universe=universe, report=data["report"])
        page = (template
                .replace("<title>COT Positioning</title>", f"<title>{cfg['title']}</title>")
                .replace("/*__CONFIG__*/{}", embed_json(config))
                .replace("/*__DATA__*/{}", embed_json(data)))
        (HERE / "artifact" / f"{cat}.html").write_text(page, encoding="utf-8")
        (HERE / "site" / f"{cat}.html").write_text(SKELETON_HEAD + page + SKELETON_TAIL, encoding="utf-8")
        built[cat] = data
        print(f"built {cat}: {len(page) // 1024} KB, as of {data['as_of']}")
    if built:
        # Landing page for GitHub Pages (site/index.html).
        d = next(iter(built.values()))
        index = INDEX.replace("__AS_OF__", d["as_of"]).replace("__GENERATED__", d["generated"].replace("T", " ").rstrip("Z"))
        (HERE / "site" / "index.html").write_text(SKELETON_HEAD + index + SKELETON_TAIL, encoding="utf-8")
        print("built site/index.html")


if __name__ == "__main__":
    main()

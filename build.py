"""Build docs/index.html from src/index_template.html: inline the icon sprite and logos, set the workspace link,
and check for leftover placeholders, em-dashes and emojis.

  python3 build.py https://<workspace-host>/one?o=<workspace-id>
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
ws = sys.argv[1] if len(sys.argv) > 1 else "#"
src = (ROOT / "src/index_template.html").read_text()
sprite = (ROOT / "assets/sprite.svg").read_text()
dbx = (ROOT / "assets/databricks.svg").read_text()
lamp = (ROOT / "assets/genie.svg").read_text()

dbx = re.sub(r"<svg ", '<svg class="dbx" aria-label="Databricks" ', dbx.strip(), count=1)
lamp = re.sub(r"<svg ", '<svg class="gl" aria-label="Genie" ', lamp.strip(), count=1)
import json
brands = {f.stem: f.read_text().strip() for f in sorted((ROOT / "assets/brands").glob("*.svg"))}
out = (src.replace("{{BRANDS_JSON}}", json.dumps(brands)).replace("{{SPRITE}}", sprite).replace("{{DBX_LOGO}}", dbx).replace("{{GENIE_LAMP}}", lamp)
       .replace("{{WORKSPACE_URL}}", ws))

problems = []
if "{{" in out:
    problems.append("placeholder left: " + re.search(r"\{\{[^}]*\}\}", out).group(0))
if "—" in out or "&mdash;" in out:
    problems.append("em-dash found")
if re.search("[\U0001F300-\U0001FAFF☀-➿]", out):
    problems.append("emoji found")
if problems:
    sys.exit("build failed: " + "; ".join(problems))
(ROOT / "docs/index.html").write_text(out)
print("built docs/index.html", len(out), "bytes")

# builders session page: same look, content from src/builders_content.py
import runpy
data = runpy.run_path(str(ROOT / "src/builders_content.py"))["DATA"]
bsrc = (ROOT / "src/builders_template.html").read_text()
bout = (bsrc.replace("{{DATA_JSON}}", json.dumps(data).replace("</", "<\\/")).replace("{{TITLE}}", data["title"])
        .replace("{{SPRITE}}", sprite).replace("{{DBX_LOGO}}", dbx).replace("{{GENIE_LAMP}}", lamp).replace("{{WORKSPACE_HOME}}", ws.replace("/one?", "/?")).replace("{{WORKSPACE_URL}}", ws))
bad = [p for p in ("{{", "\u2014", "&mdash;") if p in bout] + (["emoji"] if re.search("[\U0001F300-\U0001FAFF\u2600-\u27BF]", bout) else [])
if bad:
    sys.exit("builders build failed: " + ", ".join(bad))
(ROOT / "docs/builders.html").write_text(bout)
print("built docs/builders.html", len(bout), "bytes")

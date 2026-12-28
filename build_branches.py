"""Write branches/index.html, the page that lists the active git branches and their pages.

Every branch on origin except main is listed. The pages of branch X are the HTML files in
branches/X/ (a "/" in the branch name becomes "-"), named by their <title>. Only pages present
in the working tree are listed, since the site is published from main. To retire a branch,
delete it on origin and run this script again.

Run from the repository root:  python3 build_branches.py
"""
import html
import re
import subprocess
from pathlib import Path
from urllib.parse import quote

from build_problems import HEAD, LOGO

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "branches"
REPO = "https://github.com/Quantum-Research-Center/quantumexperiments"


def branches():
    out = subprocess.run(["git", "ls-remote", "--heads", "origin"], cwd=ROOT,
                         check=True, capture_output=True, text=True, timeout=60).stdout
    names = [line.split("refs/heads/", 1)[1] for line in out.splitlines()]
    return sorted(n for n in names if n != "main")


def pages(folder):
    """(file name, title) of each page: index first, then in the order index.html lists them."""
    files = {p.name: p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.html"))}
    listed = re.findall(r'<li><a href="([^"#]+\.html)"', files.get("index.html", ""))
    order = dict.fromkeys(["index.html", *listed, *files])
    result = []
    for name in order:
        if name in files:
            m = re.search(r"<title>(.*?)</title>", files[name], re.S)
            title = html.unescape(m.group(1)).split(" · ")[0].strip() if m else name
            result.append((name, title))
    return result


def render(branch):
    slug = branch.replace("/", "-")
    items = "\n".join(
        f'<li><a href="{quote(slug)}/{quote(name)}">{html.escape(title)}</a></li>'
        for name, title in pages(OUT / slug))
    body = f'<ul>\n{items}\n</ul>' if items else "<p>No pages on the site yet.</p>"
    return (f"<section><h2>{html.escape(branch)}</h2>\n{body}\n"
            f'<p class="hint"><a href="{REPO}/tree/{quote(branch)}">Branch on GitHub</a></p></section>')


def main():
    names = branches()
    out = [HEAD.format(title="Active branches · Quantum experiments", css="../problems/style.css", root="../"),
           '<nav class="crumbs wrap">' + LOGO + '<a href="../index.html">← Back to the map</a></nav>',
           '<header class="mast wrap"><div class="eyebrow">Frontier map · Quantum state construction</div>'
           '<h1>Active branches</h1><p class="claim">Work in progress in the repository. Each branch is a '
           'line of research of its own, listed here with its pages.</p></header>',
           '<main class="wrap page">',
           *(map(render, names) if names else ["<p>No active branches.</p>"]),
           "</main></body>\n</html>\n"]
    (OUT / "index.html").write_text("\n".join(out), encoding="utf-8")
    print("Active branches:", ", ".join(names) or "none")


if __name__ == "__main__":
    main()

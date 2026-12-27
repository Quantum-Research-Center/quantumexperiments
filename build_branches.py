"""Fill the "Active branches" pane of index.html from the git branches of the repository.

Every branch on origin except main is listed. The pages of branch X are the HTML files in
notes/X/ (a "/" in the branch name becomes "-"), named by their <title>. Only pages present
in the working tree are listed, since the site is published from main. To retire a branch,
delete it on origin and run this script again.

Run from the repository root:  python3 build_branches.py
"""
import html
import re
import subprocess
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "index.html"
REPO = "https://github.com/Quantum-Research-Center/quantumexperiments"
START, END = "<!-- branches:start -->", "<!-- branches:end -->"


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
    items = "".join(
        f'\n        <li><a href="notes/{quote(slug)}/{quote(name)}">{html.escape(title)}</a></li>'
        for name, title in pages(ROOT / "notes" / slug))
    body = (f"\n      <ul>{items}\n      </ul>" if items
            else '\n      <p class="hint">No pages on the site yet.</p>')
    return (f'    <div class="branch">\n      <h3>{html.escape(branch)}</h3>{body}\n'
            f'      <a class="src" href="{REPO}/tree/{quote(branch)}">Branch on GitHub</a>\n    </div>')


def main():
    names = branches()
    text = INDEX.read_text(encoding="utf-8")
    if text.count(START) != 1 or text.count(END) != 1:
        raise SystemExit("index.html must contain each branch marker exactly once")
    before, rest = text.split(START)
    after = rest.split(END)[1]
    block = "\n".join(map(render, names)) or '    <p class="hint">No active branches.</p>'
    INDEX.write_text(f"{before}{START}\n{block}\n    {END}{after}", encoding="utf-8")
    print("Active branches:", ", ".join(names) or "none")


if __name__ == "__main__":
    main()

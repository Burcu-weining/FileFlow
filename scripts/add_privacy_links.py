"""Safely insert privacy links into existing FileFlow HTML files (run at repo root)."""
from pathlib import Path


def add_link(path: Path, anchor: str, insertion: str, marker: str) -> bool:
    if not path.exists():
        raise SystemExit(f"Missing file: {path}")
    source = path.read_text(encoding="utf-8")
    if marker in source:
        print(f"Already linked: {path}")
        return False
    if source.count(anchor) != 1:
        raise SystemExit(f"Expected exactly one {anchor!r} in {path}; no changes made.")
    path.write_text(source.replace(anchor, insertion + "\n" + anchor), encoding="utf-8")
    print(f"Updated: {path}")
    return True


def main():
    root = Path(__file__).resolve().parent.parent
    add_link(
        root / "web/index.html", "    </main>",
        '        <footer class="fileflow-privacy-footer" style="margin-top:2rem;text-align:center;font-size:.9rem;line-height:1.6">'
        '<a href="/web/privacy.html">Privacy Policy</a>'
        '<p style="margin:.5rem 0;color:#757996">Files selected for conversion are uploaded to the FileFlow server.</p>'
        '</footer>',
        'href="/web/privacy.html"',
    )
    add_link(
        root / "extension/popup.html", "    </footer>",
        '      <p><a href="https://fileflow-k3e6.onrender.com/web/privacy.html" '
        'target="_blank" rel="noopener noreferrer">Privacy Policy</a></p>',
        'href="https://fileflow-k3e6.onrender.com/web/privacy.html"',
    )


if __name__ == "__main__":
    main()

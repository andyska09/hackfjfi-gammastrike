import ast
import pathlib

import plotly.graph_objects as go

from hawk.figures.style import frame, write_page

ROOT = pathlib.Path(__file__).resolve().parents[1]
SAVING = ("savefig", "write_html", "to_html")


def test_only_the_style_module_makes_and_saves_figures():
    found = []
    for path in sorted((ROOT / "hawk").rglob("*.py")):
        if path.name == "style.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            makes = isinstance(node, ast.ImportFrom) and node.module == "matplotlib.figure"
            saves = isinstance(node, ast.Attribute) and node.attr in SAVING
            if makes or saves:
                found.append(f"{path.name}:{node.lineno}")
    assert not found


def test_the_frame_holds_the_title_the_sentence_and_the_source(tmp_path):
    figure = frame(6, 4, "Title", "One sentence.", "task1.dat")
    assert [text.get_text() for text in figure.texts] == ["Title", "One sentence.", "source: task1.dat"]
    write_page(go.Figure(), tmp_path / "page.html", "Title", "One sentence.", "task1.dat")
    page = (tmp_path / "page.html").read_text(encoding="utf-8")
    assert "<title>Title</title>" in page
    assert '<p class="sentence">One sentence.</p>' in page
    assert '<p class="note">source: task1.dat</p>' in page

import pathlib

from hawk.figures.dashboard import write_dashboard

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_the_dashboard_holds_the_three_views(tmp_path):
    write_dashboard(ROOT / "results", tmp_path / "index.html")
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    for view in ("flight", "files", "detectors"):
        assert f'<section id="{view}"' in page
    assert page.count('class="plotly-graph-div"') == 3
    assert page.count("<button") == 3
    assert page.count("<title>Hawk dashboard</title>") == 1
    assert "(b) Quality factor Q" in page
    script_of_the_page = page.rsplit("</section>", 1)[1]
    assert 'on("plotly_hover"' in script_of_the_page
    assert 'on("plotly_unhover"' in script_of_the_page


def test_the_dashboard_leaves_out_the_dos_view_without_the_outputs_of_the_dos_programs(tmp_path):
    for folder in ("3_corrections", "5_decoder"):
        (tmp_path / folder).symlink_to(ROOT / "results" / folder)
    write_dashboard(tmp_path, tmp_path / "index.html")
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert '<section id="files"' not in page
    assert page.count("<button") == 2

import itertools
import json
import pathlib

import numpy as np

from hawk.figures.plots import dose_rate_altitude_correlation, read_dat, without_zero_fixes, write_route
from hawk.formats.table import convert

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASK1 = ROOT / "assignments" / "2" / "task1"


def test_dose_rate_follows_the_altitude(tmp_path):
    convert(TASK1, tmp_path / "task1.dat")
    assert dose_rate_altitude_correlation(read_dat(tmp_path / "task1.dat")) >= 0.9


def test_the_zero_fix_is_not_drawn_as_a_position(tmp_path):
    convert(TASK1, tmp_path / "task1.dat")
    flight, left_out = without_zero_fixes(read_dat(tmp_path / "task1.dat"))
    assert left_out == 1
    assert not ((flight.latitude == 0) & (flight.longitude == 0)).any()


def test_the_route_file_has_one_line_per_run_of_fixes_and_no_zero_fix(tmp_path):
    convert(TASK1, tmp_path / "task1.dat")
    flight, _ = without_zero_fixes(read_dat(tmp_path / "task1.dat"))
    write_route(read_dat(tmp_path / "task1.dat"), tmp_path / "route.geojson")
    features = json.loads((tmp_path / "route.geojson").read_text(encoding="utf-8"))["features"]
    assert {feature["geometry"]["type"] for feature in features} == {"LineString"}
    assert all(feature["properties"]["stroke"] for feature in features)
    lines = [feature["geometry"]["coordinates"] for feature in features]
    positions = [tuple(position) for line in lines for position in line]
    fixes = list(zip(flight.longitude, flight.latitude))
    runs = [list(run) for has_fix, run in itertools.groupby(fixes, lambda fix: not np.isnan(fix[1])) if has_fix]
    assert set(positions) <= set(fixes)
    assert len(positions) == sum(len(run) for run in runs if len(run) > 1)
    assert len(lines) == sum(len(run) > 1 for run in runs)
    assert (0.0, 0.0) not in positions

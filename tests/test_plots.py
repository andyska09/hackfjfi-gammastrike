import pathlib

from hawk.plots import dose_rate_altitude_correlation, read_dat
from hawk.table import convert

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASK1 = ROOT / "assignments" / "2" / "task1"


def test_dose_rate_follows_the_altitude(tmp_path):
    convert(TASK1, tmp_path / "task1.dat")
    assert dose_rate_altitude_correlation(read_dat(tmp_path / "task1.dat")) >= 0.9

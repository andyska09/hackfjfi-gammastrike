import pathlib

import cartopy.crs as ccrs
import numpy as np
from PIL import Image, ImageChops, ImageSequence

from hawk.figures.flight_gif import frame_rows, heading, on_the_map, write_gif
from hawk.figures.plots import Flight, read_dat
from hawk.formats.table import convert

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASK1 = ROOT / "assignments" / "2" / "task1"


def test_the_plane_sits_on_the_route_and_points_along_it():
    rows = frame_rows(660)
    assert len(rows) == 220 and rows[-1] == 659
    time = np.array(["2005-01-20T03:00:00", "2005-01-20T03:01:00", "2005-01-20T03:02:00"], dtype="datetime64[s]")
    north = np.array([10.0, 11.0, 12.0])
    flight = Flight(time, north, np.full(3, 20.0), np.full(3, 10000.0), np.ones(3), np.ones(3))
    projection = ccrs.Orthographic(20, 11)
    x, y = on_the_map(flight, projection)
    assert np.allclose((x[2], y[2]), projection.transform_point(20, 12, ccrs.PlateCarree()))
    assert np.allclose(heading(x, y), 90)


def test_the_gif_of_the_flight_has_one_frame_per_step(tmp_path):
    convert(TASK1, tmp_path / "task1.dat")
    write_gif(read_dat(tmp_path / "task1.dat"), "task1.dat", tmp_path / "flight.gif", step=110)
    frames = [frame.convert("RGB") for frame in ImageSequence.Iterator(Image.open(tmp_path / "flight.gif"))]
    assert len(frames) == 6
    assert ImageChops.difference(frames[0], frames[-1]).getbbox()

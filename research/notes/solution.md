# Solution

Our tools read, check, correct and plot the data of the Hawk TEPC, a detector that measures
cosmic radiation on board aircraft. Each result is checked against the values that the
detector wrote, against the manufacturer's programs, or against a physical limit.

## Text table to time series

The input is a text table of the manufacturer's program. The output has one line per data
row, with six columns:

| column | unit | value |
|:--|:--|:--|
| time | UTC | the date and the time of the data row |
| latitude | deg | the latitude of the GPS fix: + north, − south |
| longitude | deg | the longitude of the GPS fix: + east, − west |
| altitude | m | the altitude of the GPS fix |
| dose rate $\dot D$ | µGy/h | $\dot D = D / t$ |
| dose equivalent rate $\dot H$ | µSv/h | $\dot H = H / t$ |

| symbol | meaning | value |
|:--|:--|:--|
| $D$ | the dose of the data row, in the unit of that row: nGy or µGy | |
| $H$ | the dose equivalent of the data row, in the unit of that row: nSv or µSv | |
| $t$ | the time that one data row covers | 1 min |

- A data row without a GPS fix gets missing values for latitude, longitude and altitude.
- Each output number keeps every digit of the text table.
- Check: in every data row, $\dot H / \dot D$ equals the quality factor $Q$ that the detector
  wrote, within the rounding of the printed numbers.

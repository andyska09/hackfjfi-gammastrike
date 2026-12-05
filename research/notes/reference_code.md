# Reference code

How to run the reference code in `research/code_sources/`: one section per code base,
with what it is, how to install it and its commands.

## PARMA, the C++ code

`research/code_sources/parma_cpp/` holds PARMA 4.19, the model inside EXPACS. Its
`Readme.txt` says how to compile it, how to run it and how to write an input file. We did
not run it yet.

- Run it in a copy in `scratch/`. The programs read `input/` and `dcc/` from the current
  folder, and they write into `DoseOut/` and the other output folders.
- For a flight, `main.cpp` with `istyle` = 2 takes the date, the latitude, the longitude
  and the altitude in m: the values of our `.dat` file.
- `dccname` in `main.cpp` picks the quantity. `Air-pGy` gives the dose rate in air in µGy/h,
  and `h10ICRP` gives H*(10) in µSv/h.
- The output is `DoseOut/<condition>.<dccname>`.

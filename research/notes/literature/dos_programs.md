# The two DOS programs of the Hawk

5 Dec 2026. This is a study of `HWK2DAT.EXE` and `SPECT2.EXE` in `assignments/2/`. The scripts of the study
are not in git. So this file holds every fact that matters.

## Purpose

The maker of the Hawk TEPC gave two programs for MS-DOS, the system of the IBM PC before Windows. Both read the
binary file that the detector writes. Sub-task 4 asks us to use them, and sub-task 5 asks us to work without them.
For both, we must know what the programs really do. So we read their machine code and ran them.

The main result is that both programs only decode and print. They hold no physics. `HWK2DAT.EXE` copies text that the
detector wrote, byte for byte. `SPECT2.EXE` only adds up counts. So the dose, the dose equivalent and Q in the text
table come from the detector itself, not from the program.

| program | first line it prints | input | what it does |
|:--|:--|:--|:--|
| `HWK2DAT.EXE` | `Program HawkData Version 2.0 01Jul03` | one binary file | prints the text of the records as a table with commas, one data row per minute |
| `SPECT2.EXE` | `Program SPECT2 10Dec04 Version 2.01` | a format, a first and a last minute, one binary file | adds up the hi-gain and the lo-gain spectra of the minutes in this window, and prints the two sums |

## How we studied them

Each claim carries a mark that says how we know it:

- **[code]**: we read it in the machine code.
- **[run]**: a run of the real program proved it.
- **[data]**: we saw it only in the three binary files. The programs say nothing about it.

Numbers that start with `0x` are in hex (base 16). The steps:

1. **Read the code.** Both files are DOS programs, of 32768 bytes (`HWK2DAT.EXE`) and 18176 bytes (`SPECT2.EXE`).
   Turbo Pascal 7, a Pascal compiler for DOS by Borland, made them. They are not packed, so their bytes are the real
   instructions. A disassembler turns machine code back into CPU instructions that a person can read. We used the
   capstone library from Python and followed every jump and call from the start address. [code]
2. **Run the real programs.** DOSBox-X is an emulator, a program that acts like an old PC with DOS. So the old
   programs run on a modern computer. We ran them on the 3 given files and on changed files: cut files, files with
   one changed byte, and files with made-up records. [run]
3. **Model and compare.** We wrote a Python model of each program from our description. A script compared the
   output of each model with the output of the real program, byte for byte.
   - `HWK2DAT.EXE`: the 3 given files and 135 changed files (30 files made for single rules, 65 cut files, 40 random
     mixes of records). All 138 outputs match.
   - `SPECT2.EXE`: 75 runs in one final comparison (real files, cut files, made-up files, bad arguments). All 75
     match. Earlier runs found two gaps in the model, a `.\` path and a read-only file. We fixed the model first.
4. **Two readers.** One reader studied each program. They worked without knowing of each other. Both programs
   hold the same record reader, and the two descriptions of it agree line for line. The programs also share the
   same messages and one unit (a library part) that sets the same six values (0x0B00, 0, 0, 0, 0x0440, 0x0400)
   that nothing ever reads. [code]

Our clean code came out of this work. `hawk/binary.py` reads the records, `hawk/hwk2dat.py` prints the text table
and `hawk/spect2.py` prints the spectra. On the given files they give the same bytes as the DOS programs. They also
read the older format. They do not copy the faults of the DOS programs. On a damaged file they stop with an error.

## The binary file format

A binary file is a chain of records with no gaps and no file header. Both programs read it in the same way.
[code, run] All types except four start with a head of 7 bytes:

| offset | bytes | content | used by the programs |
|:--|:--|:--|:--|
| 0 | 1 | record type | yes |
| 1 | 1 | RunId, a byte that names the run | only in the `[BOD  ]` line of `HWK2DAT.EXE` |
| 2 | 1 | a number that grows by 1 from record to record [data] | no |
| 3–4 | 2 | length of the whole record, head included, little-endian | yes |
| 5–6 | 2 | checksum, little-endian [data] | no |
| 7– | | payload | yes |

Little-endian means that the low byte comes first. So the bytes `19 00` mean 0x0019 = 25. The next record starts
at the start of this record plus its length. Text in a payload is a Pascal string. That is one length byte, then that
many characters, with no end mark. Times and dates are such strings, for example `12:22:46` and `21JUN19`. The four
**short records**, types 0xAA, 0x9A, 0x4A and 0x3A, have no head. They are always 3 bytes: the type and one 16-bit
little-endian value. [code]

**The checksum.** A checksum is a number made from the other bytes, so that a changed byte shows. Here bytes 5–6
hold the sum of all other bytes of the record, type and length included, modulo 65536 (only the low 16 bits stay).
The rule holds for every record with a length in the three files, 310, 6032 and 4842 records, with no exception.
[data] Neither program ever reads bytes 5–6. Random values there change nothing. [code, run]

**The record types.** The counts are for `E1906211.222` / `E0001011.200` / `D2103241.243` (the old file). [data]

| type | name here | length in the files | payload | count |
|:--|:--|:--|:--|:--|
| 0x0A | BOD record (begin of data) | 25 (24 old) | time at offset 7, date at 16, version byte at 24 | 1 / 1 / 1 |
| 0xEA | text record | 10–80 | a message of the detector, for example `--Setup Temperature Device` | 218 / 1738 / 1726 |
| 0x5A | time record | 37 | elapsed time at 7 (`0000:08:08`), local time at 20 (`12:32:02`), date at 29 (`21JUN19`) | 9 / 391 / 390 |
| 0x6A | row part | 43–80 (28 old) | the GPS part of the data row | 9 / 391 / 390 |
| 0x6B | row part | 18–47 | the other parts: high voltage, current, temperature, counts, dose, dose equivalent, Q and others | 65 / 3121 / 1946 |
| 0x1A | spectrum record | 342–912 | the hi-gain and the lo-gain spectra of one minute | 8 / 390 / 0 |
| 0xBA | old spectrum record | 339–450 | the same packing as 0x1A | 0 / 0 / 389 |
| 0xAA, 0x9A | short record | 3 | one 16-bit value (see "The hidden records") | 63+69 / 2919+2943 / 3178+2669 |
| 0x4A, 0x3A | short record | 3 | one 16-bit value | none |
| 0xFF | end of data | | nothing that the programs read | none |

In each minute the detector writes the time record first. Row parts, text records and short records follow. The
spectrum record comes last, just before the next time record. [data]

**How the programs read it.** The reader reads the type byte. For a short type the length is 3. For any other type
it reads bytes 1 to 4 and takes the length from bytes 3–4. Then it goes back to the type byte, and the procedure of
that type reads the whole record. If the file ends during these first reads, the loop stops. So a record counts
only if at least 6 bytes (2 for a short type) are left from its start. Type 0xFF and unknown types end the loop.
[code, run]

**The spectrum record, to the bit.** [code, run] Offsets 7–326 hold 160 code words of 16 bits, little-endian.
Offsets 327–328 are not used. The counts start at offset 329. The record holds 1280 channels. Channels 0–255 are
the hi-gain, and channels 256–1279 are the lo-gain channels 0–1023. Each channel has a code of 2 bits. The code of
channel c sits in the word k = c div 8, at offset 7 + 2k, and it is `(word >> (14 - 2 * (c mod 8))) & 3`. So the
first channel of a word takes the top bits 15 and 14. These are bits 7 and 6 of the second byte, at offset 8 + 2k.

The code gives the size of the count. Code 0 means the count 0 and no bytes. Code 1 means one byte. Code 2 means a
16-bit and code 3 a 32-bit little-endian number. `SPECT2.EXE` reads a 32-bit count as signed. The counts follow one
after the other from offset 329, in the order of the channels. For example, if the bytes at offsets 7 and 8 are
`00 40`, the word is 0x4000. Channel 0 then has code 1 and takes one byte at offset 329. Channels 1 to 7 have code
0 and the count 0.

A made-up file proved the bit order. It put 7, 9, 300 and 70000 into hi-gain channels 1, 4, 8 and 255, and 5, 6
and 8 into lo-gain channels 0, 44 and 1023. `SPECT2.EXE` printed exactly these. [run] `E1906211.222` uses code 0
for 7768 channels, code 1 for 454, code 2 for 1999 and code 3 for 19. In every spectrum record of the three files,
the length is exactly 329 plus the bytes that the codes ask for. [data] The programs do not check this.

## HWK2DAT.EXE

**Command line.** `HWK2DAT <binary file>`, for example `HWK2DAT E1906211.222 >E1906211.HW2`. It takes exactly one
argument. All output goes to standard output (the screen), and `>` sends it to a file. Every line ends with CR LF,
the bytes 0x0D 0x0A that end a line in DOS. The exit code is always 0. [code, run]

**No arithmetic.** The program prints fixed text, the file name as typed, Pascal strings copied from records, and
the RunId as two hex digits. It computes nothing that it prints. Text from records goes out byte for byte. [code, run]

| type | what `HWK2DAT.EXE` prints [code, run] |
|:--|:--|
| 0x0A | `[BOD  ] ` + time + space + date + `,  RunId $` + RunId as 2 hex digits, then the result of the version test |
| 0xEA | `[TEXT ] ` + text, but only before the first time record. It reads and drops all later text records |
| 0x5A | at the first one, the header of the table. Then a line end, then `, ` + local time + `, ` + date + `, ` + elapsed time + `, ` with no line end |
| 0x6A, 0x6B | the text of the record, with no line end and no separator. The text holds its own commas |
| 0x1A, short types | nothing. The program decodes them and throws the result away |
| 0xFF | `[ EOD ]`, then the loop stops |
| any other | `   Bad Record Type found -> XX` (3 spaces, XX as 2 upper-case hex digits), then the loop stops |

**A data row.** A time record starts a row. Each row part after it adds its text. The next time record ends the
row with CR LF. So the last row of a file never gets a line end. Everything else that prints while a row is open
also lands on that row. [run] Turbo Pascal cuts each joined string at 255 characters, its longest string. So
a `[TEXT ]` line holds at most 247 characters of text. [code, run]

**The header.** At the first time record the program prints an empty line and these two header lines. Line 1 has
349 characters and line 2 has 330. Each has 38 commas, as many as a full data row of version 2. [code, run]

```
,Local, Local, Elapsed, High   , Units, HV     , Units    , Temp., Temp., GPS    ,     GPS, GPS , GPS , GPS      , North, GPS     , East,  GPS    , Units, Error, Total      , Gamma Counts, Total, Dose, Gamma Dose, Units     , Total    , Units   , Q     , DeadTime , Cal Status, Estimated, Counts, Cal. Adj.,  Cal Status, Estimated, Counts, Cal. Adj.
,Time,   Date,    Time, Voltage, Volts, Current, microAmps, Inside, Units, Status1, Status2, Time, Date, Latitude, South, Longitude, West, Altitude, meter, Codes, Counts (cpm), < cutoff , Dose , Units, < cutoff, Gamma Dose, Dose Equ., Dose Equ., Factor, Correction, mPeak    , mPeak , mPeak , mPeak , cPeak , cPeak , cPeak , cPeak
```

**The output.** The real output for `E1906211.222` has 15477 bytes, 174 `[TEXT ]` lines and 9 data rows. Here it
is with most lines left out. The line `--- Display All Data in File ` ends with a space. At the end the program
prints `Ready to Close Data File`, CR LF, and one more empty line. Here this text lands on the last row. That row
is short because the file ends before the rest of that minute. [run, data]

```
Program HawkData Version 2.0 01Jul03

=> Open Data File for read mode
=> attempting to open Data File =E1906211.222
--- Display All Data in File 
[BOD  ] 12:22:46 21JUN19,  RunId $81
 *** Version 2.0 Data File Ok ***
[TEXT ] --Opening File "E1906211.222" For Data Storage
...
, 12:23:51, 21JUN19, 0000:00:00, -724 , V ,  1.4 , uA , 28 , C , NoGpsTim,     AntO, , , , , , , , ,_________, 467642, 244088, 66.91, uG,  18.08, uG, 197.7, uS,  2.95,  1.99529, No mPeak,   25, 32185,  0.25510, cPeakOk,    0,     0,  0.00000
...
, 12:32:02, 21JUN19, 0000:08:08, -621 , V , 27.7 , uA , 28 , C , NoGpsTim, OkAntRam, , , , , , , , ,Ready to Close Data File

```

## SPECT2.EXE

**Arguments.** `SPECT2 format sdate stime edate etime file`, for example
`SPECT2 t 21jun19 12:00 21jun19 13:00 E1906211.222 >E1906211.SP2`. [code, run]

- `format`: only the first character counts. It must be a lower-case `l` (lines) or `t` (table).
- `sdate`, `edate`: 7 characters `DDMMMYY`, for example `21jun19`. The month is `jan` to `dec`, in any case. The
  day only has to start with 0 to 3, so `00jun19` and `39jun19` pass. The year has two digits.
- `stime`, `etime`: 5 characters `HH:MM`. The hour starts with 0 to 2, the minutes with 0 to 5. So `29:59` passes,
  but seconds (`13:00:00`) and a one-digit hour (`9:30`) fail.
- A bad date or time prints `Error: incorrect date format` or `Error: incorrect time format`, then a help text of
  12 lines. A bad format, or a count of arguments other than 6, prints only the help text.

So the example in the task text, `spect2 t 05may07 9:00 05may07 11:00 E0705220.846`, does not run. Its `9:00` gives
`Error: incorrect time format`.

**The window rule.** For each time record the program makes a key, `YY-MM-DD` + `HH:MM`, from the date and the
local time of the record. It cuts the seconds and does not round them. So `21JUN19` and `12:23:51` give the key
`19-06-2112:23`. The arguments give a first key and a last key in the same way. [code, run]

- A time record is in the window if first key ≤ key ≤ last key. The program compares the keys as text, byte by
  byte. Both ends count.
- For each time record in the window it prints `DDMMMYY HH:MM`, for example `21JUN19 12:23`.
- A minute counts if its time record is in the window and its spectrum record comes before the next time record
  or BOD record. The program adds the counts of that one spectrum to two sums, channel by channel.
- The first time record after the last key stops the loop. The program does not read the rest of the file.

A window across midnight works, because the date is part of the key. [run] The window `01jan00 00:00 31dec99 23:59`
takes every minute of a file, because each two-digit year sorts between `00` and `99`. [code]

**The output.** Both formats start in the same way. This is the run `t 21jun19 12:00 21jun19 13:00` on
`E1906211.222` (43399 bytes). [run]

```
Program SPECT2 10Dec04 Version 2.01
File : E1906211.222
spect2 21JUN19 12:00 21JUN19 13:00 e1906211.222
Accumulating Spectrum .... please wait... 


*Power On*
21JUN19 12:23
...
21JUN19 12:32

Ready to Close Data File
Accumulated 8 minutes  of data
```

The `please wait... ` line ends with a space. `*Power On*` is the line of the BOD record. The `File : ` line shows
the file name as typed, and the `spect2` line shows it in lower case. There are two spaces before `of data`. Here
9 minute lines give 8 minutes, because the last time record has no spectrum after it.

**Format `t`** adds a table with one row per lo-gain channel. Rows 0 to 255 also hold the hi-gain channel of the
same number. The output ends with the row of channel 1023. [run]

```

Table of Accumulated Spectrum
--------------------------------|----------------------------
 Lo-Gain Data                   |    Hi-Gain Data            
 Chn#   keV/um           Counts |    Chn#  keV/um      Counts
--------------------------------|----------------------------
   0       0 to    1       1483 |    0  0.000 to  0.100        753
...
1023    1023 to 1024          0
```

In Python, a row is `f"{i:4d}    {i:4d} to {i+1:4d}  {lo:9d}"`, and for i ≤ 255 it goes on with
`f" | {i:4d} {i/10:6.3f} to {(i+1)/10:6.3f}  {hi:9d}"`.

**Format `l`** prints the hi-gain sums in 32 lines, then the lo-gain sums in 128 lines, 8 numbers of 9 characters
per line. The output ends with an empty line. [run]

```

Magnified Spectrum 0 to  25.50 keV/um @ 0.1000 keV/um
      753     1868    30912    99818    96907    86196    78867    71953
...

Spectrum 0 to 1024 keV/um @ 1.5 keV/um
     1483    19269   180851  1249539  1010077   494834   242791   117000
...
```

The only arithmetic of the program is the unpacking, the sums, the count of minutes, and i × 0.1 for the hi-gain
labels. The other keV/um labels are fixed text. The program does no calibration. [code]

## Version test, older format

**What the test checks.** Both programs test every BOD record, wherever it is in the file. There is no other test of
the version. The value 3 in byte 24 fails in both. [code, run]

- `HWK2DAT.EXE` wants the length 25 and the value 2 in byte 24. It prints the `[BOD  ]` line first, then
  ` *** Version 2.0 Data File Ok ***`. On failure it prints an empty line, `****** ERROR *****`,
  ` This file is not version 2.0 data format` and two empty lines, and stops.
- `SPECT2.EXE` wants the word at bytes 3–4 to equal the length, and byte 24 to be 2. The first half is always true,
  because the length came from those same bytes. On failure it prints two empty lines, ` *** ERROR ***`,
  ` File is not version 2 Data Format` and an empty line, and stops.

**Why the old file fails.** `D2103241.243` (326867 bytes) starts with two text records. At file offset 91 comes a BOD
record of only 24 bytes, with no version byte. Here it is under the BOD record of a version-2 file:

```
E1906211.222   0A 81 00 19 00 14 04 08 "12:22:46" 07 "21JUN19" 02
D2103241.243   0A 5E 00 18 00 DD 03 08 "12:43:07" 07 "24MAR21"
```

`HWK2DAT.EXE` sees the length 24. It refuses the file after 2 `[TEXT ]` lines and the `[BOD  ]` line (353 bytes of
output). `SPECT2.EXE` reads byte 24, which lies outside the record. It gets an old byte that an earlier read left in
memory. That byte is not 2, so it refuses the file too (225 bytes of output). [code, run]

**What the old file holds.** The third count in the table of record types is this file. The record rules of
version 2 walk the whole file to its last byte, and all 4842 checksums fit. [data] The programs know all its types
except 0xBA. If a program gets past the BOD record, it stops at the first 0xBA record (file offset 11418) with
`   Bad Record Type found -> BA`. [code] A 0xBA record comes once per minute, just before the next time record, where
version-2 files have their 0x1A record. In all 389 of them the length is 329 plus the bytes that the codes ask for,
and only codes 0, 1 and 2 occur. [data] So 0xBA is the old type number of the spectrum record.

**The change.** These three steps make both programs read the old file to the end:

1. In the BOD record, change the length byte at file offset 94 from 0x18 to 0x19.
2. Insert one byte 0x02 at file offset 115, just after the old record. Now byte 24 of the record is the version 2.
3. Change the type byte of each 0xBA record to 0x1A. That is 389 bytes.

So the change is 1 added byte and 390 changed bytes, and the copy has 326868 bytes. All later bytes move by 1, but
the programs use no fixed offsets. Neither program needs new checksums. A copy with fixed checksums and a copy
without them give the same output, byte for byte. [run] For a reader that tests checksums, subtract 0xA0 from the
checksum of each changed spectrum record and add 0x03 to the checksum of the BOD record. `hawk/binary.py` makes
this change in memory when it reads an old file, and it fixes the checksums.

**The result.** [run]

- `HWK2DAT.EXE` reads to the end. It prints 2 `[TEXT ]` lines, `[BOD  ] 12:43:07 24MAR21,  RunId $5E`, the Ok line,
  166 more `[TEXT ]` lines, the header and 390 data rows. The first row is
  `, 12:43:46, 24MAR21, 0000:00:00, -730 , V ,  2.2 , uA , 15 , C ,  , , , , , , , , , ,_________, 64, 64, 1.621, nG,  1.621, nG, 1.621, nS,  1.00, NoCalPeak,    0,     0, `.
- `SPECT2.EXE` with `t 24mar21 00:00 25mar21 23:59` prints 390 minute lines (12:43 to 19:12) and adds 389 minutes.
  One time record has no spectrum after it. The hi-gain sum holds 88660 events, and the lo-gain sum also 88660.

The old rows do not fit the header. They have 33 commas, and the header has 38. They have no dead time factor, and
one block `NoCalPeak,    0,     0, ` stands where version 2 has the mPeak and cPeak blocks. So after the Q column
the values do not sit under their names. The GPS columns are empty, because the old 0x6A record holds only commas.
[run, data]

## The hidden records

The four short types hold a number that no output ever shows. [code, run]

- Each short record holds one 16-bit value W in bytes 1–2. `SPECT2.EXE` reads the 3 bytes and does nothing more.
- `HWK2DAT.EXE` computes X = 10^(W/2048 − 15). It turns X into a number of 5 characters and an SI prefix (`p`, `n`,
  `u`, `m`, none, `K`, `M`, `G`). It picks the label `[DOS2] ` for types 0xAA and 0x9A, `[DOSEQ2] ` for 0x4A and
  0x3A. Then it throws all of it away. No path in the program prints it.
- The unit letter after the prefix comes from a variable that nothing ever sets. So the program holds no unit for X.

The scale is logarithmic. 2048 steps of W make one factor of 10. W = 0 gives 10^−15, and W = 65535 gives
10^16.9995. We know the formula in three ways:

1. The code computes `(W shr 11) + (W and 0x7FF) / 2048`, which is W/2048. It subtracts 15, multiplies by ln 10
   and calls `Exp`. [code]
2. We changed a copy of `HWK2DAT.EXE` so that it prints the number and the prefix in place of the label. The patch
   changed only the targets of two calls that were already there. We gave it all 65536 values of W. For 65533
   values the output equals the formula in Python with 64-bit floats. The other 3 are W = 12288, 18432 and 24576,
   where X is exactly 10^−9, 10^−6 and 10^−3. There `Real`, the 6-byte number type of Turbo Pascal, lands just
   below the limit. So the program prints `1000.0` with the lower prefix, and Python gives `1.000` with the next
   one. For W ≥ 49152 the program always prints `10.00` and `G`. [run]
3. Random values of W in all 132 short records of `E1906211.222`, and added 0x4A and 0x3A records, leave the output
   of the real program the same, byte for byte. [run]

Only 0xAA and 0x9A occur in the data, so the label is always `[DOS2] `. They come in small groups inside each
minute. W lies between 15470 and 19881 in `E1906211.222` (X from 3.6·10^−8 to 5.1·10^−6), between 0 and 16791 in
`E0001011.200`, and between 0 and 14686 in `D2103241.243`. [data]

What the short records hold, from the three binary files: [data]

- Each data row has 15 short records, between its time record and its spectrum record. So one short record
  covers a step of 4 s.
- X is a dose in Gy. In `E1906211.222` the 15 values of a data row sum to the dose of that data row. The
  ratio is 1.001 in the median, and it lies from 0.999 to 1.002 for two thirds of the data rows.
- In the two flight files, the sums agree only over the whole file: 4.608 against 4.564 µGy in
  `E0001011.200`, and 2.960 against 2.933 µGy in `D2103241.243`. For one data row they differ: the median
  ratio is 0.96 in `E0001011.200` and 0.72 in `D2103241.243`.
- The type holds a parity bit of W. Parity says if a number has an even or an odd count of 1 bits. Each of the
  6160 records of type 0xAA has an even count, and each of the 5681 records of type 0x9A has an odd count.
  A short record has no checksum, so the parity bit is its only guard against a changed bit.

## Odd behaviour and faults

| what happens | program | proved by a run |
|:--|:--|:--|
| There is no checksum test. Bytes 2 and 5–6 of a record are never used. | both | yes |
| A record cut by the end of the file stops all later output. The short read sets `InOutRes`, the error flag of Turbo Pascal for files, to 100. Nothing clears it, and every later `Write` prints nothing. So `Ready to Close Data File` is missing, and `SPECT2.EXE` prints no sums. | both | yes, 65 and 7 cut files |
| The reader drops a last record with fewer than 6 bytes (2 for a short type), with no message. So an end-of-data record in the last 5 bytes prints no `[ EOD ]`. | both | yes |
| A record of length 0 gives an endless loop. The read moves 0 bytes, so the same record comes again. The lengths 1 to 4 make the reader take the next record from inside the head. | both | yes |
| The buffers on the stack (the memory for the local data of a procedure) have a fixed size and no length check. A record longer than 282 bytes (0x0A), 294 (0x5A) or 522 (0xEA, 0x6A, 0x6B) overwrites the return address (where the procedure goes back to). In `HWK2DAT.EXE` a long BOD record stops at the version test first. | both | no, code only |
| A spectrum record longer than 5446 bytes. `HWK2DAT.EXE` reads 5446 bytes and reads the rest as new records. `SPECT2.EXE` skips the whole record and drops the minute. | both | yes |
| The programs trust the length byte of a Pascal string. A string that runs past its record copies old bytes from memory. | both | no, code only |
| The output goes out in blocks of 128 bytes. On a hang the last part never reaches the file. | both | yes |
| The programs cannot open a read-only file. They open the file for read and write (`FileMode` = 2) and print `*** ERROR *** Cannot Open file `. | both | yes |
| `[TEXT ]` lines appear only before the first time record. The program drops all later text records. | HWK2DAT | yes |
| The last data row has no line end. `Ready to Close Data File` sits at its end. | HWK2DAT | yes |
| `[ EOD ]`, the bad-type line and a second `[BOD  ]` line land on the open data row. | HWK2DAT | yes |
| No argument or a second argument gives `*** ERROR *** Need to include data file name`. | HWK2DAT | yes |
| The program compares two-digit years as text. A window across the year 99 to 00 fails. The window `31dec99 23:58` to `01jan00 00:02` gives 0 minutes. | SPECT2 | yes |
| The loop stops at the first minute after the window, so it misses records out of time order. A record date with a lower-case month (`01jan00`) sorts after all months of its year, so it can stop the run. | SPECT2 | yes |
| Only the first spectrum after a time record counts. A BOD record between a time record and its spectrum drops that minute. | SPECT2 | yes |
| The table labels the lo-gain channel i as `i to i+1` keV/um, a width of 1. The `l` format says `0 to 1024 keV/um @ 1.5 keV/um`, a width of 1.5, but 1024 × 1.5 is 1536. These labels cannot all be right. | SPECT2 | yes, fixed text |
| The sums are signed 32-bit numbers. They wrap with no warning, so 0xFFFFFFFF + 0xFFFFFFFF prints `-2`, and 0x7FFFFFFF + 1 prints `-2147483648`. In format `l` a count wider than 9 characters runs into the next column. | SPECT2 | yes |
| The count of minutes has 16 bits. From 32768 minutes it prints a negative number. | SPECT2 | no, code only |
| The format must be lower-case. `T` gives the help text, but it works if a file named `T` is in the folder. | SPECT2 | yes |
| A wildcard (`*`) in the file name. The `spect2` line shows the found name, but the program opens the name with the `*`, and that fails. | SPECT2 | yes |
| The `Cannot Open file ` message prints argument 7, which is always empty. So the message never names the file. | SPECT2 | yes |
| A one-digit hour fails, so the example in the task text (`9:00`) does not run. | SPECT2 | yes, with `9:30` |

## Open points

These are guesses. Each one says what settles it.

1. **Why the short records do not sum to the dose of a data row in the flight files.** They do in
   `E1906211.222`, and over a whole flight file. The types 0x4A and 0x3A are not in our files. From their label
   they hold a dose equivalent. To settle it, find the rule by which the detector adds dose below its lowest
   channel.
2. **Byte 2 is a sequence counter.** It grows by 1 from record to record in all files. [data] The only break is at
   the start of the old file. Its first two text records carry RunId 0x66 and the numbers 103 and 104, and the BOD
   record starts again at 0 with RunId 0x5E. So the first two records seem to belong to the run before. To settle
   it, find more files of the old format.
3. **Unused bytes hold numbers.** Neither program reads offsets 18–19 of the time record or 327–328 of the spectrum
   record. To settle it, compare them with the row text, minute by minute.
4. **0xBA is the old spectrum record.** It fits the packing in all 389 records. [data] To settle it, get the output
   of the maker's own program for the old format.
5. **Hi-gain channel 255 is the overflow channel.** In every file the hi-gain sum equals the lo-gain sum (3917005 in
   `E1906211.222`, 251686 in `E0001011.200` and 88660 in the old copy). [data] This fits if channel 255 collects each
   event above the hi-gain range. It also backs point 4. We compared channel 255 with the lo-gain counts from
   25.5 keV/µm up: 350 against 334 events in `E0001011.200`, and 306 against 304 in the old file (there from
   25.0 keV/µm up). In `E1906211.222` it is 72134 against 87165, so there the two differ by 21 %.
6. **The width of a lo-gain channel.** The labels of `SPECT2.EXE` disagree (1 or 1.5 keV/µm). The detector
   writes the width into a text record of each file: `Table 2, for low gain 0 to 1536 kev/um 1.5 keV/um steps`
   in the E files, and `Table 2, for low gain 0 to 1023 kev/um 1 keV/um steps` in the old file. [data] So the
   label `i to i+1` fits the old detector, and `@ 1.5 keV/um` fits version 2.0. With these widths, the
   hi-gain and the lo-gain hold the same counts above 22.5 keV/µm (22.0 keV/µm in the old file), within 8 %,
   in all three files. [data] What is still open: the place of the alpha peak, because none of the three
   files has one.
7. **DOSBox-X acts like MS-DOS.** We assume this for short reads, the flush of the output at the end, read-only
   files and the file search of `SPECT2.EXE`. To settle it, run the programs once on real MS-DOS or on FreeDOS.
8. **A too-long record crashes the programs.** No run had a record that long. To settle it, run a made-up file.

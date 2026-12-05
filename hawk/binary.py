from pathlib import Path

import numpy as np

BEGIN_OF_DATA, TIME, TEXT, END_OF_DATA = 0x0A, 0x5A, 0xEA, 0xFF
ROW_PARTS = (0x6A, 0x6B)
SPECTRUM, OLD_SPECTRUM = 0x1A, 0xBA
ONE_VALUE = (0xAA, 0x9A, 0x4A, 0x3A)
WITH_LENGTH = (BEGIN_OF_DATA, TIME, TEXT, *ROW_PARTS, SPECTRUM, OLD_SPECTRUM)

RUN_ID_AT, SEQUENCE_AT, LENGTH_AT, CHECKSUM_AT, PAYLOAD_AT = 1, 2, 3, 5, 7
ONE_VALUE_LENGTH = 3
VERSION_AT, VERSION = 24, 2
LOCAL_TIME_AT, DATE_AT = 20, 29

CODES_AT, CODE_WORDS, COUNTS_AT = 7, 160, 329
BITS_OF_THE_CODES_IN_A_WORD = np.arange(14, -2, -2)
BYTES_OF_A_CODE = np.array([0, 1, 2, 4])
HI_GAIN_CHANNELS = 256


def length_of_the_record(data, start):
    kind = data[start]
    if kind in ONE_VALUE:
        return ONE_VALUE_LENGTH
    if kind not in WITH_LENGTH:
        raise SystemExit(f"damaged binary file: byte {start} holds {kind:02X}, and that is no record type")
    length = int.from_bytes(data[start + LENGTH_AT : start + CHECKSUM_AT], "little")
    if length < PAYLOAD_AT:
        raise SystemExit(f"damaged binary file: the record at byte {start} gives its length as {length} bytes")
    return length


def checksum(record):
    return (sum(record[:CHECKSUM_AT]) + sum(record[PAYLOAD_AT:])) & 0xFFFF


def check(record, start, sequence):
    if record[0] in ONE_VALUE:
        return sequence
    if checksum(record) != int.from_bytes(record[CHECKSUM_AT:PAYLOAD_AT], "little"):
        raise SystemExit(f"damaged binary file: the checksum of the record at byte {start} does not match")
    if record[0] != BEGIN_OF_DATA and sequence is not None and record[SEQUENCE_AT] != (sequence + 1) % 256:
        raise SystemExit(f"damaged binary file: the record at byte {start} breaks the sequence of the records")
    return record[SEQUENCE_AT]


def records(data):
    found, start, sequence = [], 0, None
    while start < len(data):
        if data[start] == END_OF_DATA:
            return found + [data[start:]]
        end = start + length_of_the_record(data, start)
        if end > len(data):
            raise SystemExit(f"damaged binary file: the record at byte {start} ends after the end of the file")
        sequence = check(data[start:end], start, sequence)
        found.append(data[start:end])
        start = end
    return found


def text(record, start=PAYLOAD_AT):
    return record[start + 1 : start + 1 + record[start]]


def with_checksum(record):
    return record[:CHECKSUM_AT] + checksum(record).to_bytes(2, "little") + record[PAYLOAD_AT:]


def as_version_2(record):
    if record[0] == BEGIN_OF_DATA and len(record) == VERSION_AT:
        length = (VERSION_AT + 1).to_bytes(2, "little")
        return with_checksum(record[:LENGTH_AT] + length + record[CHECKSUM_AT:] + bytes([VERSION]))
    if record[0] == OLD_SPECTRUM:
        return with_checksum(bytes([SPECTRUM]) + record[1:])
    return record


def read(path):
    return [as_version_2(record) for record in records(Path(path).read_bytes())]


def unpack(spectrum):
    words = np.frombuffer(spectrum, "<u2", CODE_WORDS, CODES_AT)
    codes = (words[:, None] >> BITS_OF_THE_CODES_IN_A_WORD) & 3
    sizes = BYTES_OF_A_CODE[codes.ravel()]
    ends = COUNTS_AT + np.cumsum(sizes)
    counts = [int.from_bytes(spectrum[end - size : end], "little") for size, end in zip(sizes, ends)]
    return np.array(counts[:HI_GAIN_CHANNELS]), np.array(counts[HI_GAIN_CHANNELS:])

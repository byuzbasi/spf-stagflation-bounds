"""Byte-stable CSV exports with controls against the four original result files."""

import csv
from fractions import Fraction as F
from hashlib import sha256
from io import StringIO

REFERENCE = {
    "transitions": "f97b063df1675066dec4c172d101bf53cc6a5aaca9e7a76f04e57e9cf342c46b",
    "summary": "9941a1c0933a505e20fe68246f44c0c1820b4a5a1d45376de5e951417ed5a43f",
    "breakdowns": "105affcfd058a3b000aac24e646b747d4e91a9e3c357d5f067c376a248818dea",
    "common": "d99da902723a76f35066838188042947abc7386bf60cb995163bec3a03b80aa3",
}


def csv_bytes(rows):
    buffer = StringIO(newline='')
    writer = csv.DictWriter(buffer, fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(
        {k: str(float(v) if isinstance(v, F) else v) for k, v in r.items()} for r in rows
    )
    return buffer.getvalue().encode('utf-8')


def encode(data):
    files = {name + '.csv': csv_bytes(rows) for name, rows in data.items()}
    for key, expected in REFERENCE.items():
        actual = sha256(files[key + '.csv']).hexdigest()
        if actual != expected:
            raise ValueError(f"Aggregate mismatch for {key}: {actual}")
    return files

"""Long matrix products summed the same way on every run (2026-12-26;
with DESIGN_SUM_PIECES=1, standing on).

A sum of many rounded numbers depends on the order they are added in. numpy hands `a @ b` to OpenBLAS, which cuts a long sum by the number of
threads and by a block length (256 or 512 rows) that a process takes when it starts. So one mesh gave one of two files, by the machine's setting
and now and then by the process: the last digits of the sum differed, and a later decision stood on a tie (screws._refined: a point as far from one
triangle as from the other).

product() cuts the sum itself, into pieces short enough that the library takes each one whole, and adds them from first to last. That doesn't make
the sum better or the ties go away; it makes the answer one answer.

It is used where a sum over many rows is first read by a decision (sixteen places, found by recording every product of a conversion). A sum over a
fixed few rows needs none.
"""
import os

SUM_PIECES = os.environ.get("DESIGN_SUM_PIECES") == "1"     # (2026-12-26, standing on) long products are summed in pieces of PIECE rows
PIECE = 256         # rows summed by the library in one go: the shorter of the two block lengths it was seen to take, so it cuts no piece


def product(a, b):
    """a @ b for two dense arrays; with the switch on, the same whatever the library's threads and block length."""
    n = b.shape[0]
    if not SUM_PIECES or n <= PIECE:
        return a @ b
    total = a[..., :PIECE] @ b[:PIECE]
    for i in range(PIECE, n, PIECE):
        total = total + a[..., i:i + PIECE] @ b[i:i + PIECE]
    return total

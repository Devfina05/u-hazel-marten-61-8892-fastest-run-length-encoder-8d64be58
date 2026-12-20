"""Fastest run-length encoder for one line of lowercase ASCII letters.

Reads the single ``<id>.in`` file in the input directory (``/input``,
or ``$MAKEFUN_INPUT_DIR`` under grade-local) and writes the encoding
to ``<id>.out`` in the output directory (``/output``, or
``$MAKEFUN_OUTPUT_DIR``).  Every maximal run of the same letter
becomes that letter followed by its decimal length, with no
separators: ``aaabbc`` -> ``a3b2c1``.

Speed notes (the bounty ranks correct entries by CPU time):

* The whole file is read as bytes and scanned once, iterating the
  bytes directly so each step yields a small int -- no decoding, no
  per-character string objects.
* ``_PAIR[letter][count]`` is a precomputed table of the finished
  output pieces (``b"a1"`` .. ``b"z19"``), so emitting a run is two
  list indexes and an append instead of a ``str(count)`` call, an
  encode and a concatenation.  Counts of 20 or more (rare in the
  graded shapes, whose short runs are at most 18 long) fall back to
  formatting the count directly.  The table covers only ``a``-``z``
  and counts below 20, so building it at start-up costs ~0.2 ms.
* Pieces are collected in a list and joined once, in C.
* No ``re`` import: importing it and compiling a pattern costs more
  than the regex saves on these inputs (measured locally), and a
  callback-per-run substitution loses to the plain loop whenever
  many runs are longer than one letter.
* One exception: when runs are long on average (a single 900,000
  letter run is the extreme), iterating every byte in Python loses
  to ``itertools.groupby``, whose grouping loop is C and which only
  pays Python-level work per run.  A 4 KiB sample at the head of the
  input estimates the average run length; above 8 letters per run
  the groupby path is used, otherwise the plain loop.  The sample
  scan costs ~0.15 ms and ``itertools`` is imported only on the
  groupby path.
"""

import os

# _PAIR[ord(letter)][count] -> b"<letter><count>" for counts 0..19.
# Rows outside a-z are empty tuples and are never indexed: the input
# is lowercase letters only.
_PAIR = [()] * 97 + [
    tuple(bytes((letter,)) + str(count).encode() for count in range(20))
    for letter in range(97, 123)
] + [()] * 133


def _encode_loop(data):
    """Plain single pass over the bytes; best when runs are short."""
    pair = _PAIR
    out = []
    append = out.append
    prev = data[0]
    count = 1
    for ch in data[1:]:
        if ch == prev:
            count += 1
        else:
            append(pair[prev][count] if count < 20
                   else bytes((prev,)) + str(count).encode())
            prev = ch
            count = 1
    append(pair[prev][count] if count < 20
           else bytes((prev,)) + str(count).encode())
    return b"".join(out)


def _encode_groupby(data):
    """itertools.groupby path; best when runs are long on average."""
    from itertools import groupby

    pair = _PAIR
    return b"".join(
        pair[letter][count] if (count := len(list(group))) < 20
        else bytes((letter,)) + str(count).encode()
        for letter, group in groupby(data)
    )


def encode(data):
    """Return the run-length encoding of ``data`` (lowercase bytes)."""
    if not data:
        return b""
    if len(data) > 8192:
        # Estimate the average run length from a 4 KiB head sample.
        runs = 0
        prev = -1
        for ch in data[:4096]:
            if ch != prev:
                runs += 1
                prev = ch
        if runs * 8 < 4096:
            return _encode_groupby(data)
    return _encode_loop(data)


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(input_dir)[0]
    with open(os.path.join(input_dir, name), "rb") as handle:
        data = handle.read()
    # Strip whatever line end the file carries (LF, CRLF or none) so
    # it is never counted as a run.
    data = data.rstrip(b"\r\n")
    stem = name[:-3] if name.endswith(".in") else name.rsplit(".", 1)[0]
    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, stem + ".out"), "wb") as handle:
        handle.write(encode(data))
        handle.write(b"\n")


if __name__ == "__main__":
    main()

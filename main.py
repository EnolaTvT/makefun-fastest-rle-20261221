"""Fastest run-length encoder for one line of lowercase letters.

Reads the only file in /input (<id>.in) and writes the encoding to
/output/<id>.out. Two paths, chosen by sampling how often a letter
repeats its predecessor:

* Sparse repeats (most runs have length 1): interleave every letter
  with '1' using slice assignment (C speed), find the few multi-letter
  runs from a bigint XOR of the input with itself shifted by one byte
  (a zero byte in the difference marks a repeated letter), and splice
  the corrected letter+count pairs into the interleaved output.
* Dense repeats: a tight byte loop that flushes each run through a
  prebuilt table of letter+digit pairs for counts below 10.

A line made of a single repeated letter is answered directly.
"""
import os

# PAIRS[(letter << 4) | count] == bytes([letter, digit]) for count 1..9.
PAIRS = [
    bytes([c, 48 + n]) if 97 <= c < 123 and 1 <= n < 10 else b""
    for c in range(128)
    for n in range(16)
]


def encode_sparse(s):
    n = len(s)
    buf = bytearray(b"1" * (n * 2))
    buf[0::2] = s
    # d[i] = s[i] ^ s[i+1] for i < n-1, and d[n-1] = s[n-1] (nonzero),
    # so a zero byte in d marks exactly the repeated letters.
    a = int.from_bytes(s, "little")
    d = (a ^ (a >> 8)).to_bytes(n, "little")
    if b"\x00" not in d:
        return bytes(buf)
    view = memoryview(buf)
    parts = []
    pos = 0
    i = d.find(b"\x00")
    while i != -1:
        j = i + 1
        while d[j] == 0:  # d[n-1] is the last letter, never zero
            j += 1
        length = j - i + 1
        parts.append(view[pos * 2 : i * 2])
        if length < 10:
            parts.append(PAIRS[(s[i] << 4) | length])
        else:
            parts.append(bytes((s[i],)) + str(length).encode())
        pos = j + 1
        i = d.find(b"\x00", j)
    parts.append(view[pos * 2 :])
    return b"".join(parts)


def encode_dense(s):
    out = bytearray()
    extend = out.extend
    pairs = PAIRS
    prev = s[0]
    count = 1
    for c in s[1:]:
        if c == prev:
            count += 1
        else:
            if count < 10:
                extend(pairs[(prev << 4) | count])
            else:
                extend(bytes([prev]) + str(count).encode())
            prev = c
            count = 1
    if count < 10:
        extend(pairs[(prev << 4) | count])
    else:
        extend(bytes([prev]) + str(count).encode())
    return bytes(out)


def encode(s):
    if not s:
        return b""
    if not s.strip(s[:1]):
        return s[:1] + str(len(s)).encode()
    if len(s) < 8192:
        return encode_dense(s)
    # Sample the start, middle and end: the fraction of sampled bytes
    # that repeat their predecessor decides the path. Sparse inputs
    # (alternating or random over many letters) sit near 0-0.04, dense
    # ones (few letters or short runs) well above 0.2.
    mid = len(s) // 2
    sample = s[:4096] + s[mid : mid + 4096] + s[-4096:]
    a = int.from_bytes(sample, "little")
    diff = (a ^ (a >> 8)).to_bytes(len(sample), "little")
    if diff.count(b"\x00") < len(sample) * 0.06:
        return encode_sparse(s)
    return encode_dense(s)


name = os.listdir("/input")[0]
with open("/input/" + name, "rb") as f:
    data = f.read()
if data.endswith(b"\n"):
    data = data[:-1]
    if data.endswith(b"\r"):
        data = data[:-1]
result = encode(data)
out_name = name[:-2] + "out" if name.endswith(".in") else name + ".out"
with open("/output/" + out_name, "wb") as f:
    f.write(result)

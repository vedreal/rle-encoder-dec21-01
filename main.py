import os

# Translate tables over the bytewise XOR of neighbouring letters:
# a zero byte marks a continuation of the current run, any other
# byte marks the start of a new run.
_MASK = b"\x00" + b"\xff" * 255   # start -> 0xff, continuation -> 0
_Z01 = b"\x01" + b"\x00" * 255    # continuation -> 1, start -> 0


def encode(s):
    n = len(s)
    if n == 0:
        return b""
    # One single run: sample first, verify in bulk only if it matches.
    if n > 64 and s[:64] == s[:1] * 64 and s[-64:] == s[:1] * 64 \
            and s[n // 2:n // 2 + 64] == s[:1] * 64:
        if s == s[:1] * n:
            return s[:1] + str(n).encode()
    x = int.from_bytes(s)
    if n <= 300000:
        d = (x ^ (x >> 8)).to_bytes(n)
        if b"\x00" not in d:
            out = bytearray(2 * n)
            out[::2] = s
            out[1::2] = b"1" * n
            return bytes(out)
        sm = d.translate(_MASK)
        smi = int.from_bytes(sm)
        z = int.from_bytes(d.translate(_Z01))
        pattern = int.from_bytes(b"1" * n)
    else:
        # Same masks built with SWAR arithmetic on the whole integer:
        # hz has the high bit set exactly in continuation bytes.
        di = x ^ (x >> 8)
        ones = int.from_bytes(b"\x01" * n)
        highs = ones << 7
        lows = ones * 127
        hz = ~(((di & lows) + lows) | di) & highs
        if not hz:
            out = bytearray(2 * n)
            out[::2] = s
            out[1::2] = b"1" * n
            return bytes(out)
        start01 = (highs ^ hz) >> 7
        z = ones - start01
        smi = start01 * 255
        sm = None
        pattern = ones * 49
    # c_k has byte 1 at position i iff the next k letters all continue
    # the run at i, i.e. iff that run is longer than k.  Summing the
    # c_k for k = 1..9 gives, per run start, min(run length, 10) - 1,
    # so pattern + total holds '1'..'9' for short runs and ':' (the
    # byte after '9') as a placeholder for runs of 10 or more.
    c1 = z << 8
    c = c1
    total = c1
    c9 = 0
    for k in range(2, 10):
        c = c1 & (c << 8)
        if not c:
            break
        total += c
        if k == 9:
            c9 = c
    # Keep letters and digits only at run starts, interleave the two
    # arrays, then delete the zero bytes left at continuations.
    out = bytearray(2 * n)
    out[::2] = (x & smi).to_bytes(n)
    out[1::2] = ((pattern + total) & smi).to_bytes(n)
    out = bytes(out).translate(None, b"\x00")
    if not c9:
        return out
    # Runs of 10+: replace each ':' placeholder with the exact length,
    # found from the distance to the next run start.
    if sm is None:
        sm = smi.to_bytes(n)
    comb = (c9 & smi).to_bytes(n)
    lengths = []
    pos = comb.find(b"\x01")
    while pos >= 0:
        nxt = sm.find(b"\xff", pos + 1)
        lengths.append((nxt if nxt >= 0 else n) - pos)
        pos = comb.find(b"\x01", pos + 1)
    parts = out.split(b":")
    res = [parts[0]]
    for length, part in zip(lengths, parts[1:]):
        res.append(str(length).encode())
        res.append(part)
    return b"".join(res)


def main():
    name = os.listdir("/input")[0]
    fd = os.open("/input/" + name, os.O_RDONLY)
    s = os.read(fd, 1000000)
    os.close(fd)
    if s.endswith(b"\n"):
        s = s[:-1]
        if s.endswith(b"\r"):
            s = s[:-1]
    out = encode(s)
    fd = os.open("/output/" + name[:-3] + ".out",
                 os.O_WRONLY | os.O_CREAT | os.O_TRUNC)
    written = os.write(fd, out)
    if written < len(out):
        view = memoryview(out)
        while written < len(out):
            written += os.write(fd, view[written:])
    os.close(fd)


main()

"""Shot-local timing for the 24 fps sections, excluding the animated opening."""

# shot-heads include the single legacy engineering-courtyard take
campus = [
    (65, 1, 64),
    (50, 65, 136),
    (65, 137, 180),
    (65, 181, 232),
    (65, 233, 312),
    (65, 313, 384),
    (65, 385, 448),
    (65, 449, 512),
    (51, 513, 552),
    (55, 553, 600),
]
ext = [
    (1, 1, 109),
    (2, 110, 170),
    (3, 171, 225),
    (4, 226, 307),
    (5, 308, 361),
    (6, 362, 443),
    (7, 444, 498),
    (8, 390, 443),
    (9, 553, 607),
    (10, 608, 661),
    (11, 662, 743),
    (12, 744, 798),
    (13, 799, 880),
    (14, 881, 934),
    (15, 935, 1016),
    (16, 1017, 1071),
    (17, 1072, 1126),
    (18, 1127, 1207),
]
end = [(65, 601, 664), (65, 665, 768)]
cuts = campus + ext + end
frames = [(i, f) for i, a, b in cuts for f in range(a, b + 1)]
assert len(frames) == 1975 and len(set(frames)) == 1975
info = {(i, f): (k + 1, a, b) for k, (i, a, b) in enumerate(cuts) for f in range(a, b + 1)}
presets = {i: [a, (a + b) // 2, b] for i, a, b in ext}


def filename(i, f):
    return "s%02d_%04d" % (i, f)


def ranges(i):
    return [(a, b) for j, a, b in cuts if i == j]


def expand(s):
    for x in s.split(","):
        if "-" in x:
            a, b = x.split("-")
            yield from range(int(a), int(b) + 1)
        else:
            yield int(x)

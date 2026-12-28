"""Preserve world, projection, lens, shutter and frame count. Tune only the depth of field."""

from atelier import ease, lerp


def focus(s, mode, table):
    a, b = {"tile": (137, 180), "desk": (385, 448), "pool": (181, 232)}[mode]
    d = s.camera.data
    for f in range(a, b + 1):
        old = table[str(f)]
        eye = old["world"]
        if mode == "desk":
            # Keep a visible sliver of focus on both the reading lamp and the nearer scales.
            pt = (0.161, -12.281, -379.203)
            aim = sum((eye[j][3] - pt[j]) * eye[j][2] for j in range(3))
            q = ease((f - 401.35) / 8.5)
            focal = lerp(aim, old["focus"], q)
            ap = lerp(6.84, old["fstop"], ease((f - 402) / 12))
        elif mode == "tile":
            focal = old["focus"]
            ap = 7.48
        else:
            pt = (-0.039, -125.782, 0.0027)
            aim = sum((eye[j][3] - pt[j]) * eye[j][2] for j in range(3))
            # A focus pull is nearly linear in optical power. Start on the leaf,
            # then travel to the virtual image in the centre of the pool.
            q = ease((f - 195) / 31)
            focal = 1 / lerp(1 / (aim * 0.999), 1 / 21.5, q)
            ap = lerp(18.85, 16.4, q)
        d.dof.focus_distance = focal
        d.dof.aperture_fstop = ap
        for name in ["dof.focus_distance", "dof.aperture_fstop"]:
            d.keyframe_insert(data_path=name, frame=f)
    for f in [a, a + 5, (a + b) // 2, b]:
        s.frame_set(f)
        print("OPTICS", f, round(d.dof.focus_distance, 5), round(d.dof.aperture_fstop, 3), flush=True)
    s.frame_set(a)

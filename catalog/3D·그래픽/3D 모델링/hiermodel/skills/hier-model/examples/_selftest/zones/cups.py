"""Self-test zone: build cups in the air, drop them onto the table with place_on."""


def build(ctx):
    for i, (x, y) in enumerate([(-0.25, 0.1), (0.0, -0.2), (0.2, 0.2)]):
        with ctx.group() as cup:
            ctx.lathe((x, y, 0.95), [(0.0, 0.0), (0.04, 0.0), (0.045, 0.09), (0.04, 0.09), (0.035, 0.008), (0.0, 0.008)],
                      mat="accent", verts=24, name="cup")
            ctx.torus((x + 0.05, y, 0.995), 0.022, 0.006, mat="accent", dir=(0, 1, 0), name="handle")
        dz = ctx.place_on(cup)
        assert dz < -0.1, f"cup {i} should have dropped ~0.19 m, moved {dz:.3f}"
        c = ctx.contact(cup)
        assert c["gap"] is not None and abs(c["gap"]) < 0.0015, f"cup {i} not on the table: {c}"
    hit = ctx.surface_top(0.0, 0.0)
    assert hit and abs(hit[0][2] - 0.76) < 0.003, f"table top should be at z 0.76, got {hit}"

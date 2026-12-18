"""Self-test finish pass: reads the table and cups zones, lays a dusty film over their tops."""


def build(ctx):
    top = ctx.find("table.top.*")
    assert len(top) == 1, f"find('table.top.*') -> {[o.name for o in top]}"
    cups = ctx.zone_parts("cups")
    assert len(cups) == 8, f"zone_parts('cups') -> {len(cups)} (3 cups + 3 handles + band + badge)"
    assert not ctx.find(zone="lamp_L"), "lamp_L is not a target of this pass and must not be visible"
    ctx.glaze(top, mat="dust", thickness=0.0006, coverage=0.7, up=0.5, name="dust")
    ctx.glaze(cups, mat="dust", thickness=0.0004, coverage=0.5, up=0.5, name="dust")

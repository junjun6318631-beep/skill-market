"""Left hind leg (the right legs mirror the legs_L group)."""
from shared import HIND, build_leg


def build(ctx):
    build_leg(ctx, HIND)

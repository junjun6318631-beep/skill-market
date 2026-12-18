"""Left front leg (the right legs mirror the legs_L group)."""
from shared import FRONT, build_leg


def build(ctx):
    build_leg(ctx, FRONT)

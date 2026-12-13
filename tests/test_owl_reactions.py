import random

import pytest

from somnowl.pet.owl import REACTIONS, SPRITES, TICK_MS, idle_delay_ticks, pick_idle, reaction_steps, sprite_side


def test_reduced_motion_drops_jump_keeps_frames():
    on, off = reaction_steps("startle", True), reaction_steps("startle", False)
    assert on[0][3] == 2 and all(step[3] == 0 for step in off)
    assert [s[:3] for s in on] == [s[:3] for s in off]


def test_reaction_frames_exist():
    for steps in REACTIONS.values():
        for name, i, _, _ in steps:
            for idx in ((0, 1) if i is None else (i,)):
                assert (SPRITES / f"owl_{name}_{idx}.png").exists()


def test_idle_delay_is_20_to_40_s():
    rng = random.Random(1)
    assert all(20_000 <= idle_delay_ticks(rng) * TICK_MS <= 40_000 for _ in range(200))


def test_pick_idle_looks_toward_far_mouse():
    rng = random.Random(2)
    left = {pick_idle(rng, -500, 64) for _ in range(50)}
    assert left == {"ruffle", "look_left"}
    near = {pick_idle(rng, 10, 64) for _ in range(50)}
    assert near == {"ruffle", "look_left", "look_right"}


@pytest.mark.parametrize("scale,dpr,phys", [
    (1, 1.0, 128), (2, 1.0, 256), (1, 1.25, 128), (2, 1.25, 256), (1, 1.5, 128), (2, 1.5, 384),
    (3, 1.25, 384), (3, 1.5, 512), (2, 2.0, 512), (1, 1.75, 128),
])
def test_sprite_side_whole_physical_pixels(scale, dpr, phys):
    side = sprite_side(scale, dpr)
    assert side * dpr == pytest.approx(phys)
    assert side <= 128 * scale + 1e-9  # never bigger than the layout box

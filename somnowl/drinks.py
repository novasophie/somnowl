"""Typical caffeine content per serving (mg). Approximate; real drinks vary a lot.

Values follow EFSA's 2015 caffeine opinion where available and product
labels otherwise (Club-Mate: 20 mg/100 ml).
"""

DRINKS: list[tuple[str, float]] = [
    ("Espresso (single)", 80),
    ("Filter coffee (200 ml)", 90),
    ("Black tea (220 ml)", 50),
    ("Green tea / matcha latte", 45),
    ("Club-Mate (500 ml)", 100),
    ("Energy drink (250 ml)", 80),
    ("Energy drink (500 ml)", 160),
    ("Cola (330 ml)", 32),
]

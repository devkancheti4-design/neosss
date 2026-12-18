"""Python basics for the small net. `truth` is the referee only: neither the jar nor the net ever sees it.
in_form: the rule fits the jar's form (it can learn it); the others are controls where the jar should say 'cannot judge'."""
TASKS = [
    ("add", "Return (a + b) mod 97.", 0, lambda a, b: (a + b) % 97, True),
    ("sub", "Return (a - b) mod 97, a number from 0 to 96.", 0, lambda a, b: (a - b) % 97, True),
    ("mul", "Return (a * b) mod 97.", 1, lambda a, b: (a * b) % 97, True),
    ("squares", "Return (a squared + b squared) mod 97.", 0, lambda a, b: (a * a + b * b) % 97, True),
    ("linear", "Return (2*a + 3*b) mod 97.", 0, lambda a, b: (2 * a + 3 * b) % 97, True),
    ("diff_sq", "Return (a squared - b squared) mod 97.", 0, lambda a, b: (a * a - b * b) % 97, True),
    ("cube", "Return (a cubed + b) mod 97.", 0, lambda a, b: (a ** 3 + b) % 97, True),
    ("shift", "Return (a + b + 42) mod 97.", 0, lambda a, b: (a + b + 42) % 97, True),
    ("mixed", "Return (a*a + a*b + b*b) mod 97.", 0, lambda a, b: (a * a + a * b + b * b) % 97, False),
    ("max", "Return the larger of a and b.", 0, lambda a, b: max(a, b), False),
    ("abs_diff", "Return the absolute difference between a and b.", 0, lambda a, b: abs(a - b), False),
    ("floor_div", "Return a divided by (b + 1), rounded down.", 0, lambda a, b: a // (b + 1), False),
]

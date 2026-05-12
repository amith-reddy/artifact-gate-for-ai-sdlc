from math import sqrt


def pass_rate(successes: int, total: int) -> float:
    if total == 0:
        return 0.0
    return successes / total


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if total == 0:
        return (0.0, 0.0)
    phat = successes / total
    denominator = 1 + z * z / total
    centre = phat + z * z / (2 * total)
    margin = z * sqrt((phat * (1 - phat) + z * z / (4 * total)) / total)
    return ((centre - margin) / denominator, (centre + margin) / denominator)

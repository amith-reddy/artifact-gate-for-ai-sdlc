from collections import Counter


def cohen_kappa(left: list[int], right: list[int]) -> float:
    if len(left) != len(right):
        raise ValueError("Rating vectors must have the same length")
    if not left:
        return 0.0
    if left == right:
        return 1.0

    total = len(left)
    observed_agreement = (
        sum(left_score == right_score for left_score, right_score in zip(left, right)) / total
    )

    left_counts = Counter(left)
    right_counts = Counter(right)
    categories = set(left_counts) | set(right_counts)
    expected_agreement = sum(
        (left_counts[category] / total) * (right_counts[category] / total)
        for category in categories
    )

    if expected_agreement == 1.0:
        return 0.0

    return round((observed_agreement - expected_agreement) / (1 - expected_agreement), 4)

"""Compare two independent groups: Welch's t-test and Cohen's d, without extra packages.

Example:
    python two_groups.py --a=1.1,2.3,1.9 --b=2.8,3.1,2.2
"""
import argparse
import math
import sys

SMALL = 0.2   # fact: small
MEDIUM = 0.5  # fact: medium
LARGE = 0.8   # fact: large


def mean(values):
    return sum(values) / len(values)


def variance(values):
    """Sample variance (divided by n - 1)."""
    centre = mean(values)
    return sum((x - centre) ** 2 for x in values) / (len(values) - 1)


def welch(a, b):
    """Return Welch's t and its degrees of freedom."""
    part_a = variance(a) / len(a)
    part_b = variance(b) / len(b)
    t = (mean(a) - mean(b)) / math.sqrt(part_a + part_b)
    df = (part_a + part_b) ** 2 / (part_a ** 2 / (len(a) - 1) + part_b ** 2 / (len(b) - 1))
    return t, df


def cohens_d(a, b):
    """Difference of the means in units of the pooled standard deviation."""
    pooled = ((len(a) - 1) * variance(a) + (len(b) - 1) * variance(b)) / (len(a) + len(b) - 2)
    return (mean(a) - mean(b)) / math.sqrt(pooled)


def beta_fraction(a, b, x):
    """Continued fraction for the incomplete beta function (Lentz's method)."""
    tiny = 1e-30
    c = 1.0
    d = 1 - (a + b) * x / (a + 1)
    if abs(d) < tiny:
        d = tiny
    d = 1 / d
    result = d
    for m in range(1, 300):
        for step in (
            m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)),
            -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1)),
        ):
            d = 1 + step * d
            if abs(d) < tiny:
                d = tiny
            c = 1 + step / c
            if abs(c) < tiny:
                c = tiny
            d = 1 / d
            result *= d * c
        if abs(d * c - 1) < 1e-12:
            break
    return result


def incomplete_beta(a, b, x):
    """Regularised incomplete beta function."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log(1 - x)
    )
    if x < (a + 1) / (a + b + 2):
        return front * beta_fraction(a, b, x) / a
    return 1 - front * beta_fraction(b, a, 1 - x) / b


def two_sided_p(t, df):
    return incomplete_beta(df / 2, 0.5, df / (df + t * t))


def describe_effect(d):
    """Words from Cohen (1988)."""
    size = abs(d)
    if size < SMALL:
        return "very small"
    if size < MEDIUM:
        return "small"
    if size < LARGE:
        return "medium"
    return "large"


def read_numbers(text):
    values = [float(part) for part in text.split(",")]
    if len(values) < 2:
        raise ValueError("each group needs at least two values")
    return values


def main():
    parser = argparse.ArgumentParser(description="Welch's t-test and Cohen's d")
    parser.add_argument("--a", required=True, help="first group, separated by commas")
    parser.add_argument("--b", required=True, help="second group, separated by commas")
    args = parser.parse_args()
    try:
        a = read_numbers(args.a)
        b = read_numbers(args.b)
        if variance(a) + variance(b) == 0:
            raise ValueError("all values are the same, so there is no spread to compare")
    except ValueError as problem:
        sys.exit(f"Error: {problem}")
    t, df = welch(a, b)
    d = cohens_d(a, b)
    print(f"Mean difference: {mean(a) - mean(b):.4f}")
    print(f"t: {t:.4f}")
    print(f"df: {df:.3f}")
    print(f"p value: {two_sided_p(t, df):.5f}")
    print(f"Cohen's d: {d:.3f}")
    print(f"Effect size: {describe_effect(d)}")


if __name__ == "__main__":
    main()

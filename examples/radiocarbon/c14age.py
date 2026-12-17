"""Conventional radiocarbon age from a measured F14C value.

Example:
    python c14age.py --f14c=0.583 --error=0.0012 --modern-carbon=10
"""
import argparse
import math
import sys

LIBBY_MEAN_LIFE = 8033      # fact: libby
CAMBRIDGE_MEAN_LIFE = 8267  # fact: cambridge
PRESENT = 1950              # fact: present
OLDEST_AGE = 50000          # fact: limit


def remove_modern_carbon(f14c, error, percent):
    """Take out `percent` of modern carbon (F14C = 1) from the measurement."""
    if percent < 0 or percent >= 100:
        raise ValueError("modern carbon must be at least 0 and less than 100 percent")
    share = percent / 100
    clean = (f14c - share) / (1 - share)
    return clean, error / (1 - share)


def radiocarbon_age(f14c):
    """Conventional age in years before 1950 (Libby mean life)."""
    if f14c <= 0:
        raise ValueError("F14C must be greater than 0")
    return -LIBBY_MEAN_LIFE * math.log(f14c)


def age_uncertainty(f14c, error):
    """One-sigma uncertainty of the age in years."""
    if error < 0:
        raise ValueError("the error cannot be negative")
    return LIBBY_MEAN_LIFE * error / f14c


def delta_14c(f14c, year):
    """D14C in permil, corrected for decay between 1950 and the year of measurement."""
    return (f14c * math.exp((PRESENT - year) / CAMBRIDGE_MEAN_LIFE) - 1) * 1000


def describe_age(age):
    if age > OLDEST_AGE:
        return f"> {OLDEST_AGE} years"
    if age < 0:
        return "modern (after 1950)"
    return f"{age:.0f} years"


def main():
    parser = argparse.ArgumentParser(description="Conventional radiocarbon age from F14C")
    parser.add_argument("--f14c", type=float, required=True)
    parser.add_argument("--error", type=float, required=True)
    parser.add_argument("--modern-carbon", type=float, default=0, help="contamination in percent")
    parser.add_argument("--year", type=float, help="year of measurement, for D14C")
    args = parser.parse_args()
    try:
        f14c, error = remove_modern_carbon(args.f14c, args.error, args.modern_carbon)
        age = radiocarbon_age(f14c)
        uncertainty = age_uncertainty(f14c, error)
    except ValueError as problem:
        sys.exit(f"Error: {problem}")
    print(f"F14C: {f14c:.4f}")
    print(f"Radiocarbon age: {describe_age(age)}")
    print(f"Uncertainty: {uncertainty:.1f} years")
    if args.year is not None:
        print(f"D14C: {delta_14c(f14c, args.year):.1f} permil")


if __name__ == "__main__":
    main()

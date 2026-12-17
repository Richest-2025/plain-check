"""Prepare laboratory solutions: how much to weigh, how much stock to dilute.

Examples:
    python solution.py weigh --substance=NaCl --conc="150 mM" --volume="500 mL"
    python solution.py dilute --stock="2 M" --conc="50 mM" --volume="100 mL"
"""
import argparse
import sys

MOLAR_MASS = {          # grams per mole
    "NaCl": 58.44,      # fact: nacl
    "KCl": 74.55,       # fact: kcl
    "CaCl2": 110.98,    # fact: cacl2
    "glucose": 180.16,  # fact: glucose
    "Tris": 121.14,     # fact: tris
}
SMALLEST_VOLUME_UL = 2  # fact: smallest

TO_MOLAR = {"M": 1, "mM": 1e-3, "uM": 1e-6}
TO_LITRES = {"L": 1, "mL": 1e-3, "uL": 1e-6}


def read_quantity(text, units):
    """Turn text such as '250 mL' into a number in the base unit."""
    parts = text.split()
    if len(parts) != 2 or parts[1] not in units:
        raise ValueError(f"write a number and a unit ({', '.join(units)}), not '{text}'")
    value = float(parts[0])
    if value <= 0:
        raise ValueError(f"'{text}' must be greater than zero")
    return value * units[parts[1]]


def mass_to_weigh(substance, molar, litres):
    """Mass in grams for a solution of the given concentration and volume."""
    if substance not in MOLAR_MASS:
        raise ValueError(f"no molar mass for '{substance}'")
    return molar * litres * MOLAR_MASS[substance]


def stock_volume(stock, target, litres):
    """Volume of stock in litres (C1 x V1 = C2 x V2)."""
    if target > stock:
        raise ValueError("the target is stronger than the stock")
    return target * litres / stock


def show_volume(litres):
    if litres >= 1:
        return f"{litres:.3f} L"
    if litres >= 1e-3:
        return f"{litres * 1000:.2f} mL"
    return f"{litres * 1e6:.2f} uL"


def show_mass(grams):
    if grams >= 1:
        return f"{grams:.3f} g"
    return f"{grams * 1000:.2f} mg"


def main():
    parser = argparse.ArgumentParser(description="Prepare laboratory solutions")
    parser.add_argument("mode", choices=["weigh", "dilute"])
    parser.add_argument("--substance")
    parser.add_argument("--stock")
    parser.add_argument("--conc", required=True)
    parser.add_argument("--volume", required=True)
    args = parser.parse_args()
    try:
        molar = read_quantity(args.conc, TO_MOLAR)
        litres = read_quantity(args.volume, TO_LITRES)
        if args.mode == "weigh":
            print(f"Mass to weigh: {show_mass(mass_to_weigh(args.substance, molar, litres))}")
        else:
            needed = stock_volume(read_quantity(args.stock or "", TO_MOLAR), molar, litres)
            print(f"Stock solution: {show_volume(needed)}")
            print(f"Water to add: {show_volume(litres - needed)}")
            if needed < SMALLEST_VOLUME_UL * 1e-6:
                print("Warning: this volume is too small to pipette well; dilute in two steps")
    except ValueError as problem:
        sys.exit(f"Error: {problem}")


if __name__ == "__main__":
    main()

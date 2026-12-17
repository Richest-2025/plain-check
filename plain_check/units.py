"""A small unit table: enough to compare '314 mL' with '0.314 L'."""

# unit: (kind, size in the base unit of that kind)
UNITS = {
    "kg": ("mass", 1e3), "g": ("mass", 1.0), "mg": ("mass", 1e-3), "ug": ("mass", 1e-6), "ng": ("mass", 1e-9),
    "l": ("volume", 1.0), "dl": ("volume", 1e-1), "ml": ("volume", 1e-3), "ul": ("volume", 1e-6),
    "km": ("length", 1e3), "m": ("length", 1.0), "cm": ("length", 1e-2), "mm": ("length", 1e-3), "nm": ("length", 1e-9),
    "s": ("time", 1.0), "min": ("time", 60.0), "h": ("time", 3600.0), "day": ("time", 86400.0),
    "days": ("time", 86400.0), "hours": ("time", 3600.0), "minutes": ("time", 60.0), "seconds": ("time", 1.0),
    "year": ("years", 1.0), "years": ("years", 1.0),
    "mol": ("amount", 1.0), "mmol": ("amount", 1e-3), "umol": ("amount", 1e-6),
    "%": ("share", 1e-2), "permil": ("share", 1e-3), "ppm": ("share", 1e-6),
}
# Capital M is molar, small m is metre, so these are looked up with their capitals.
MOLAR = {"M": 1.0, "mM": 1e-3, "uM": 1e-6, "nM": 1e-9}


def _one(text):
    if text in MOLAR:
        return {"amount": 1, "volume": -1}, MOLAR[text]
    if text.lower() in UNITS and text not in ("Mg", "MG"):
        kind, size = UNITS[text.lower()]
        return {kind: 1}, size
    return None


def parse(text):
    """Return (dimensions, size) for units such as 'mg/L', or None if unknown."""
    text = (text or "").strip().replace("µ", "u").replace("μ", "u").replace("‰", "permil")
    dimensions, size = {}, 1.0
    for position, part in enumerate(text.split("/")):
        found = _one(part.strip())
        if found is None:
            return None
        power = 1 if position == 0 else -1
        for kind, count in found[0].items():
            dimensions[kind] = dimensions.get(kind, 0) + power * count
        size *= found[1] ** power
    return {k: v for k, v in dimensions.items() if v}, size


def factor(from_unit, to_unit):
    """Number to multiply by to go from one unit to the other; None if they do not fit."""
    if from_unit.strip() == to_unit.strip():
        return 1.0
    a, b = parse(from_unit), parse(to_unit)
    if a is None or b is None or a[0] != b[0]:
        return None
    return a[1] / b[1]

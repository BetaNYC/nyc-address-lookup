"""Extra readings for liquor-license text Geosupport can't read as written. make_input.py adds
each one as a "parts" row (house number, street, rule); score.py keeps a reading only if it lands
within 1,000 ft of the license's own point, or the license has no point to check.

  python tests/fixes.py   # self-check"""
import re

# ponytail: hand list of names Geosupport knows a place by (checked on 26.4.0, 2026-12-09).
# Add a row when a new place turns up in the leftovers.
ALIAS = [
    (r"\bJFK\b|KENNEDY", lambda t: [f"JFK TERMINAL {m[1]}"] if (m := re.search(r"TERM(?:INAL)?\.?\s*(\d)", t)) else ["JFK AIRPORT"]),
    (r"LA ?GUARDIA|HEADHOUSE", lambda t: ["LAGUARDIA AIRPORT"]),
    (r"\bPENN\b(?!SYLVANIA)", lambda t: ["PENN STATION"]),
    (r"GRAND CENTRAL", lambda t: ["GRAND CENTRAL TERMINAL"]),
    (r"\bPIER (\d+)", lambda t: [f"PIER {re.search(r'PIER (\d+)', t)[1]}"]),
    (r"PETER MINUIT", lambda t: ["PETER MINUIT PLAZA"]),
    (r"FLATIRON", lambda t: ["FLATIRON BUILDING"]),
    (r"FLUSHING MEADOWS", lambda t: ["FLUSHING MEADOWS CORONA PARK"]),
]
# Short forms and junk the normalizer doesn't know.
WORDS = [(r"\bADAM CL\w* P\w*(?: JR\.?)?(?: B[A-Z]*)?$", "ADAM CLAYTON POWELL JR BOULEVARD"),
         (r"\bAVE OF THE AMRCS\b", "AVENUE OF THE AMERICAS"), (r"\bFR CAPODANNO ?BLVD.*", "FATHER CAPODANNO BOULEVARD"),
         (r"\b1TH\b", "1ST"), (r"\b23TH\b", "23RD"), (r"\bBROADWAYSTORE.*", "BROADWAY"), (r"\s+LLC$", " ST"),
         (r"\bMEMORAL\b", "MEMORIAL"), (r"\bROCKAWWAY\b", "ROCKAWAY"),
         (r"[-\s]*\b(\d+(ST|ND|RD|TH)|GROUND)\s*(FL|FLR|FLOOR)\b.*$", ""), (r",\s*$", "")]


def readings(text, boro):
    """[(house number, street, rule)] to try after the text as written fails."""
    t = re.sub(r"\s+", " ", text.upper()).strip()
    out = [("", name, "place alias") for pat, fn in ALIAS if re.search(pat, t) for name in fn(t)][:2]
    for p, r in WORDS:
        t = re.sub(p, r, t).strip()
    m = re.match(r"^([\d\s,&/A-Z-]+?)\s+((?:[NSEW]\s)?\d*[A-Z].*|\d+(?:ST|ND|RD|TH)\b.*)$", t)
    nums = re.findall(r"\d+", m[1]) if m else []
    if not nums:
        return out
    street, forms = m[2], []
    if boro == "4" and len(nums) >= 2 and len(nums[0]) <= 3:
        forms.append(f"{nums[0]}-{nums[1]}")  # Queens 110-40/44 -> 110-40
    if boro == "4" and len(nums) == 1 and len(nums[0]) in (4, 5):
        forms.append(f"{nums[0][:-2]}-{nums[0][-2:]}")  # Queens 8312 GRAND -> 83-12
    if boro != "4" and re.fullmatch(r"\d+ \d+", m[1].strip()):
        forms.append(nums[0] + nums[1])  # Brooklyn 111 10 FLATLANDS -> 11110
    forms.append(nums[0])  # first number of a range; drops a letter (1343-D -> 1343)
    return out + [(f, street, "cleanup") for f in dict.fromkeys(forms)]


if __name__ == "__main__":
    assert readings("JFK INTL AIRPT TERM 7 SPACE F5", "4")[0] == ("", "JFK TERMINAL 7", "place alias")
    assert ("110-40", "QUEENS BLVD", "cleanup") in readings("110-40/44/46 QUEENS BLVD", "4")
    assert ("83-12", "GRAND AVE", "cleanup") in readings("8312 GRAND AVE", "4")
    assert ("11110", "FLATLANDS AVE", "cleanup") in readings("111 10 FLATLANDS AVE", "3")
    assert ("1343", "OGDEN AVE", "cleanup") in readings("1343-D Ogden Ave", "2")
    assert ("193", "HENRY STREET", "cleanup") in readings("193 HENRY STREET- 1ST FLOOR", "1")
    assert ("2570", "ADAM CLAYTON POWELL JR BOULEVARD", "cleanup") in readings("2570 ADAM CLYTN PWL JR BL", "1")
    assert readings("CORNER OF A AND B", "1") == []
    print("ok")

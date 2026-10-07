"""
utils:

Rules:
- 

Other conventions:
- Building numbers instead of name
"""

# IMPORTS
import numpy as np
import pandas as pd
import re

# ---------------------------------------------------------------- timetable
SUBJECT_ABBREVIATIONS = {
    "Nanobiology": "NB",
    "Molecular Science & Technology": "MST",
    "Life Science Technology": "LST",
    "Klinische Technologie": "KT",
    "Technische Natuurkunde": "TN",
    "Applied Earth Sciences": "AES",
    "Civil Engineering": "CE",
    "Econometrics": "ECON",
}

YEAR_PAREN = r"\(\d{4}/\d{4}\)"
GROUP = r"\b(?:Groep|Group|Gr)\.?[\s\-]*0*(\d+|[A-Za-z]\d*)\b"  # Gr1, Group-04, Gr. A1, group A
GROUP_G = r"\bG0*(\d+)\b"                                      # G001
YEAR = r"\b(?:Y|BSc)([123])\b|\bJaar\s+([123])\b"              # Y1, BSc1, Jaar 1


# ---------------------------------------------------------------- building
def _contains(series, text, case=False, regex=False):
    return series.str.contains(text, case=case, na=False, regex=regex)


def add_building(df):
    """Add a 'Building' column (as string) from 'Location(s)', with manual corrections."""
    df = df.copy()
    loc, desc, note = df["Location(s)"], df["Description"], df["Note"]

    df["Building"] = (
        pd.to_numeric(loc.str.extract(r"\((\d+)")[0], errors="coerce")
        .astype("Int64")
        .astype("string")
    )

    # Werktuigkundig Ontwerpproject without a booked room
    mask = (loc.isna() | _contains(loc, "Still to Book")) & _contains(
        desc, "Werktuigkundig Ontwerpproject"
    )
    df.loc[mask, "Building"] = "34"
    df.loc[mask, "Location(s)"] = "Werktuigkundig Ontwerpproject (34)"

    mask = desc.eq("Domeinen markt")
    df.loc[mask, "Building"] = "20"
    df.loc[mask, "Location(s)"] = "Domeinen markt (20)"

    # Location text -> building (later rules override earlier ones)
    loc = df["Location(s)"]
    df.loc[_contains(loc, "X-Sports Hall"), "Building"] = "37"
    for text in ["UL", "LIPS", "LUMC", "Erasmus MC", "EMC-"]:
        df.loc[_contains(loc, text, case=True), "Building"] = "0"
    df.loc[_contains(loc, "online"), "Building"] = "0"

    df.loc[desc.eq("Basic Laboratory Skills Course - Herkansing"), "Building"] = "0"

    # Note -> building
    df.loc[_contains(note, "nmc"), "Building"] = "34"
    df.loc[_contains(note, "aula"), "Building"] = "20"
    df.loc[_contains(note, "rotterdam"), "Building"] = "0"

    # Description -> building
    df.loc[_contains(desc, "Locatie: X1"), "Building"] = "37"
    for title in [
        "Huis en verankering in het landschap",
        "Activities by Hooke",
        "PS Civiel Symposium",
    ]:
        df.loc[desc.eq(title), "Building"] = "0"

    no_room = _contains(df["Location(s)"], "No Room")
    df.loc[_contains(desc, "Inleidend practicum 2") & no_room, "Building"] = "22"
    df.loc[_contains(desc, "LST en Maatschappij") & no_room, "Building"] = "0"
    df.loc[_contains(desc, "Vorm en overdracht - Inleveren"), "Building"] = "8"

    return df


# ---------------------------------------------------------------- datetimes
def add_datetimes(df):
    """Add 'Start Datetime' and 'End Datetime' columns."""
    df = df.copy()
    df["Start Datetime"] = pd.to_datetime(
        df["Start date"].astype(str) + " " + df["Start time"].astype(str),
        format="%Y-%m-%d %H:%M",
    )
    df["End Datetime"] = pd.to_datetime(
        df["End date"].astype(str) + " " + df["End time"].astype(str),
        format="%Y-%m-%d %H:%M",
    )
    return df

# ---------------------------------------------------------------- student sets
def _tokens(text):
    return re.sub(r"[\s\-]+", " ", text).strip()


def _origin(part):
    """Origin programme in a transition programme: drop BSc/programme, abbreviate."""
    part = re.sub(r"^BSc\s+", "", part.strip())
    part = re.sub(r"\s*programme$", "", part)
    return SUBJECT_ABBREVIATIONS.get(part, part).replace(" ", "-")


def clean_one_student_set(value):
    """Convert one student set to the naming convention."""
    value = value.strip()

    # Double bachelor: EEMCS-Dubbele BSc TW/TN 1e jaar -> EEMCS-TW/TN-Y1
    m = re.match(r"^([A-Z]{2,5})-Dubbele BSc (\S+) (\d)e jaar", value)
    if m:
        return f"{m.group(1)}-{m.group(2)}-Y{m.group(3)}"

    # Transition programme: WO schakelprogramma AM (vanaf BSc CT, AES) -> WO-TRANS-AM-CT/AES
    m = re.match(
        rf"^(HBO|WO) schakelprogramma (.+?)(?: \(vanaf (.+?)\)| vanaf (\S+))?(?: {YEAR_PAREN})?$",
        value,
    )
    if m:
        level, target, origin1, origin2 = m.groups()
        origin = origin1 or origin2
        out = f"{level}-TRANS-{_tokens(target).replace(' ', '-')}"
        if origin:
            out += "-" + "/".join(_origin(p) for p in origin.split(","))
        return out

    # Bridging: ME-Bridge-BME from WO-A -> ME-BRIDG-BME-WO-A
    m = re.match(rf"^([A-Z]{{2,5}})-Bridg(?:e|ing)[\s\-]+(.+?)(?: {YEAR_PAREN})?$", value)
    if m:
        rest = re.sub(r"\bfrom\b", " ", m.group(2))
        return f"{m.group(1)}-BRIDG-" + "-".join(rest.split())

    # Master: AS-Master Nanobiology -> AS-NB
    m = re.match(rf"^([A-Z]{{2,5}})[\s\-]+Master[\s\-]+(.+?)(?: {YEAR_PAREN})?$", value)
    if m:
        subject = _tokens(m.group(2))
        return f"{m.group(1)}-{SUBJECT_ABBREVIATIONS.get(subject, subject)}"

    # Standard: [faculty]-[programme]-Y[n]-[Gr]
    year_match = re.search(YEAR, value)
    if not year_match:
        return value
    year = f"Y{year_match.group(1) or year_match.group(2)}"

    ab_match = re.match(r"([A-Z]{2,5})\b", value)
    ab = ab_match.group(1) if ab_match else None

    group_match = re.search(GROUP, value, re.IGNORECASE) or re.search(GROUP_G, value)
    group = f"Gr{group_match.group(1).upper()}" if group_match else None

    # Remove everything that is not the programme; what remains is the programme
    rest = value[ab_match.end():] if ab_match else value
    rest = re.sub(YEAR_PAREN, " ", rest)
    rest = re.sub(GROUP, " ", rest, flags=re.IGNORECASE)
    rest = re.sub(GROUP_G, " ", rest)
    rest = re.sub(YEAR, " ", rest)
    rest = re.sub(r"\b(?:BSc|Bachelor)\b", " ", rest, flags=re.IGNORECASE)
    subject = _tokens(rest)
    subject = SUBJECT_ABBREVIATIONS.get(subject, subject)

    return "-".join(p for p in (ab, subject, year, group) if p)


def split_sets(cell):
    """Split on commas, but not inside parentheses."""
    return [p.strip() for p in re.split(r",\s*(?![^()]*\))", cell) if p.strip()]


def clean_student_set(value):
    """Clean all student sets in one cell."""
    if pd.isna(value):
        return value
    cleaned = [clean_one_student_set(p) for p in split_sets(str(value))]
    return ", ".join(dict.fromkeys(cleaned))


def add_cleaned_student_sets(df):
    """Add the 'Student set(s) cleaned' column."""
    df = df.copy()
    df["Student set(s) cleaned"] = df["Student set(s)"].apply(clean_student_set)
    return df


def timetable(path):
    """Load the timetable csv and add Building, datetimes and cleaned student sets."""
    df = pd.read_csv(path)
    df = add_building(df)
    df = add_datetimes(df)
    return add_cleaned_student_sets(df)


def function_name_simonas():
    return

def function_name_twan():
    return

def function_name_dani():
    return

def timetable():
    return


if __name__ == "__main__":
    ## Test the code here! but remove afterwards
    debug = True
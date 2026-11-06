"""
utils:

Rules:
- 

Other conventions:
- Building numbers instead of name
"""

# IMPORTS
from typing import Any
import math
import pandas as pd
from datetime import datetime, timedelta, time, date
import re
import numpy as np
from tqdm import tqdm
import matplotlib.pyplot as plt

# Simplyfying the subject names to abbreviations, further used in the student set naming convention
SUBJECT_ABBREVIATIONS = {
    "Nanobiology": "NB",
    "Molecular Science & Technology": "MST",
    "Life Science Technology": "LST",
    "Klinische Technologie": "KT",
    "Technische Natuurkunde": "TN",
    "Applied Earth Sciences": "AES",
    "Civil Engineering": "CE",
    "Econometrics": "ECON",
    "Environmental Engineering": "EE",
    "Chemical Engineering": "ChE",
    "Physics for Instrumentation": "PI",
    "Technical Medicine": "TM",
    "Structure and Aesthetics": "SA",
    "Transport, Infrastructure & Logistics": "TIL",
    "Transport Infrastructure & Logistics": "TIL",   # same name, after _tokens removed the comma
    "Software Engineering": "SE",
    "Computer Architecture": "CA",
    "Applied Physics": "AP",
    "Computer Systems": "CompSys",
    "Cyber Security": "CybSec",
    "Urban Heat & Economics": "UHEco",
    "Urban Heat & Electricity": "UHElec",
}

# Loose words that are replaced by abbreviations in the middle of a name
WORD_ABBREVIATIONS = {
    "landschapsarchitectuur": "Lndscharch",
    "stadsmorfologie": "StdMorf",
    "bioinformatics": "BI",
    "architecture": "Arch",
    "cultuurhistorie": "CH",
    "networking": "Netw",
    "algorithmics": "Algo",
    "milieutechniek": "Mt",
    "software": "Sw",
    "stochastics": "Stch",
    "convergence": "Conv",
    "without": "excl",
}
MAPPED_VALUES = set(WORD_ABBREVIATIONS.values())
 
# Faculties whose student sets are all master tracks, even without "Master"/"MSc" in the name
DEFAULT_MSC = {"AP"}
# Optional: put a faculty in front of a programme, e.g. {"EE": "EEMCS", "LST": "AS", "TN": "AS"}
FACULTY_OF = {}
 
YEAR_PAREN = r"\(\d{4}/\d{4}\)"
YEAR_END = re.compile(r"\(\d{4}/\d{4}\)\s*$")             # a student set ends with its academic year
CODE_PAREN = r"\(\d{3}\)"                                 # (102), (202): course codes to drop
GROUP = (r"\b(?:Groep|Group)\.?[\s\-]*0*(\d+|(?-i:[A-Z]{1,3})\d*)\b"
         r"|\bGr\.?[\s\-]*0*(\d+|[A-Za-z]\d*)\b")        # Gr1, Group-04, Gr. A1, group A
GROUP_G = r"\bG0*(\d+[A-Za-z]?)(?:-(\d))?\b"              # G1 / G2a / G2a-1
BLOCK_GROUP = r"\bB\d+[\s\-]+(\d+)\b"                     # B6-1: block is dropped, 1 becomes the group
YEAR = r"\b(?:Y|BSc)([123])\b|\bJaar\s+([123])\b|\b[Yy]ear\s+([123])\b"   # Y1, BSc1, Jaar 1
DROP_WORDS = (r"\b(?:Theme|Discipline|Basisdeel|Verdiepingsdeel|Programme|Education|domein|Track"
              r"|all\s+students|all)\b")                  # Words to drop from the middle of names
DAYS = r"\b(ma|di|wo|do|vr)\+(ma|di|wo|do|vr)\b"          # di+vr -> DiVr
DAYS_TOKEN = r"\b(?:Ma|Di|Wo|Do|Vr){2}\b"                 # DiVr / MaDo, after the replacement above
 
REPLACEMENTS = [
    (r"\bElectives?(?:\s+(?:courses|package))?\b", "EP"),
    (r"\bSpeciali[sz]ation\b", "SPEC"),
    (DAYS, lambda m: m.group(1).capitalize() + m.group(2).capitalize()),
]
 
DROP_YEARS = ("2025/2026",)

 
MASTER_NUM_PREFIX = "Set"                                 # BK master number, placed at the end: ...-Set3
BK_MASTER_NUM = r"^(BK)-MSc([1-4])-(.+)$"                 # BK-MSc2-...
BK_MASTER_NUM_TOKEN = r"\bS([1-4])\b"                     # BK-MSc-S1-...
 
# Minors
MINOR_NUM_AFTER = r"\bMinor[\s\-]+(?:[A-Z]{1,3}-)*(\d+)\b"    # Minor 145 / Minor-229 / Minor IO-MI-240
MINOR_NUM_BEFORE = r"(?<![\w])(\d{3})(?:-\d{2})?\s+Minor\b"   # ME-MI-WB-168-25 Minor ...
 
# Words to exclude from consideration when shortening names
STOPWORDS = {"and", "of", "for", "the", "in", "on", "to", "from", "with", "&",
             "track", "profile", "students"}
MIN_WORDS = 3     # names of 2 words or less are not abbreviated, unless they are too long or contain digits
SHORT_MAX = 12   


# ---------------------------------------------------------------- loading
def combine_timetables(paths: list[str]) -> pd.DataFrame:
    """Load and combine multiple timetable CSV files.

    Duplicate rows are removed, empty cells are converted to NaN,
    datetimes are added, and the resulting DataFrame is sorted
    chronologically.

    Args:
        paths (str): Paths to the timetable CSV files.

    Returns:
        pd.DataFrame: Combined and chronologically sorted timetable.
    """
    df = pd.concat(
        (pd.read_csv(p, dtype=str, keep_default_na=False) for p in paths),
        ignore_index=True,
    )
    df = df.drop_duplicates(keep="first")   # of every group of identical rows, one remains
    df = df.replace("", np.nan)             # empty cells -> NaN
    df = add_datetimes(df)
    return df.sort_values(["Start Datetime", "End Datetime"], kind="stable").reset_index(drop=True)


# ---------------------------------------------------------------- datetimes
def add_datetimes(df: pd.DataFrame) -> pd.DataFrame:
    """Add datetime columns to the timetable.

    Args:
        df (pd.DataFrame): Timetable containing 'Start date', 'Start time',
            'End date' and 'End time'.

    Returns:
        pd.DataFrame: Copy of the DataFrame with 'Start Datetime'
            and 'End Datetime' columns.
    """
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


# ---------------------------------------------------------------- building
def _contains(series: pd.Series, text: str, case: bool = False, regex: bool = False) -> pd.Series:
    return series.str.contains(text, case=case, na=False, regex=regex)


def _match(df: pd.DataFrame, col: str, kind: str, arg) -> pd.Series:
    """Boolean mask for one condition. kind: contains, contains_cs, regex, regex_cs, eq, isin, isna."""
    s = df[col]
    if kind == "contains":
        return _contains(s, arg)
    if kind == "contains_cs":
        return _contains(s, arg, case=True)
    if kind == "regex":
        return _contains(s, arg, regex=True)
    if kind == "regex_cs":
        return _contains(s, arg, case=True, regex=True)
    if kind == "eq":
        return (s == arg).fillna(False).astype(bool)
    if kind == "isin":
        return s.isin(arg)
    if kind == "isna":
        return s.isna()
    raise ValueError(f"Unknown rule kind: {kind}")


# Each rule: (list of conditions that must ALL hold, building). Later rules override earlier ones,
# so the ORDER of this list matters.  Condition = (column, kind, argument).
BUILDING_RULES = [
    # --- Location text
    ([("Location(s)", "contains", "X-Sports Hall")], "37"),
    ([("Location(s)", "contains_cs", "UL")], "0"),
    ([("Location(s)", "contains_cs", "LIPS")], "0"),
    ([("Location(s)", "contains_cs", "LUMC")], "0"),
    ([("Location(s)", "contains_cs", "Erasmus MC")], "0"),
    ([("Location(s)", "contains_cs", "EMC-")], "0"),
    ([("Location(s)", "contains", "online")], "0"),
    ([("Location(s)", "contains", "Pathe Delft-Hall")], "0"),

    # --- Note / Description
    ([("Note", "contains", "LOCATIE: Room 01-W-430")], "8"),
    ([("Description", "eq", "Basic Laboratory Skills Course - Herkansing")], "0"),
    ([("Note", "contains", "nmc")], "34"),
    ([("Note", "contains", "aula")], "20"),
    ([("Note", "contains", "rotterdam")], "0"),
    ([("Description", "contains", "Locatie: X1")], "37"),
    ([("Description", "eq", "Huis en verankering in het landschap")], "0"),
    ([("Description", "eq", "Activities by Hooke")], "0"),
    ([("Description", "eq", "PS Civiel Symposium")], "0"),
    ([("Description", "eq", "MSc DSAIT Pub Quiz - 1st year students")], "36"),
    ([("Description", "eq", "MSc DSAIT Karaoke Night - 1st year students")], "36"),
    ([("Description", "contains", "Inleidend practicum 2"), ("Location(s)", "contains", "No Room")], "22"),
    ([("Note", "contains", "Location: Drawing rooms")], "32"),
    ([("Description", "contains", "LST en Maatschappij"), ("Location(s)", "contains", "No Room")], "0"),
    ([("Description", "contains", "Aerospace Structures and Materials Core"), ("Note", "contains", "Lab")], "62"),
    ([("Description", "contains", "Vorm en overdracht - Inleveren")], "8"),
    ([("Note", "contains", "berlage")], "8"),
    ([("Note", "contains", "Faculty of Architecture")], "8"),
    ([("Note", "contains", "Online")], "0"),
    ([("Note", "contains", "LUMC")], "0"),
    ([("Note", "contains", "leiden")], "0"),
    ([("Note", "contains", "LOCATION: VR Zone TU Delft Library")], "21"),
    ([("Note", "contains", "DIMI-studio op de Bouwcampus")], "26"),
    ([("Note", "contains", "Library")], "21"),
    ([("Note", "contains", "home")], "0"),
    ([("Note", "contains", "Louwman")], "0"),
    ([("Note", "contains", "Location: LAMALab (BK)")], "0"),
    ([("Note", "contains", "RoboHouse")], "41"),
    ([("Description", "contains", "RoboHouse")], "41"),
    ([("Note", "contains", "Stevin Lab")], "23"),
    ([("Description", "contains", "Leiden")], "0"),
    ([("Description", "contains", "Rotterdam")], "0"),
    ([("Description", "contains", "Introduction programme Master Robotics")], "34"),
    ([("Description", "contains", "Penguinlab")], "36"),
    ([("Note", "contains", "Penguinlab")], "36"),
    ([("Description", "regex", r"\bEMC\b|Erasmus")], "0"),
    ([("Description", "contains", "Microbiële Biotechnologie practicum")], "58"),
    ([("Description", "contains", "Location: SPUI")], "0"),
    ([("Description", "contains", "Delta Infrastructure and Environment Design/Delta Futures Lab")], "8"),
    ([("Description", "contains", "Online Master Event")], "0"),
    ([("Description", "contains", "excursion")], "0"),
    ([("Description", "contains", "Bouwplaats 2")], "23"),
    ([("Description", "contains", "Semiconductor Technology Project")], "36"),
    ([("Description", "regex", "Brussel|Haarlem|Breda|Amsterdam|Den Haag|Antwerpen|Eindhoven")], "0"),
    ([("Description", "regex", "Stedelijk|IHC visit|Ruisdael|Locatie bezoek")], "0"),
    ([("Description", "contains", "Bouwpub")], "8"),
    ([("Note", "contains", "Holland PTC")], "0"),
    ([("Note", "eq", "Extern")], "0"),
    ([("Note", "regex_cs", "IDE Hall|IDE Mainhall")], "32"),
    ([("Description", "contains", "Aula Foyer")], "20"),
    ([("Note", "contains", "EEMCS commissiekamers")], "36"),
    ([("Note", "contains", "the corridor on the third floor between the low rise and high rise buildings")], "36"),
    ([("Note", "contains", "Snijderszaal")], "36"),

    # --- Fallback by course code: only for rows that still have no building
    ([("Course code", "isin", [
        "AR1AI013", "AR1DC010", "AR1LA061", "AR1MBE015", "AR1MBE025", "AR1MET015", "AR1U090", "AR1U100",
        "AR4CFA010 / AR4CFM010 / AR4CFU010", "AR4MET110", "AR4U020", "ARIT1504", "ARIT1506", "ARIT1508",
        "ARIT1521", "BK7064", "BK7065", "BK7215", "BK7460", "BK7461", "BK7575", "BKB1GR1", "BKB1WV1",
        "BKB3MA2", "BKB3WV4", "BKB6IOP2", "BKB6WV6"]), ("Building", "isna", None)], "8"),
    ([("Course code", "isin", ["IDEM2102"]), ("Building", "isna", None)], "20"),
    ([("Course code", "isin", [
        "AESM2030", "AESM2040", "AESM5120C", "CEGM2004", "CEGM2008", "CIEM3301", "CIEM3302", "CIEM3304",
        "CIEM4000-26 / CIEM5000 / OE44175", "CIEM4302", "CIEM4303", "CIEM4304", "CIEM5308", "CT3081-24",
        "CT3082", "CT3104", "CT3170-25", "CT3295-25", "CT3411-16 / CT3611", "CT3510", "ECTB1121A",
        "ECTB1131B", "ENVM101", "ENVM205", "JMAG110-26", "TBM013B"]), ("Building", "isna", None)], "23"),
    ([("Course code", "isin", ["IOB6-1-22"]), ("Building", "isna", None)], "32"),
    ([("Course code", "isin", ["IDEM104", "IO3881-25"]), ("Building", "isna", None)], "33"),
    ([("Course code", "isin", ["CESE4055", "EE4670"]), ("Building", "isna", None)], "36"),
    ([("Course code", "isin", ["AE4ASM108"]), ("Building", "isna", None)], "62"),
    ([("Course code", "isin", ["EPA221B"]), ("Building", "isna", None)], "0"),
    ([("Course code", "isin", ["4052FYSCK"]), ("Building", "isna", None)], "0"),
    ([("Course code", "isin", ["ME46110"]), ("Building", "isna", None)], "34"),
    ([("Course code", "isin", ["ARIT1509"]), ("Building", "isna", None)], "8"),
    ([("Course code", "isin", ["LM3451", "LB2830"]), ("Building", "isna", None)], "58"),
    ([("Course code", "isin", ["TBM026A"]), ("Building", "isna", None)], "39"),
    ([("Course code", "isin", ["BK7932", "AESB3110", "CIETIL6223"]), ("Building", "isna", None)], "23"),
    ([("Course code", "isin", ["SL3462"]), ("Building", "isna", None)], "22"),
]


def add_building(df: pd.DataFrame) -> pd.DataFrame:
    """Add a Building column based on locations and manual correction rules.

    Building numbers are extracted from the location information first.
    Additional rules are applied to correct or assign missing buildings.

    Args:
        df (pd.DataFrame): Timetable containing location and description data.

    Returns:
        pd.DataFrame: Copy of the timetable with an additional Building column.
    """
    df = df.copy()
    loc, desc = df["Location(s)"], df["Description"]

    # Building number straight from the location, e.g. "Hall A (34)" -> "34"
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
    df.loc[df["Location(s)"].eq("labs RID (TUD)"), "Building"] = "50"
    df.loc[mask, "Location(s)"] = "Domeinen markt (20)"

    # Manual rules, in order (later rules override earlier ones)
    for conditions, building in BUILDING_RULES:
        rule_mask = pd.Series(True, index=df.index)
        for col, kind, arg in conditions:
            rule_mask &= _match(df, col, kind, arg)
        df.loc[rule_mask, "Building"] = building

    return df


# ---------------------------------------------------------------- student sets
def _tokens(text: str) -> str:
    """Replace consecutive whitespace, hyphens and commas with a single space."""
    return re.sub(r"[\s\-,]+", " ", text).strip()
 
 
def _year(text: str) -> str | None:
    """Extract the study year and return it in Y1/Y2/Y3 format.
 
    Args:
        text (str): Student set name.
 
    Returns:
        str | None: Extracted study year, or None if no year is found.
    """
    m = re.search(YEAR, text)
    return f"Y{next(g for g in m.groups() if g)}" if m else None
 
 
def _initial(word: str) -> str:
    """Return the first alphanumeric character of a word in uppercase."""
    m = re.search(r"[A-Za-z0-9]", word)
    return m.group(0).upper() if m else ""
 
 
def _is_acronym(word: str) -> bool:
    """Check whether a word contains at least two uppercase characters."""
    return sum(c.isupper() for c in word) >= 2
 
 
def abbreviate_phrase(text: str, force: bool = False) -> str:
    """Abbreviate a programme or subject name according to the naming convention.
 
    Known abbreviations are preserved, stopwords are removed and longer
    names are converted to initials.
 
    Args:
        text (str): Original programme or subject name.
        force (bool): If True, abbreviate regardless of the minimum word count.
 
    Returns:
        str: Abbreviated name.
    """
    # Known names from SUBJECT_ABBREVIATIONS are also replaced inside a longer name
    for phrase in sorted(SUBJECT_ABBREVIATIONS, key=len, reverse=True):
        text = re.sub(rf"\b{re.escape(phrase)}\b", SUBJECT_ABBREVIATIONS[phrase], text)
    text = text.strip()
 
    # Abbreviation in brackets at the end
    m = re.match(r"^(.*?)\s*\(\s*([A-Za-z]{2,6})\s*\)$", text)
    if m and m.group(1):
        phrase, acr = m.groups()
        words = _tokens(phrase).split()
        full = "".join(_initial(w) for w in words)
        short = "".join(_initial(w) for w in words if w.lower() not in STOPWORDS)
        if acr.upper() in (full, short):
            return acr.upper()
        return f"{abbreviate_phrase(phrase, force=True)}-{acr.upper()}"
 
    # Abbreviate single words
    words = [WORD_ABBREVIATIONS.get(w.lower(), w) for w in _tokens(text).split()]
    meaningful = [w for w in words if w.lower() not in STOPWORDS]
    if not meaningful:
        return "-".join(words)
    if not force and len(meaningful) < MIN_WORDS:
        joined = "-".join(meaningful)          # stopwords are dropped here too
        if (len(meaningful) == 2 and len(joined) > SHORT_MAX
                and not any(c.isdigit() for c in joined)
                and not any(_is_acronym(w) or w in MAPPED_VALUES for w in meaningful)):
            return "".join(_initial(w) for w in meaningful)
        return joined
 
    out, run = [], []
 
    def flush():
        if len(run) == 1:
            out.append(run[0])
        elif run:
            out.append("".join(_initial(w) for w in run))
        run.clear()
 
    for w in meaningful:
        if _is_acronym(w) or w in MAPPED_VALUES:   # protect abbreviated words
            flush()
            out.append(w)
        else:
            run.append(w)
    flush()
    return "-".join(out)
 
 
def _minor(value: str) -> str:
    """Convert a minor name into the standardized student set naming convention."""
    ab_match = re.match(r"([A-Z]{2,5})\b", value)
    ab = ab_match.group(1) if ab_match else None
    level = ("MSc" if re.search(r"\bMSc\b", value)
             else "BSc" if re.search(r"\bBSc\b", value) else None)
    year = _year(value)
 
    title = re.sub(YEAR, " ", value[re.search(r"\bMinor\b", value).end():])
    title = _tokens(re.sub(r"\b(?:BSc|MSc)\b", " ", title))
 
    num = re.search(MINOR_NUM_AFTER, value)
    if num:
        core = [f"M{num.group(1)}"]
    else:
        before = re.search(MINOR_NUM_BEFORE, value)
        core = [f"M{before.group(1)}" if before else "M", abbreviate_phrase(title)]
    return "-".join(p for p in [ab, level, *core, year] if p)
 
 
def _origin(part: str) -> str:
    """Convert an origin programme into its abbreviated naming convention."""
    part = re.sub(r"^BSc\s+", "", part.strip())
    part = re.sub(r"\s*programme$", "", part)
    return SUBJECT_ABBREVIATIONS.get(part, part).replace(" ", "-")
 
 
def _group(rest: str) -> str | None:
    """Extract and standardize a group identifier.
 
    Args:
        rest (str): Text containing a possible group identifier.
 
    Returns:
        str | None: Standardized group identifier (e.g. Gr1 or GrA),
            or None if no group is found.
    """
    m = re.search(GROUP, rest, re.IGNORECASE)
    if m:
        return "Gr" + next(g for g in m.groups() if g).upper()
    m = re.search(GROUP_G, rest)
    if m:
        return "Gr" + m.group(1).upper() + (f"-{m.group(2)}" if m.group(2) else "")
    return None
 
 
def _build(
    ab: str | None,
    rest: str,
    level: str | None = None
) -> str:
    """Construct a standardized student set name.
 
    Extracts the study year, group, days, BK master number and study level,
    and abbreviates the remaining programme name.
 
    Args:
        ab (str | None): Faculty or programme abbreviation.
        rest (str): Remaining student set name.
        level (str | None): Optional predefined study level.
 
    Returns:
        str: Standardized student set name, ordered as
            [ab]-[level]-[programme]-[year]-[rest of subject]-[days]-[group]-[master number].
    """
    year = _year(rest)
    group = _group(rest)
 
    # Days (MaDo / DiVr) are placed after the subject
    days = None
    m = re.search(DAYS_TOKEN, rest)
    if m:
        days = m.group(0)
        rest = re.sub(DAYS_TOKEN, " ", rest)
 
    # Block group, e.g. B6-1: the block is dropped, the number becomes the group
    m = re.search(BLOCK_GROUP, rest)
    if m:
        group = group or f"Gr{m.group(1)}"
        rest = re.sub(BLOCK_GROUP, " ", rest)
        
    # BK master number (S1-S4): not a semester, so it is placed at the very end
    master_num = None
    if ab == "BK":
        num_match = re.search(BK_MASTER_NUM_TOKEN, rest)
        if num_match:
            master_num = f"{MASTER_NUM_PREFIX}{num_match.group(1)}"
            rest = re.sub(BK_MASTER_NUM_TOKEN, " ", rest)
 
    rest = re.sub(GROUP, " ", rest, flags=re.IGNORECASE)
    rest = re.sub(GROUP_G, " ", rest)
    rest = re.sub(YEAR, " ", rest)
    if level is None:
        if re.search(r"\b(?:MSc|Master)\b", rest, flags=re.IGNORECASE):
            level = "MSc"
        elif (ab in DEFAULT_MSC and not year) or (ab == "BK" and re.match(r"[\s\-]*PD\d", rest)):
            level = "MSc"   # AP tracks and BK-PD1/PD3 are masters
        elif year or re.search(r"\b(?:BSc|Bachelor)\b", rest, flags=re.IGNORECASE):
            level = "BSc"   # no year and no explicit level: leave level empty
    rest = re.sub(r"\b(?:BSc|MSc|Bachelor|Master)\b", " ", rest, flags=re.IGNORECASE)
    subject = abbreviate_phrase(_tokens(rest)) if _tokens(rest) else ""
 
    # No faculty but a level: the programme takes the faculty position (TN-BSc-Y1-Gr1)
    if ab is None and level and subject and "-" not in subject:
        ab, subject = subject, ""
    if ab in FACULTY_OF:
        ab = f"{FACULTY_OF[ab]}-{ab}"
 
    # The first part of the subject is the programme; the rest (e.g. 2M in TI-2M) is a group
    # and comes after the year
    programme, _, extra = subject.partition("-")
    return "-".join(p for p in (ab, level, programme, year, extra, days, group, master_num) if p)
 
 
def clean_one_student_set(value: str) -> str:
    """Convert one student set name into the standardized naming convention.
 
    Handles special cases such as minors, bridging programmes,
    transition programmes and double bachelor's programmes.
 
    Args:
        value (str): Original student set name.
 
    Returns:
        str: Cleaned student set name.
    """
    value = re.sub(YEAR_PAREN, "", value)
    value = re.sub(CODE_PAREN, "", value)
 
    # Basisdeel and Verdiepingsdeel are different groups: do not merge
    m = re.match(r"^([A-Z]{2,5})-Education\s*-\s*(Basisdeel|Verdiepingsdeel)\s+(.+?)\s*$", value)
    if m:
        ab, part, subject = m.groups()
        tag = "Bas" if part == "Basisdeel" else "Verd"
        return f"{ab}-MSc-{abbreviate_phrase(_tokens(subject))}-{tag}"
 
    # "Programme electives" is a different group than plain "Electives": PEP instead of EP
    value = re.sub(r"\bProgramme\s+electives?(?:\s+(?:courses|package))?\b", "PEP", value,
                   flags=re.IGNORECASE)
 
    value = re.sub(DROP_WORDS, "", value, flags=re.IGNORECASE)
    for pattern, repl in REPLACEMENTS:
        value = re.sub(pattern, repl, value, flags=re.IGNORECASE)
    value = re.sub(r"\s{2,}", " ", value).strip()
 

 
    # Double bachelor: EEMCS-Dubbele BSc TW/TN 1e jaar -> EEMCS-BSc-TW/TN-Y1
    m = re.match(r"^([A-Z]{2,5})-Dubbele BSc (\S+) (\d)e jaar", value)
    if m:
        return f"{m.group(1)}-BSc-{m.group(2)}-Y{m.group(3)}"
 
    # Transition programme: WO schakelprogramma AM (vanaf BSc CT, AES) -> WO-CONV-AM-CT/AES
    m = re.match(r"^(HBO|WO) schakelprogramma (.+?)(?: \(vanaf (.+?)\)| vanaf (\S+))?$", value)
    if m:
        level, target, origin1, origin2 = m.groups()
        origin = origin1 or origin2
        out = f"{level}-CONV-{_tokens(target).replace(' ', '-')}"
        if origin:
            out += "-" + "/".join(_origin(p) for p in origin.split(","))
        return out
 
    # Bridging: ME-Bridge-BME from WO-A -> ME-BRIDG-BME-WO-A
    m = re.match(r"^([A-Z]{2,5})-Bridg(?:e|ing)[\s\-]+(.+)$", value)
    if m:
        rest = re.sub(r"\bfrom\b", " ", m.group(2))
        return f"{m.group(1)}-BRIDG-" + "-".join(rest.split())
 
    # Master: AS-Master Nanobiology -> AS-MSc-NB (also AE-MasterASM -> AE-MSc-ASM)
    m = re.match(r"^([A-Z]{2,5})[\s\-]+Master(?:[\s\-]+|(?=[A-Z]))(.+)$", value)
    if m:
        return _build(m.group(1), m.group(2), level="MSc")
 
    # BK master: BK-MSc2-... -> BK-MSc-[subject]-[group]-Set2
    m = re.match(BK_MASTER_NUM, value)
    if m:
        ab, num, rest = m.groups()
        group_match = re.search(GROUP, rest, re.IGNORECASE)
        group = ("Gr" + next(g for g in group_match.groups() if g).upper()) if group_match else None
        rest = re.sub(GROUP, " ", rest, flags=re.IGNORECASE).replace("/", " ")
        subject = abbreviate_phrase(_tokens(rest))
        return "-".join(p for p in (ab, "MSc", subject, group, f"{MASTER_NUM_PREFIX}{num}") if p)
 
    # Minors
    if re.search(r"\bMinor\b", value):
        return _minor(value)
 
    # Level in front of the programme: BSc LST Year 1 -> LST-BSc-Y1, MSc-EE-... -> EE-MSc-...
    m = re.match(r"^(BSc|MSc)[\s\-]+([A-Z]{2,5})\b(.*)$", value)
    if m:
        return _build(m.group(2), m.group(3), level=m.group(1))
 
    # Standard: [faculty]-[level]-[programme]-Y[n]-[rest]-[days]-[Gr]
    ab_match = re.match(r"([A-Z]{2,5})\b", value)
    ab = ab_match.group(1) if ab_match else None
    rest = value[ab_match.end():] if ab_match else value
    return _build(ab, rest)
 
 
def split_sets(cell: str) -> list[str]:
    """Split a cell containing multiple student sets into individual names.
 
    A student set ends with its academic year, e.g. "(2026/2027)". Parts without
    a year are joined with the next part, so commas inside a name
    (e.g. "Design, Data and Society") are not treated as separators.
 
    Args:
        cell (str): Cell containing one or more student set names.
 
    Returns:
        list[str]: Individual student set names.
    """
    out, buf = [], []
    for p in (p.strip() for p in str(cell).split(",")):
        if not p:
            continue
        buf.append(p)
        if YEAR_END.search(p):
            out.append(", ".join(buf))
            buf = []
    if buf:                                     # last set without a year
        out.append(", ".join(buf))
    return out
 
 
def clean_student_set(value: Any) -> Any:
    """Clean all student set names in a single DataFrame cell.
 
    Missing values are returned unchanged. Duplicate cleaned names
    are removed while preserving their original order.
 
    Args:
        value (Any): Cell value containing student set names.
 
    Returns:
        Any: Cleaned student set names, or the original missing value.
    """
    if pd.isna(value):
        return value
    parts = [p for p in split_sets(str(value)) if not any(y in p for y in DROP_YEARS)]
    cleaned = [clean_one_student_set(p) for p in parts]
    return ", ".join(dict.fromkeys(cleaned))
 
 
def find_collisions(raw_values: pd.Series) -> dict[str, list[str]]:
    """Identify original student set names that produce identical abbreviations.
 
    Args:
        raw_values (pd.Series): Series containing original student set names.
 
    Returns:
        dict[str, list[str]]: Dictionary mapping each colliding abbreviation
            to the sorted list of original names that produce it.
    """
    seen = {}
    for cell in raw_values.dropna():
        for p in split_sets(str(cell)):
            if any(y in p for y in DROP_YEARS):
                continue
            seen.setdefault(clean_one_student_set(p), set()).add(re.sub(r"\s+", " ", p))
    return {k: sorted(v) for k, v in seen.items() if len(v) > 1}
 
 
def add_cleaned_student_sets(df: pd.DataFrame) -> pd.DataFrame:
    """Add a column containing standardized student set names.
 
    Args:
        df (pd.DataFrame): Timetable containing a 'Student set(s)' column.
 
    Returns:
        pd.DataFrame: Copy of the timetable with an additional
            'Student set(s) cleaned' column.
    """
    df = df.copy()
    df["Student set(s) cleaned"] = df["Student set(s)"].apply(clean_student_set)
    return df


def timetable(paths: str | list[str]) -> pd.DataFrame:
    """Load and process one or multiple timetable CSV files.

    Combines the input files, removes duplicate entries, adds datetime
    and building information, and cleans the student set names.

    Args:
        paths (str | PathLike[str] | Sequence[str | PathLike[str]]):
            Path to one CSV file or a sequence of paths to multiple CSV files.

    Returns:
        pd.DataFrame: Fully processed timetable.
    """
    if isinstance(paths, (str, bytes)) or hasattr(paths, "__fspath__"):
        paths = [paths]
    df = combine_timetables(paths)          # includes add_datetimes + chronological sort
    df = add_building(df)
    return add_cleaned_student_sets(df)



def create_timeline(day_start:float, day_end:float, hour_intervals:int, day_date:datetime.date) -> np.ndarray:
    """Create a np.ndarray consisting of the starting times of evenly spaced time intervals, starting at
    day_start, ending at day_end (inclusive), and with hour_intervals in each hour. Each entry is a datetime
    with the date component being equal to day_date

    Args:
        day_start (float): starting time of day as hours as float (e.g. 8.75)
        day_end (float): ending time of day as hours as float (e.g. 18.5)
        hour_intervals (int): number of intervals per hour
        day_date (datetime.date): the date (year, month, day) on which the timeline occurs

    Returns:
        np.ndarray: starting times of each interval as datetime objects
    """

    assert day_start < day_end, "day_start must be smaller than day_end"
    assert type(hour_intervals) == int, "hour_intervals must be type int"
    assert 60 % hour_intervals == 0, ("hour_intervals must split the hour in integer parts, as events "
                                     "only start on whole minutes")
    
    delta_t = 1 / hour_intervals
    times_decimal = np.arange(day_start, day_end+delta_t, delta_t)
    times_dt = np.zeros(np.shape(times_decimal), dtype='datetime64[m]')

    for i, t in enumerate(times_decimal):
        t = round(t, 10)                # Avoid floating point error (1.9999999999999998 = 2)
        hrs = int(t)                    # Truncate decimal to get whole hours
        mins = round((t - hrs) * 60)    # Remainder x 60 for minutes, round gives better vals than int 
        mins %= 60                      # Avoid odd cases of rounding and mins becoming 60 (set to 0)

        times_dt[i] = datetime.combine(day_date, time(hrs, mins))

    return times_dt


def match_exceptions_to_type(df:pd.DataFrame, event_type:str) -> tuple | None:
    """Check if a certain event_type (or string in general) is contained within the "type" column of df.
    For instance, the event type "Written Exam with registration on campus" contains "exam".
    Assumes only one match can be found per string, if more exist, the last is kept.

    Args:
        df (pd.DataFrame): corresponding to the DataFrame of exceptional event types and how their starting/end 
        times have to be adjusted in minutes. Must have the rows "type" (str), "delta_start" (int), and 
        "delta_end" (int).
        event_type (str): the event type to be checked if exists in df["type"]

    Returns:
        tuple: if a match is found, (delta_start, delta_end) of the corresponding time exception is returned
        (both as int), otherwise None is returned
    """
    
    matched_index = None    # Initialise variable to store the index, and to check if a match occured
    for i, t in enumerate(df["type"]):
        if t.lower() in event_type.lower(): # Does the specific type in the df, t, exist in the string-to-test
            matched_index = i

    if matched_index == None:   # If not matched, this is still None
        return None
    else:
        return (int(df.at[matched_index, "delta_start"]), int(df.at[matched_index, "delta_end"]))


def create_daily_timetables(df:pd.DataFrame, time_exceptions_df:pd.DataFrame) -> pd.DataFrame:
    """Create a nested pd.DataFrame containing the schedules of each student group per date - that is, at what 
    building each student group has to be at a certain time. Also, exceptions regarding starting and ending time 
    of certain event types are applied.

    Args:
        df (pd.DataFrame): 2D data structure of all events across all modelling dates and student groups
        time_exceptions_df (pd.DataFrame): data structure denoting which event types have an exceptional starting
        or ending time in minutes

    Returns:
        pd.DataFrame: Nested data structure where first layer is accessed by datetime as df[datetime, "schedule"]. 
        This layer is 2D, arranged with columns of student group names and rows of time-intervals (datetime). 
        Cells are filled with building number, or NaN if no events exists in the given (time, student group) 
        combination
    """

    # Set inputs for create_timeline(). Use earliest and latest timestamp of entire df so that all
    # daily schedules are of the same length, but still adaptive to the data
    time_min = df["Start Datetime"].dt.time.min()
    time_max = df["End Datetime"].dt.time.max()
    day_start = time_min.hour + time_min.minute/60.0    # In hours, as float
    day_end = time_max.hour + time_max.minute/60.0      # In hours, as float
    hour_intervals = 4  # How many times to split the hour (4 -> 15min intervals)

    df_dates = df["Start Datetime"].dt.date.unique()
    schedule_df = pd.DataFrame(index=df_dates, columns=["schedule"], dtype=object)  # Initialise output

    # Get all unique student groups, exploding ensures subsets are opened
    df_studentgroups = df["Student set(s) cleaned"].str.split(", ").explode().unique()

    print("\n", "Iterating through the days in the data to create timetables:")
    for d in tqdm(df_dates):  # Per unique date in the data
        df_dayfiltered = df[(df["Start Datetime"].dt.date == d)] # Get subset of events happening on day d

        # Initialise DataFrame stucture for day d
        times_dt = create_timeline(day_start, day_end, hour_intervals, d)   # Get array of evenly spaced intervals
        timeline_df = pd.DataFrame(index=times_dt, columns=df_studentgroups)

        # Go through each event in calendar on that date. No need to store the index of iteration.
        # Note that if events overlap, each timeslot will be populated with the last iteration affecting that slot
        for _, event in df_dayfiltered.iterrows():
            student_groups = event["Student set(s) cleaned"].split(", ")    # Can be multiple groups

            # Starting/ending times of events must be adjusted depending on event type
            # (e.g. lectures end 15 minutes early, and students show up early to exams)
            time_start = event["Start Datetime"]
            time_end = event["End Datetime"]
            event_type = event["Type"]

            if pd.isna(event_type): event_type = "Lecture"  # Overwrite blank types (happens rarely, mostly just one online course)

            assert time_start.date() == time_end.date(), (f"Events must start and end on the same date, got "
                                                          f"{time_start.date()} and {time_end.date()}.")

            # Check if the event type has a time-exception
            matches = match_exceptions_to_type(time_exceptions_df, event_type)
            if matches != None:
                time_start += timedelta(minutes=matches[0])
                time_end += timedelta(minutes=matches[1])

            # Find which intervals of the timeline the event covers
            # Since times_dt are used as the *starting* times of each interval, we use >= and <
            time_interval = (times_dt >= time_start) & (times_dt < time_end)
    
            # Save building number in appropriate (time, student group) location in output df
            # Cells which are not filled, are NaN by default
            timeline_df.loc[time_interval, student_groups] = event["Building"]

        # Save to master DataFrame
        schedule_df.at[d, "schedule"] = timeline_df

    return schedule_df


def bresenham_size(N:int, k:int, i:int) -> int:
    """Function to generate group size when a population of N students has to be split in k groups
    while preserving the total. Using Bresenham's line algorithm, what would have been the total remainder
    after the floor division N//k is distributed by adding 1 wherever best fit to keep the cumulative as
    close to iN/k as possible.
    Follows this implementation: https://www.pixelbeat.org/docs/bresenham-distribution/

    Args:
        N (int): total size of a student programme year
        k (int): number of groups in the same student programme year
        i (int): group number (zero-indexed)

    Returns:
        int: the Bresenham-distributed group size of group i 
    """

    assert i < k, ("i must be smaller than the number of groups k (i is zero-indexed)")

    target_current = i*N // k   # Amount of students that should be placed up to group i
    target_next = (i+1)*N // k  # Similarly, for group i+1
    group_size = target_next - target_current   # The current group gets the difference thereof

    return group_size


def populate_student_groups(study_data_path:str, sg_names:pd.DataFrame) -> pd.DataFrame:
    """Populate each student group with an estimation of its number of (international) students and 
    base building. For each year, it will either take the number of first-year students, or calculate
    the count assuming the total number of students minus first-years is equally distributed over 
    remaining years. For each group in the year, it will use Bresenham's line algorithm to allocate
    students. For minor programmes, the capacities of the faculty's third-year BSc programmes is used. 
    For bridging groups, properties are inherited from the parent study.
    
    Args:
        study_data_path (str): file path to a CSV of demographics data of each study programme
        sg_names (pd.DataFrame): data structure including all student group names in the data

    Returns:
        pd.DataFrame: data structure with, per student group name, the amount of students (int), 
        estimated amount of international students (int), and the group's base building number (str)
    """
    
    # Initialise output
    sg_populated = pd.DataFrame(index=sg_names, columns=["Amount", "Amount_international", "Base"])

    # Load the study programme data, not yet on actual student group level
    study_data_df = pd.read_csv(study_data_path, comment="#")
    study_data_df.set_index("study", inplace=True)

    # Data structures with all minors, and all bridging (or similar) programmes
    sg_names_subset_minors = sg_names[sg_names.str.contains(r"[^(Bsc)]-M(?:-|\d+)", regex=True)]
    sg_names_subset_bridge = sg_names[sg_names.str.contains(r"CONV-|BRIDG-|Bridge-", regex=True)]

    # Loop through all existing student groups
    print("\n", "Iterating through the unique student groups to populate them:")
    for sg_name in tqdm(sg_names): 
        # Reduce group name down to patterns which are searchable
        group_match = re.search(r".*?-Y\d", sg_name)    # Match until first instance of -Y#
        sg_name_nogroup = group_match.group(0) if group_match else sg_name  # Leaves anything up to (...)-Y# (inclusive)
        sg_name_study = re.split(r"-[Y]\d", sg_name_nogroup)[0]  # Leaves only (faculty) and study

        matched = False             # Tracker of whether sg_name_study is matched with a study in the data
        is_msc = "MSc" in sg_name   # Boolean for determining if the group belongs to an MSc

        # Exceptions: match study names to what is in study_data
        # This only changes the name used locally in this function, not the display name in the output
        match sg_name_study:
            case "KT-BSc": sg_name_study = "ME-BSc-KT"
            case "CEG-BSc-CIE": sg_name_study = "CEG-BSc-CE"
            case "TN-BSc": sg_name_study = "AS-BSc-TN"
            case "AE-BSc": sg_name_study = "AE-BSc-AE"
            case "BK-BSc": sg_name_study = "BK-BSc-BK"
            case "IDE-BSc": sg_name_study = "IDE-BSc-IDE"
            case "TPM-BSc": sg_name_study = "TPM-BSc-TPM"
            case "LST-BSc": sg_name_study = "AS-BSc-LST"
            case "AE-BSc-M2": sg_name_study = "AE-BSc-AE"
        # For the cases where there are more than one mismatch for the same study (varies what follows the values in the left col.):
        mismatch_repair = [["EE-MSc", "EEMCS-MSc-EE"],
                           ["SE-MSc", "AS-MSc-SEC"],
                           ["TM-MSc", "ME-MSc-TM"],
                           ["AE-MSc", "AE-MSc-AE"],
                           ["AP-MSc", "AS-MSc-AP"],
                           ["CEG-MSc-EE", "CEG-MSc-ENV"],
                           ["CEG-MSc-JAG", "CEG-MSc-AG"],
                           ["ME-MSc-ROB", "ME-MSc-RO"],
                           ["TPM-MSc-EP-", "TPM-MSc-EPA-"],
                           ["ME-MSc-TM-II-Y1-Gr", "ME-MSc-TM-Y1-GrII"],
                           ["ME-MSc-TM-SS-Y1-Gr", "ME-MSc-TM-Y1-GrSS"]]
        mismatch_repaired = False   # Tracker which also shows if the MSc study is denoted by 2 or 3 segments before repairing mismatch 
        for old, new in mismatch_repair:
            if sg_name_study.startswith(old): 
                sg_name_study = sg_name_study.replace(old, new)
                mismatch_repaired = True
        
        # After this point in the code, the sg_name_study of all groups contains 3 segments or begins with a given structure 
        # of 3 segments FACULTY-[BSc/MSc]-DEGREE
        # Though when counting groups, the old format (pre-repair) has to be searched with

        # Count how many groups are part of the same year (how many groups in total have the same sg_name_nogroup)
        # AE-BSc-Y1-Gr1 should be counted, but not AE-Bsc-Y1 as that's the umbrella (thus checking for "-" after Y\d)
        sg_groups_count = len([sg for sg in sg_names if sg_name_nogroup+"-" in sg])
        if is_msc:  # The above works for BSc, but not MSc, since the format there is less uniform
            n_segments = 3 - mismatch_repaired  # Use first 2 segments if mismatched name, otherwise 3
            sg_groups_count = len([sg for sg in sg_names if "-".join(sg_name_nogroup.split("-")[:n_segments])+"-" in sg])

        for study in study_data_df.index:   # Loop through the studies in the study data
            # If the group's study matches one of the ones in the study data ("or" part for MSc studies)
            if sg_name_study == study or "-".join(sg_name_study.split("-")[:3]) == study:  

                data_row = study_data_df.loc[study] # Store the row in the data for easier access

                # If 1st-year, use that data as amount of students, otherwise calculate number of students
                # It has been checked that for the groups where no other if's trigger, count_y1 is also the expected correct value
                # e.g. AS-MSc-NB is used for common first-year MSc courses, so this should take count_y1, not count_tot
                result_count = data_row["count_y1"]

                if sg_name_nogroup[-2:] in ["Y2", "Y3"]:
                    # Assumption: #studs-in-Y2+ equals #total minus #studs-in-Y1, all over #years-in-the-programme - 1
                    # Should OVERestimate the population of a group due to students finishing in 4+ years too
                    if data_row["count_tot"] > 0:   # Some studies do not have this information; then assume Y1=Y2=Y3 (=count_y1 above)
                        result_count = (data_row["count_tot"] - data_row["count_y1"]) / (data_row["years"]-1)

                # Estimate number of international students
                result_intl = result_count * data_row["frac_intl"]

                # If the student group is a GROUP (so there is something after Y# or there are different segments than
                # what is in study_data; the latter for MSc), then it should take the distributed values from the parent group.
                # Assumption: Then divide the amount of students in that year "equally" over the groups using Bresenham's line alg.
                if re.search(r"Y\d-", sg_name) or sg_name_study != study:
                    # Find how many groups of the same year have been dealt with already
                    group_pattern = sg_name_nogroup+"-" # Pattern for BSc
                    if is_msc:  # Make pattern for MSc
                        n_segments = 3 - mismatch_repaired
                        group_pattern = "-".join(sg_name_nogroup.split("-")[:n_segments])+"-"
                    group_number = sg_populated.dropna(axis=0).index.str.match(group_pattern).sum()

                    # Populate groups using Bresenham's line algorithm, which unlike simple floor-division
                    # ensures that no students are left out after partitioning the year in groups
                    result_count = bresenham_size(result_count, sg_groups_count, int(group_number))
                    result_intl = bresenham_size(result_intl, sg_groups_count, int(group_number))
                
                result_base = data_row["base"]  # Assign base building

                # Stop loop of study_data_df.index if one match was found
                matched = True
                break   
                
        if not matched: # Bridging/convergence and minor programmes do not have a match in the study data (also deals with niche cases)
            # Check if minor
            # Assumption: student capacity across all minors of a BSc = student capacity across the faculty's Y3 BSc programmes
            if sg_name in sg_names_subset_minors:
                minor_fac = sg_name.split("-")[0]   # Faculty is shown in the first segment
                minor_count = len([sg for sg in sg_names_subset_minors if sg.startswith(minor_fac)])        # Count of minors in this faculty
                study_data_fac_bscs = study_data_df[study_data_df.index.str.startswith(minor_fac+"-BSc")]   # Subset of BSc's at this faculty

                # Same equation as earlier to find the total Y3 student count at all these BSc's
                fac_cap_Y3 = (study_data_fac_bscs["count_tot"].sum() - study_data_fac_bscs["count_y1"].sum()) / (study_data_fac_bscs["years"].iloc[0]-1)
                fac_cap_Y3_intl = fac_cap_Y3 * study_data_fac_bscs["frac_intl"].mean()

                # minor_count is relatively low, so the loss of floor division compared to Bresenham is low
                result_count = fac_cap_Y3 // minor_count
                result_intl = fac_cap_Y3_intl // minor_count
                result_base = study_data_fac_bscs["base"].mode()[0]   # Take most common base as the minor's base

            # Check if bridging/convergence
            # Assumption: capacity of each (sub) bridging/convergence equals a percentage of the capacity of the corresponding MSc
            elif sg_name in sg_names_subset_bridge:
                # First ensure that the MSc study abbreviation is the last segment, i.e., remove trailing BSc or secondary school type
                # Only making changes to the local name, still using the original name in the output
                sg_name_bridge = sg_name.replace("Applied-Physics", "AP")
                sg_name_bridge = sg_name_bridge.replace("AE-BRIDG-HBO", "HBO-BRIDG-AE")
                pattern_bridge = r"(.*(?:CONV-|BRIDG-|Bridge-).*(?:AM|CESE|ME|BME|CS|CS\/DSAIT|DSAIT|MSE|MT|OE|RO|SC|AP))(-.+)"
                sg_name_bridge = re.sub(pattern_bridge, r"\1", sg_name_bridge)   # \1: including study, \2: segments thereafter (remove \2)
                sg_name_bridge = sg_name_bridge.replace("OE", "ODE")        # Some elements have to be matched against study_data
                sg_name_bridge = sg_name_bridge.replace("CIE", "CE")        # Some elements have to be matched against study_data
                sg_name_bridge = sg_name_bridge.replace("CS/DSAIT", "CS")   # Must be mapped to one MSc, both have similar count_y1

                # Find corresponding MSc programme in the data
                bridge_msc = sg_name_bridge.split("-")[-1]  # The corresponding MSc is shown in the last segment
                study_data_bridge_msc = study_data_df[study_data_df.index.str.endswith("MSc-"+bridge_msc)].iloc[0]

                # Assumption: the same ratio of bridging vs. MSc capacity (~7%) holds as for AE, where exact data exists
                result_count = round(0.07 * study_data_bridge_msc["count_y1"])  # Rounding since this is a rough estimate
                result_intl = result_count * study_data_bridge_msc["frac_intl"]
                result_base = study_data_bridge_msc["base"]

            else:   # Not minor or bridging/convergence
                if sg_name.startswith("BK-MSc"):    # There are 100 BK-MSc groups with an abnormal naming order
                    n_erroneous = 100
                    study_data_subset = study_data_df[study_data_df.index.str.startswith("BK-MSc")]
                    result_count = study_data_subset["count_tot"].sum() / n_erroneous   # Distribute total count of all MScs
                    result_intl = result_count * study_data_subset["frac_intl"].mean()
                    result_base = study_data_subset["base"].mode()[0]

                elif sg_name.startswith("BK-BSc"):  # There are 7 BK-BSc groups with an abnormal naming order (all Y2)
                    n_erroneous = 7
                    study_data_subset = study_data_df[study_data_df.index.str.startswith("BK-BSc")].iloc[0]
                    result_count = (study_data_subset["count_tot"] - study_data_subset["count_y1"]) / (study_data_subset["years"]-1) / n_erroneous
                    result_intl = result_count * study_data_subset["frac_intl"]
                    result_base = study_data_subset["base"]

                elif sg_name.startswith("TPM-MSc-EP-Y2"):   # There are 8 such groups
                    n_erroneous = 8
                    study_data_subset = study_data_df[study_data_df.index.str.startswith("TPM-MSc-EPA")].iloc[0]
                    result_count = (study_data_subset["count_tot"] - study_data_subset["count_y1"]) / (study_data_subset["years"]-1) / n_erroneous
                    result_intl = result_count * study_data_subset["frac_intl"]
                    result_base = study_data_subset["base"]

                else:   # Default case for the remaining 4 out of 869 groups
                    result_count = 20   # Estimated average group size
                    result_intl = 20 * 0.282    # Using average frac_intl for TU Delft
                    result_base = 0

        # Save populated groups
        sg_populated.at[sg_name, "Amount"] = int(result_count)
        sg_populated.at[sg_name, "Amount_international"] = int(result_intl)
        sg_populated.at[sg_name, "Base"] = str(result_base)
    
    return sg_populated


def generate_ODT_pairs(input_df:pd.DataFrame) -> pd.DataFrame:

    trips = []

    # 1. Doorloop elke dag in de hoofd-DataFrame
    print("\n", "Iterating over all the days in the quarter and generate ODT pairs:")
    for _, row in tqdm(input_df.iterrows(), total = input_df.shape[0]):
        # Haal de agenda van de betreffende dag op
        agenda_df = row['schedule']  # De dagagenda
        
        # 2. Doorloop elke studentengroep 
        for group_name in agenda_df.columns:
            # Haal het rooster op voor deze studentengroep
            group_schedule = agenda_df[group_name]
            if group_schedule.empty:
                continue
                
            origin_building = None
            departure_time = None
            
        # 3. Doorloop alle 15-minuten intervallen in de goede volgorde
            for slot in group_schedule.index.sort_values():
                building = group_schedule[slot]
                
                if pd.notna(building):
                    # Er een activiteit op dit tijdstip 
                    
                    if origin_building is None:
                        #heenreis: Eerste activiteit van de dag. Trip van huis naar de eerste activiteit.
                        trips.append({
                            'Origin (O)': '0', # Huis
                            'Destination (D)': building,
                            'Departuretime (Ot)': slot - pd.Timedelta(minutes=60), # Voorbeeld: 60 min reistijd
                            'Arrivaltime (Dt)': slot,                              # Starttijd van eerste activiteit van de dag
                            'Studentgroup (Sg)': group_name
                        })
                    elif building != origin_building:
                        # De student komt aan bij een nieuw gebouw!
                        # Leg de verplaatsing vast vanuit het vorige gebouw
                        trips.append({
                            'Origin (O)': origin_building,
                            'Destination (D)': building,
                            'Departuretime (Ot)': departure_time, # Tijdstip dat de vorige activiteit stopte
                            'Arrivaltime (Dt)': slot,              # Starttijdstip van de nieuwe activiteit
                            'Studentgroup (Sg)': group_name
                        })
                    
                    # Update de status naar de huidige activiteit
                    origin_building = building
                    departure_time = slot + pd.Timedelta(minutes=15)
                    
                else:
                    # Dit is een pauze (NaN)
                    # De origin_building en departure_time wordt niet aangepast.
                    # Zo blijft de code onthouden waar en wanneer de student voor het laatst een les had.
                    pass

                # terugreis: Als de dag voorbij is en de student heeft alle activiteiten gehad, gaat hij/zij naar huis
            if origin_building is not None:
                trips.append({
                    'Origin (O)': origin_building,
                    'Destination (D)': '0', #Huis
                    'Departuretime (Ot)': departure_time,                 # Tijdstip dat de laatste les eindigde
                    'Arrivaltime (Dt)': departure_time + pd.Timedelta(minutes=60), # Aankomst thuis (+60 min reistijd, voorbeeld, dit is uiteindelijk niet relevant)
                    'Studentgroup (Sg)': group_name
                })

    # Omzetten naar het gewenste output (een tabel) 
    output_df = pd.DataFrame(trips)
    return output_df



def function_name_dani():
    return

class TramScheduleBuilder():
    """
    Object of tram schedule. One object per tram/direction.
    """
    def __init__(self, id: str, direction: str, departure_time: datetime):
        self.dept = departure_time
        self.id = id

        # Direction is passed from what's read in the csv. 
        # Appends the departure time at the starting station with timedelta as read from HTM schedule (accessed on 06-10)
        if direction.lower() == "south":
            self.direction = "south"
            self.station = self.dept + timedelta(minutes = 0)
            self.zuidpoort = self.dept + timedelta(minutes = 3)
            self.julianalaan = self.dept + timedelta(minutes = 5)
            self.aula = self.dept + timedelta(minutes = 7)
            self.mekelpark = self.dept + timedelta(minutes = 8)
            self.berlageweg = self.dept + timedelta(minutes = 10)
            self.schoemakerstraat = self.dept + timedelta(minutes = 11)
        else:
            self.direction = "north"
            self.schoemakerstraat = self.dept + timedelta(minutes = 0)
            self.berlageweg = self.dept + timedelta(minutes = 1)
            self.mekelpark = self.dept + timedelta(minutes = 3)
            self.aula = self.dept + timedelta(minutes = 4)
            self.julianalaan = self.dept + timedelta(minutes = 6)
            self.zuidpoort = self.dept + timedelta(minutes = 8)
            self.station = self.dept + timedelta(minutes = 11)

    def get_timetable_row(self) -> pd.Series:
        """gets initialised values and puts them neatly into a pandas.Series object, to be passed into the schedule dataframe

        Returns:
            pd.Series: _description_
        """
        row = [self.id,
            self.direction,
            self.station, 
            self.zuidpoort, 
            self.julianalaan, 
            self.aula, 
            self.mekelpark, 
            self.berlageweg, 
            self.schoemakerstraat]
        return row

def create_tt_from_daily(daily_dienstregeling_path: str, start_day: datetime, end_day: datetime) -> pd.DataFrame:
    """ Takes a file with information about departure times at either Station or Zuidpoort and converts 
    this into a dataframe with departure times at each in-between station.

    Args:
        dienstregeling_path (str): string of the path where the dienstregeling is located

    Returns:
        pd.DataFrame: schedule with columns ID and one for every tram stop between Station and Schoemakerstraat, 
        filled in with departure times at that slot.
    """
    # Create the dataframe from the csv
    starttimes_df = pd.read_csv(daily_dienstregeling_path)
    
    # Initialise an empty dataframe with correct column names

    date_range = (start_day + timedelta(x) for x in range((end_day-start_day).days+1))

    rows = []
    for schedule_date in tqdm(date_range):
        if schedule_date.weekday() < 5: ## Only count monday-friday
            # iterate over the rows in the dienstregeling.csv file
            for i, tram in starttimes_df.iterrows():
                id = schedule_date.strftime("%Y%m%d")+ str(tram['tram_number'])
                start_time = datetime(schedule_date.year,
                                        schedule_date.month,
                                        schedule_date.day,
                                        tram["hour"],
                                        tram["minute"])
                schedule = TramScheduleBuilder(id,
                                            tram['direction'],
                                            start_time)
                # print(schedule.get_timetable_row())
                rows.append(schedule.get_timetable_row())
    tram_schedule_df = pd.DataFrame(data=rows, columns=["ID",
                                                "Direction",
                                                "Station",
                                                "Zuidpoort",
                                                "Julianalaan",
                                                "Aula",
                                                "Mekelpark",
                                                "Berlageweg",
                                                "Schoemakerstraat"])
    return tram_schedule_df

    
def create_tram_timetable(dienstregeling_path: str) -> pd.DataFrame:
    """ Takes a file with information about departure times at either Station or Zuidpoort and converts 
    this into a dataframe with departure times at each in-between station.

    Args:
        dienstregeling_path (str): string of the path where the dienstregeling is located

    Returns:
        pd.DataFrame: schedule with columns ID and one for every tram stop between Station and Schoemakerstraat, 
        filled in with departure times at that slot.
    """
    # Create the dataframe from the csv
    starttimes_df = pd.read_csv(dienstregeling_path)
    
    # Initialise an empty dataframe with correct column names
    tram_schedule_df = pd.DataFrame(data=None, columns=["ID",
                                                   "Direction",
                                                   "Station",
                                                   "Zuidpoort",
                                                   "Julianalaan",
                                                   "Aula",
                                                   "Mekelpark",
                                                   "Berlageweg",
                                                   "Schoemakerstraat"])

    # iterate over the rows in the dienstregeling.csv file
    for i, tram in starttimes_df.iterrows():
        start_time = datetime(tram["year"],
                                 tram["month"],
                                 tram["day"],
                                 tram["hour"],
                                 tram["minute"])
        schedule = TramScheduleBuilder(tram['id'],
                                       tram['direction'],
                                       start_time)
        # print(schedule.get_timetable_row())
        tram_schedule_df.loc[i] = schedule.get_timetable_row().values
    return tram_schedule_df


""" 
How will this work?
Input: any ODT pair.
Step 1: From OD pair, assume embarkation / disembarkation at certain station. (import dict or file)
Step 2: from time, assume embarkation / disembarkation at certain place in timetable 
        (HOW? maybe a percentage that arrives 1 tram after, 1 tram before, 2 trams before).
Step 3: Logic that gets this data (what form?) and the tram schedule and appends busyness at tram at each station between O and D.
"""

leg_dict = {
    "Station": "Station-Zuidpoort Pax",
    "Zuidpoort": "Zuidpoort-Julianalaan Pax",
    "Julianalaan": "Julianalaan-Aula Pax",
    "Aula": "Aula-Mekelpark Pax",
    "Mekelpark": "Mekelpark-Berlageweg Pax",
    "Berlageweg": "Berlageweg-Schoemakerstraat Pax",
    "Schoemakerstraat": "Berlageweg-Schoemakerstraat Pax"
}

leg_dict_idx = {key: i for i, key in enumerate(leg_dict)}

od_dict = {
    # BUILDING: "Tramstop",
    0:  "Station",
    8:  "Julianalaan",
    36: "Mekelpark",
    34: "Aula",
    30: "Aula",
    31: "Aula",
    40: "Aula",
    32: "Aula",
    33: "Aula",
    42: "Aula",
    43: "Aula",
    45: "Mekelpark",
    46: "Mekelpark",
    39: "Mekelpark",
    92: "Mekelpark",
    131:"Mekelpark",
    17: "Aula",
    20: "Aula",
    21: "Aula",
    22: "Aula",
    97: "Aula",
    23: "Mekelpark",
    29: "Mekelpark",
    28: "Mekelpark",
    105:"Mekelpark",
    26:"Schoemakerstraat",
    37:"Berlageweg",
}


def add_pax(schedule: pd.DataFrame, pax_number: pd.DataFrame) -> pd.DataFrame:
    """Adds the passengers per tram due to a certain student set to the busyness schedule

    Args:
        schedule (pd.DataFrame): _description_
        pax_number (pd.DataFrame): _description_

    Returns:
        pd.DataFrame: _description_
    """
    tram_id = pax_number["Tram Index"]
    for leg in leg_dict:
        schedule.loc[tram_id, leg_dict[leg]] += pax_number[leg_dict[leg]].values

    return schedule

def find_trams(tram_schedule_df: pd.DataFrame, 
               origin: str, 
               dep_time: datetime, 
               destination: str, 
               arr_time: datetime, 
               direction: str) -> pd.DataFrame: 
    """Looks in the tram schedule to find all trams that are possible between two stops in a certain timeframe

    Args:
        tram_schedule_df (pd.DataFrame): _description_
        origin (str): _description_
        dep_time (datetime): _description_
        destination (str): _description_
        arr_time (datetime): _description_
        direction (str): _description_

    Returns:
        pd.DataFrame: the rows of the tram schedule that are possible
    """

    arr_trams = tram_schedule_df[(tram_schedule_df[destination] < arr_time) * (tram_schedule_df["Direction"] == direction) * (tram_schedule_df[destination].dt.date == arr_time.date())]
    dest_trams = tram_schedule_df[(tram_schedule_df[origin] > dep_time) * (tram_schedule_df["Direction"] == direction) * (tram_schedule_df[destination].dt.date == dep_time.date())]
    if arr_trams.empty:
        possible_trams = dest_trams.sort_index()
    elif dest_trams.empty:
        possible_trams = arr_trams.sort_index(ascending=False)
    else:
        possible_trams = pd.merge(arr_trams.reset_index(), dest_trams.reset_index()).set_index("ID").sort_index(ascending=False if direction == "south" else True)
    return possible_trams

def tram_choice(possible_trams: pd.DataFrame, group: str) -> tuple[dict[str, float], float]:
    """Placeholder for choice behaviour modeling, currently takes latest available tram

    Args:
        possible_trams (pd.DataFrame): dataframe with all trams that a student group can take between destinations that fits within the timeframe.

    Returns:
        dict[str, float]:
    """

    #ASSUMPTION
    preferential_arrival_time_fraction = [0.25, 0.5, 0.25] #25% takes the latest tram, 50% the one before, and 25% the one before that
    
    if possible_trams.empty:
        result = {"20261109S01": 0}  #: very butch solution to no trams possible. 
    else:
        no_possibilities = possible_trams.shape[0]
        indexes = possible_trams.index

        ## Claude Sonnet 5.5 helped me build this little bit of logic (i was starting to feel the time pressure)
        fractions = np.zeros(no_possibilities)
        for i, f in enumerate(preferential_arrival_time_fraction):
            fractions[min(i, no_possibilities-1)] += f

        result = dict(zip(indexes, fractions))


    study = group.split("-")[0]

    if study in ["AE", "LST", "AS"]: # Assuming these people never take the tram because they either have a bike at Delft campus or they take the bus 
        people_frac = 0.
    # elif study in ["BK"]: # TEST VALUE: Half of BK takes the tram
    #     people_frac = 0.5
    else:
        people_frac = 0.05 # Regular guess, rest of uni only 5% takes tram
    
    return result, people_frac

def read_student_timetable_populate_trams(tram_schedule: pd.DataFrame, odt: pd.DataFrame, groups: pd.DataFrame) -> pd.DataFrame:
    """Main logic. Iterates over rows in odt and per row adds no. of passengers (dependent on groups) to tram_schedule_busyness

    Args:
        tram_schedule_busyness (pd.DataFrame): (empty) version of the timetables, with columns added where the amount of passengers is stored
        odt (pd.DataFrame): schedule of the students
        groups (pd.DataFrame): description of student groups: how many people in the group take the tram

    Returns:
        pd.DataFrame: updated version of tram_schedule_busyness
    """
    tram_schedule_busyness = create_busyness_schedule(tram_schedule)

    # Iterate over each row in the timetable, adding values to the occupancy each time
    print("\n", "Adding the students to the trams:")
    for _, row in tqdm(odt.iterrows(), total = odt.shape[0]):
        if row["Arrivaltime (Dt)"] < datetime(2026,11,9):
            continue
        # Find origin and destination and couple this to the tramstop
        try:
            origin_tramstop, destination_tramstop = od_dict[int(row["Origin (O)"])], od_dict[int(row["Destination (D)"])]
        except KeyError:
            continue
        # Also read departure time, arrival time and the relevant group
        departure_time, arrival_time = row["Departuretime (Ot)"], row["Arrivaltime (Dt)"]
        group = row["Studentgroup (Sg)"]

        stop_number_origin = leg_dict_idx.get(origin_tramstop)
        stop_number_dest = leg_dict_idx.get(destination_tramstop)
        
        # Finda which direction we need to search for
        direction = "south" if stop_number_origin < stop_number_dest else "north"
        
        # Find all eligible trams for the origin_tramstop and then for the destination_tramstop
        possible_trams = find_trams(tram_schedule,
                                    origin_tramstop,
                                    departure_time,
                                    destination_tramstop,
                                    arrival_time,
                                    direction)
        # Choice behaviour: which tram do people take? This results in a dictionary 
        #   with all tram indices and the fraction of people from the current group taking it
        tram_frac_dict, people_frac = tram_choice(possible_trams, group)

        # Now we have a dataframe with which trams are taken, and how much of the group takes a certain tram
        # We need to know how many people of the group take a tram in general (assumption currently) 
        #   and assign the legs with this amount of people
        no_people = groups["Amount"].loc[group] * people_frac
        busyness_data = []
        for tram in tram_frac_dict:
            row = [tram,0,0,0,0,0,0]
            if direction == "south":
                row[stop_number_origin+1:stop_number_dest+1] = [math.ceil(no_people * tram_frac_dict[tram])] * (stop_number_dest-stop_number_origin)
            elif direction == "north":
                row[stop_number_dest+1:stop_number_origin+1] = [math.ceil(no_people * tram_frac_dict[tram])] * (stop_number_origin-stop_number_dest)
            busyness_data.append(row)
        busyness_df = pd.DataFrame(busyness_data, columns=["Tram Index",
                                                           "Station-Zuidpoort Pax",
                                                           "Zuidpoort-Julianalaan Pax", 
                                                           "Julianalaan-Aula Pax",
                                                           "Aula-Mekelpark Pax",
                                                           "Mekelpark-Berlageweg Pax",
                                                           "Berlageweg-Schoemakerstraat Pax"])
        # Then we can add this to the general schedule.
        tram_schedule_busyness = add_pax(tram_schedule_busyness, busyness_df)

    return tram_schedule_busyness

def create_busyness_schedule(schedule: pd.DataFrame) -> pd.DataFrame:
    """Inserts 0-columns for storage of the passengers

    Args:
        schedule (pd.DataFrame): blank tram schedule

    Returns:
        pd.DataFrame: tram schedule with a column added for pax per leg
    """
    tram_schedule_busyness = schedule
    tram_schedule_busyness.insert(7,column="Berlageweg-Schoemakerstraat Pax", value=0)
    tram_schedule_busyness.insert(6,column="Mekelpark-Berlageweg Pax", value=0)
    tram_schedule_busyness.insert(5,column="Aula-Mekelpark Pax", value=0)
    tram_schedule_busyness.insert(4,column="Julianalaan-Aula Pax", value=0)
    tram_schedule_busyness.insert(3,column="Zuidpoort-Julianalaan Pax", value=0)
    tram_schedule_busyness.insert(2,column="Station-Zuidpoort Pax", value=0)
    return tram_schedule_busyness

def create_additional_insights(busyness_schedule: pd.DataFrame, tram_capacity: int = 232):
    days = pd.to_datetime(busyness_schedule["Station"]).dt.date.unique()
    time_df = busyness_schedule[["Direction", "Station"]]
    time_df["Station"] = pd.to_datetime(busyness_schedule["Station"]).dt.time
    time_df = time_df.drop_duplicates()
    # trams per day
    trams_per_day = []
    for day in days:
        no_trams = busyness_schedule[pd.to_datetime(busyness_schedule["Station"]).dt.date == day].shape[0]   
        trams_per_day.append([day, no_trams])
    
    # average occupancy per tram
    average_occupancy_per_frequency = []
    for _, row in time_df.iterrows():
        tram_time = row["Station"]
        direction = row["Direction"]

        average_occupancy = busyness_schedule[(pd.to_datetime(busyness_schedule["Station"]).dt.time == tram_time) \
                                              & (busyness_schedule["Direction"] == direction)].mean(numeric_only = True)
        average_occupancy_per_frequency.append([tram_time, 
               direction, 
               average_occupancy["Station-Zuidpoort Pax"], 
               average_occupancy["Zuidpoort-Julianalaan Pax"], 
               average_occupancy["Julianalaan-Aula Pax"], 
               average_occupancy["Aula-Mekelpark Pax"], 
               average_occupancy["Mekelpark-Berlageweg Pax"], 
               average_occupancy["Berlageweg-Schoemakerstraat Pax"]])

    visualisation_df = pd.DataFrame(average_occupancy_per_frequency, columns=[
        "Time", "Direction", "Station-Zuidpoort Pax","Zuidpoort-Julianalaan Pax","Julianalaan-Aula Pax",
"Aula-Mekelpark Pax","Mekelpark-Berlageweg Pax","Berlageweg-Schoemakerstraat Pax"])

    # fig, ax = plt.subplots()
    vis_south = visualisation_df[visualisation_df["Direction"] == "south"].sort_values("Time")
    ax = vis_south.plot(title="Average occupancy of Tram 19 at different times", kind= 'bar', x="Time", y="Station-Zuidpoort Pax", figsize=(14, 6)
    )

    n = len(vis_south)

    # Horizontal capacity line: bars sit at x = 0..n-1, so span -0.5 to n-0.5
    ax.hlines(tram_capacity, xmin=-0.5, xmax=n - 0.5, color="red", label="Capacity")

    # Vertical lines: convert each time to a bar position
    times = [time(8,45), time(10,30), time(10,45), time(12,30),
            time(13,45), time(15,30), time(15,45), time(17,30)]

    to_min = lambda t: t.hour * 60 + t.minute
    bar_minutes = [to_min(t) for t in vis_south["Time"]]   # must be sorted ascending
    positions = np.interp([to_min(t) for t in times], bar_minutes, range(n))
    ax.vlines(positions, ymin=0, ymax=tram_capacity, colors="green", label="Lecture block times")
    for start, end in zip(positions[0::2], positions[1::2]):
        ax.axvspan(start, end, color="lightgreen", alpha=0.4, zorder=0)
    ax.legend()
    plt.tight_layout()
    plt.savefig("output_figures/first_leg_southward_capacity_averaged.png")
    
    # percentage trams over capacity
    over_capacity = busyness_schedule[(busyness_schedule["Station-Zuidpoort Pax"] > tram_capacity) | \
                                      (busyness_schedule["Zuidpoort-Julianalaan Pax"] > tram_capacity) | 
                                      (busyness_schedule["Julianalaan-Aula Pax"] > tram_capacity) | 
                                      (busyness_schedule["Aula-Mekelpark Pax"] > tram_capacity) | 
                                      (busyness_schedule["Mekelpark-Berlageweg Pax"] > tram_capacity) | 
                                      (busyness_schedule["Berlageweg-Schoemakerstraat Pax"] > tram_capacity)]
    frac_over_capacity = over_capacity.shape[0]/busyness_schedule.shape[0]
    
    # busiest timeslots

    return

if __name__ == "__main__":
    # # ## Test the code here! but remove before committing to main
    ...
    create_additional_insights(pd.read_csv("output_data/tram_q2_occupancy_initial_results.csv"))

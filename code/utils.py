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
from datetime import datetime, timedelta, time, date
import re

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
}

# Extracting information and removing unnecessary parts from the student set names, to create a naming convention
YEAR_PAREN = r"\(\d{4}/\d{4}\)"                                 # (2026/2027)
GROUP = r"\b(?:Groep|Group|Gr)\.?[\s\-]*0*(\d+|[A-Za-z]\d*)\b"  # Gr1, Group-04, Gr. A1, group A
GROUP_G = r"\bG0*(\d+)\b"                                      # G001
YEAR = r"\b(?:Y|BSc)([123])\b|\bJaar\s+([123])\b"              # Y1, BSc1, Jaar 1


def _contains(series, text, case=False, regex=False):
    """ Checking if a string is contained in a pandas series, with options for case sensitivity and regex

    Args:
        series (_type_): _description_
        text (_type_): _description_
        case (bool, optional): _description_. Defaults to False.
        regex (bool, optional): _description_. Defaults to False.

    Returns:
        _type_: _description_
    """
    return series.str.contains(text, case=case, na=False, regex=regex)


def add_building(df):
    """ Add a 'Building' column from 'Location(s)', with manual corrections for exceptions. 
    The building number is extracted from the location string, which is assumed to be in the format "Location (Building)". 
    If no building number can be extracted, the building is set to NaN. Some exceptions are handled manually, 
    such as "Werktuigkundig Ontwerpproject" and "Domeinen markt". 

    Args:
        df (_type_): _description_

    Returns:
        _type_: _description_
    """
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

    for d in df_dates:  # Per unique date in the data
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


def generate_ODT_pairs(input_df:pd.DataFrame) -> pd.DataFrame:

    trips = []

    # 1. Doorloop elke dag in de hoofd-DataFrame
    for _, row in input_df.iterrows():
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
                            'Departuretime (Ot)': slot - pd.Timedelta(minutes=30), # Voorbeeld: 30 min reistijd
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
                    'Arrivaltime (Dt)': departure_time + pd.Timedelta(minutes=30), # Aankomst thuis (+30 min reistijd, voorbeeld, dit is uiteindelijk niet relevant)
                    'Studentgroup (Sg)': group_name
                })

    # Omzetten naar het gewenste output (een tabel) 
    output_df = pd.DataFrame(trips)
    return output_df



def function_name_dani():
    return

def timetable_final():  # Simonas: renamed function since overlaps with Frank's code
    return

if __name__ == "__main__":
    ## Test the code here! but remove afterwards
    debug = True

    # DataFrame of how certain exceptional event types should be adapted in the timetable (unit: minutes)
    # Will check if the event type contains these "type"s. Name does not have to match start to end, just be
    # generalizable (like "exam" which is not a used type, but a word that appears in multiple variations)
    time_exceptions = [["exam", -15, 0],        # Students often show up early for exams, but can stay entire time
                       ["lecture", 0, -15],     # Lectures are done 15 minutes before indicated
                       ["colstructie", 0, -15], # assumed = to lectures 
                       ["seminar", 0, -15],     # assumed = to lectures 
                       ["exercise class", 0, -15], # assumed = to lectures 
                       ["project", 0, -15],     # assumed = to lectures 
                       ["practicum", 0, -15],   # assumed = to lectures 
                       ["werkcollege", 0, -15], # assumed = to lectures 
                       ["computer practical", 0, -15] # assumed = to lectures 
                       ]
    time_exceptions_df = pd.DataFrame(time_exceptions, columns=["type", "delta_start", "delta_end"])   


    # Frank
    df_filtered = timetable("code/Timetable_data_Sem1.csv")
    #df_filtered.to_csv("testing_mod1.csv")

    # Simonas
    student_timetables_df = create_daily_timetables(df_filtered, time_exceptions_df)
    #test_date = date(2027, 1, 25)
    #student_timetables_df.at[test_date, "schedule"].to_csv("testing_mod1and2_"+str(test_date)+".csv")

    # Laad de pickle file in
    ODT_pairs = generate_ODT_pairs(student_timetables_df)
    print(ODT_pairs)
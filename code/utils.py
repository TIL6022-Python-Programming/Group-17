"""
utils:

Rules:
- 

Other conventions:
- Building numbers instead of name
"""

# IMPORTS
# import numpy as np
import pandas as pd
from datetime import datetime, timedelta, time, date
import re
import numpy as np
from tqdm import tqdm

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


def populate_student_groups(study_data_path:str, sg_names:pd.DataFrame) -> pd.DataFrame:
    
    # 1: Init. output
    # 2: Loop through sg_names
    # 2.1: Add number of students in group
    # 2.2: Add any specific demographics (e.g., % international students, base building)
    # 2.3: Calculate number of potential tram users
    
    sg_populated = pd.DataFrame(index=sg_names, columns=["Amount", "Amount_international", "Base"])   # Initialise output

    # The data available online, not yet on actual student group level
    study_data_df = pd.read_csv(study_data_path, skiprows=6)
    study_data_df.set_index("study", inplace=True)

    # Loop through all existing student groups
    for sg_name in sg_names: 
        sg_name_nogroup = re.split(r"-Gr[A-Z]*\d*", sg_name)[0]  # Leaves anything up to (...)-Y#
        sg_name_study = re.split(r"-[Y]\d", sg_name_nogroup)[0]  # Leaves only (faculty) and study

        # Exceptions: mis-named studies and groups
        match sg_name_study:
            case "ME-KT": sg_name_study = "KT"
            case "CEG-CIE": sg_name_study = "CEG-CE"
            case "TN": sg_name_study = "AS-TN"
        # TODO: there is currently a MSc group called "AS-NB" which is being read as a BSc group!

        # Count how many groups are part of the same year 
        # AE-Y1-Gr1 should be counted, but not AE-Y1 as that's the umbrella (thereby checking for "-" after Y\d)
        sg_groups_count = len([sg for sg in sg_names if sg_name_nogroup in sg and re.search(r"Y\d-", sg)])   
        
        for study in study_data_df.index:   # Loop through the studies in the student data
            if sg_name_study == study:  # If the group's study matches one of the ones in the study data
                data_row = study_data_df.loc[study] # Store the row in the data for easier access

                # If 1st year, use that data as amount of students, otherwise calculate number of students
                result_count = data_row["count_y1"]
                if sg_name_nogroup[-2:] != "Y1" and data_row["years"] > 1:  # TODO: check durations of studies. Second condit to avoid triggering on bridging studies
                    print(sg_name_nogroup, "Y2!!!!")
                    # Assumption: #studs-in-Y2+ equals #total minus #studs-in-Y1, all over #years-in-the-programme
                    # Should OVERestimate the population of a group due to students finishing in 4+ years too
                    if data_row["count_tot"] > 0:   # Some studies do not have this information, in that case, assume Y1=Y2=Y3
                        print(type(data_row["count_tot"]))
                        result_count = (data_row["count_tot"] - data_row["count_y1"]) / (data_row["years"]-1)

                # If the student group is a GROUP (so there is something after Y#):
                # Assumption: Then equally divide the amount of students in that year equally over the groups
                if re.search(r"Y\d-", sg_name):
                    print("gr", sg_groups_count)
                    result_count //= sg_groups_count

                result_intl = result_count * data_row["frac_intl"]  # Estimate number of international students

                # Bridging students inherit certain percantage of parents' values
                if re.search(r"BRIDG-|TRANS-", sg_name):
                    print("bridge")
                    # Find MSc study that is the parent of the bridging/transition class
                    # Remove the regexp match, join it back into a string, and replace any double "-"
                    # TODO: test this, but can only be tested when MSc studies are in
                    result_count = 1
                    result_intl = 1
                    """
                    sg_parent = "".join(re.split(r"BRIDG|TRANS|HBO", sg_name)).replace("--", "-").strip("-") 
                    result_count = study_data_df.loc[sg_parent, "count_y1"] * 0.02
                    result_intl = result_count * study_data_df.loc[sg_parent, "frac_intl"]
                    """

                print(sg_name, " ",result_count)
                sg_populated.at[sg_name, "Amount"] = int(result_count)
                sg_populated.at[sg_name, "Amount_international"] = int(result_intl)
                sg_populated.at[sg_name, "Base"] = str(data_row["base"])    # Which building are they based at
                break   # Stop loop if one match was found TODO: check if this is error-proof
    
    return sg_populated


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

    date_range = (start_day + timedelta(x) for x in range((end_day-start_day).days))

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

# The code below is placeholder for what Twan will generate!
ODT_DF = pd.DataFrame([[0,8,None,datetime(2026,11,9,8,45),"group1"],
                       [36,0,datetime(2026,11,9,10,30),None,"group2"],
                       [0,64,None,datetime(2026,11,9,8,45),"group3"],
                       [8,36,datetime(2026,11,9,8,30),datetime(2026,11,9,8,45),"group1"]], columns=["Origin (O)", "Destination (D)","Departuretime (Ot)", "Arrivaltime (Dt)", "Studentgroup (Sg)"])

GROUP_DF = pd.DataFrame([["group1", 60],["group2", 5], ["group3", 20], ["group4",2]], columns=["Group", "Amount"])
group_df = GROUP_DF.set_index("Group")
# -----------------------------------------------------------------------------------

leg_dict = {
    "Station": "Station-Zuidpoort Pax",
    "Zuidpoort": "Zuidpoort-Julianalaan Pax",
    "Julianalaan": "Julianalaan-Aula Pax",
    "Aula": "Aula-Mekelpark Pax",
    "Mekelpark": "Mekelpark-Berlageweg Pax",
    "Berlageweg": "Berlageweg-Schoemakerstraat Pax"
}

leg_dict_idx = {key: i for i, key in enumerate(leg_dict)}

od_dict = {
    # BUILDING: "Tramstop",
    0: "Station",
    8: "Julianalaan",
    36: "Mekelpark",
    32: "Aula",
    64: "Berlageweg"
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
    arr_trams = tram_schedule_df[(tram_schedule_df[destination] < arr_time) * (tram_schedule_df["Direction"] == direction)]
    dest_trams = tram_schedule_df[(tram_schedule_df[origin] > dep_time) * (tram_schedule_df["Direction"] == direction)]
    
    if arr_trams.empty:
        possible_trams = dest_trams
    elif dest_trams.empty:
        possible_trams = arr_trams
    else:
        possible_trams = pd.merge(arr_trams.reset_index(), dest_trams.reset_index()).set_index("ID")
    return possible_trams

def tram_choice(possible_trams: pd.DataFrame) -> dict[str, float]:
    """Placeholder for choice behaviour modeling, currently takes latest available tram

    Args:
        possible_trams (pd.DataFrame): dataframe with all trams that a student group can take between destinations that fits within the timeframe.

    Returns:
        dict[str, float]:
    """
    # ToDo: Add logic that determines which trams are taken. Right now it just takes the latest available (should also be the first available if it is departing)
    if possible_trams.empty:
        return {"20261109S01": 0} ## ToDo: very butch solution to no trams possible. Fix in choice logic
    else:
        index = possible_trams.sort_index().index[-1]
        fraction = 1.0

        # ToDo: Still need to think about how to go about iterating this if theres multiple choices
        result = {
            index: fraction
        }
    return result

def read_timetable(tram_schedule: pd.DataFrame, odt: pd.DataFrame, groups: pd.DataFrame) -> pd.DataFrame:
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
    for _, row in tqdm(odt.iterrows(), total = odt.shape[0]):
        # Find origin and destination and couple this to the tramstop
        try:
            origin_tramstop, destination_tramstop = od_dict[int(row["Origin (O)"])], od_dict[int(row["Destination (D)"])]
        except KeyError:
            # print(f"Building {row["Origin (O)"]} not yet in od_dict")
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
        tram_frac_dict = tram_choice(possible_trams)

        # Now we have a dataframe with which trams are taken, and how much of the group takes a certain tram
        # We need to know how many people of the group take a tram in general (assumption currently) 
        #   and assign the legs with this amount of people
        no_people = 1 #groups["Amount"].loc[group] ##Placeholder
        busyness_data = []
        for tram in tram_frac_dict:
            row = [tram,0,0,0,0,0,0]
            if direction == "south":
                row[stop_number_origin+1:stop_number_dest+1] = [no_people * tram_frac_dict[tram]] * (stop_number_dest-stop_number_origin)
            elif direction == "north":
                row[stop_number_dest+1:stop_number_origin+1] = [no_people * tram_frac_dict[tram]] * (stop_number_origin-stop_number_dest)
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

if __name__ == "__main__":
    ## Test the code here! but remove before committing to main
    # create_tt_from_daily("code/files/daily_dienstregeling.csv", datetime(2026,11,9), datetime(2027,1,29)).to_pickle("code/files/tram_q2_schedule.pkl")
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
    df_filtered = timetable("code/files/Timetable_data_Sem1.csv")
    #df_filtered.to_csv("testing_mod1.csv")

    # Simonas
    student_timetables_df = create_daily_timetables(df_filtered, time_exceptions_df)
    #test_date = date(2027, 1, 25)
    #student_timetables_df.at[test_date, "schedule"].to_csv("testing_mod1and2_"+str(test_date)+".csv")
    student_groups_names = student_timetables_df.iat[0,0].columns
    student_groups_df = populate_student_groups("code/files/study_data.csv", student_groups_names)
    student_groups_df.to_csv("testing_popsg.csv")

    
    # Laad de pickle file in
    # ODT_pairs = generate_ODT_pairs(student_timetables_df)
    # ODT_pairs.to_pickle("code/files/ODT_pairs.pkl")

    ODT_pairs = pd.read_pickle("code/files/ODT_pairs.pkl")

    # tbs = create_busyness_schedule(tq22)
    tbs = read_timetable(pd.read_pickle("code/files/tram_q2_schedule_indexed.pkl"),ODT_pairs, group_df)
    tbs.to_csv("code/files/tram_q2_occupancy_initial_results.pkl")

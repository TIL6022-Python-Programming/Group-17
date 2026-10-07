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

def downloader():
    return 

def function_name_simonas(df:pd.DataFrame, time_exceptions_df:pd.DataFrame) -> pd.DataFrame:
    """Create a nested pd.DataFrame containing the schedules of each student group per date - that is, at what 
    building each student group has to be at a certain time. Also, exceptions regarding starting and ending time 
    of certain event types are applied.

    Args:
        df (pd.DataFrame): 2D data structure of all events across all modelling dates and student groups
        time_exceptions_df (pd.DataFrame): data structure denoting which event types have an exceptional starting
        or ending time in minutes

    Returns:
        pd.DataFrame: Nested data structure where first layer is accessed by datetime as df[datetime, "schedule"]. 
        This layer is 2D, arranged with columns of time-intervals (datetime) and rows of student group names. 
        Cells are filled with building number, or NaN if no events exists in the given (student group, time) 
        combination
    """

    # make structure of times, spaced at 15 minute intervals 8-22
    # TODO: change to take min and max from starting and ending values from Frank
    day_start = 8.5     # in hours, as decimal number
    day_end = 21.5      # in hours, as decimal number
    hour_intervals = 4.  # how many times to split the hour (4 -> 15min intervals)
    
    df_dates = df["Start Datetime"].dt.date.unique()                # TODO: update colname
    schedule_df = pd.DataFrame(index=df_dates, columns=["schedule"], dtype=object)

    for d in df_dates:  # Per unique date in the data
        df_studentgroups = df["Student Groups"].unique()# TODO: update colname
        df_dayfiltered = df[(["Start Datetime"].dt.date == d)] # Get subset happening on day d

        # Initialise DataFrame stucture for day d
        times_dt = create_timeline(day_start, day_end, hour_intervals, d)
        timeline_df = pd.DataFrame(index=df_studentgroups, columns=times_dt)

        # Go through each event in calendar on that date
        for event in df_dayfiltered:
            student_groups = event["Student Groups"]    # Can be multiple groups # TODO: update colname

            # Starting/ending times of events have to be adjusted depending on event type
            # (e.g. lectures end 15 minutes early, and students show up early to exams)
            time_start = event["Start Datetime"].dt.date # TODO: update colname
            time_end = event["End Datetime"].dt.date     # TODO: update colname
            event_type = event["Type"]          # TODO: update colname

            # Check if the event type has a time-exception
            matches = match_exceptions_to_type(time_exceptions_df, event_type)
            if matches != None:
                time_start += timedelta(minutes=matches[0])
                time_end += timedelta(minutes=matches[1])

            # Find which intervals of the timeline the event covers
            # Since times_dt are used as the *starting* times of each interval, we use >= and <
            time_interval = times_dt >= time_start and times_dt < time_end # TODO: time or datetime
    
            # Save building number in appropriate (student group, time) location in df
            # Cells which are not filled, are NaN by default
            timeline_df.loc[student_groups, time_interval] = event["Building"]

        # Save to master DataFrame
        schedule_df.at[d, "schedule"] = timeline_df

    return schedule_df

def create_timeline(day_start:float, day_end:float, hour_intervals:int, day_date:datetime.date) -> np.ndarray:
    """Create a np.ndarray consisting of the starting times of evenly spaced time intervals, starting at
    day_start, ending at day_end (inclusive), and with hour_intervals in each hour.

    Args:
        day_start (float): starting time of day as hours in decimal format (e.g. 8.)
        day_end (float): ending time of day as hours in decimal format (e.g. 18.)
        hour_intervals (int): number of intervals per hour
        day_date (datetime.date): the date (year, month, day) on which the timeline occurs

    Returns:
        np.ndarray: starting times of each interval as datetime objects
    """

    assert day_start < day_end, "day_start must be smaller than day_end"
    assert type(hour_intervals) == int, "hour_intervals must be type int"
    assert 60 % hour_intervals == 0, ("hour_intervals must split the hour in integer parts as events "
                                     "only start on whole minutes")
    
    dt = 1 / hour_intervals
    times_decimal = np.arange(day_start, day_end+dt, dt)
    times_dt = np.zeros(np.shape(times_decimal), dtype='datetime64[m]')

    for i, t in enumerate(times_decimal):
        t = round(t, 10)                # avoid floating point error (1.9999999999999998 = 2)
        hrs = int(t)                    # truncate decimal to get whole hours
        mins = round((t - hrs) * 60)    # remainder x 60 for minutes, round gives better vals than int 
        mins %= 60                      # avoid odd cases of rounding and mins becoming 60 (set to 0)

        times_dt[i] = datetime.combine(day_date, time(hrs, mins))

    return times_dt

def match_exceptions_to_type(df:pd.DataFrame, event_type:str) -> tuple | None:
    """Check if a certain event_type (or string in general) is contained within the "type" column of df

    Args:
        df (pd.DataFrame): corresponding to the DataFrame of exceptional event types and how their starting/end times 
        have to be adjusted. Must have the rows "type" (str), "delta_start" (int), and "delta_end" (int).
        event_type (str): the event type to be checked if exists in df["type"]

    Returns:
        tuple: if a match is found, ("delta_start", "delta_end") of the corresponding time exception is returned
        (both as int), otherwise False is returned
    """
    
    matched_index = None    # Initialise variable to store index, and to check if a match occured
    for i, t in enumerate(df["type"]):
        if t.lower() in event_type.lower(): # Does the specific type in the df, t, exist in the string-to-test
            matched_index = i

    if matched_index == None:   # If not matched, this is still None
        return None
    else:
        return (int(df.at[matched_index, "delta_start"]), int(df.at[matched_index, "delta_end"]))

def function_name_twan():
    return

def function_name_dani():
    return

def timetable():
    return


if __name__ == "__main__":
    ## Test the code here! but remove afterwards
    debug = True

    a = ["a", "b", "c"]
    dftest = pd.DataFrame(index=a)
    dftest["sub_df"] = None     # Initialise an empty column
    print(dftest)

    dfinsert = pd.DataFrame({"number": [9, 4], "sqrt": [3, 2]})
    print(dfinsert)

    dftest.at["a", "sub_df"] = dfinsert
    print(dftest)
    print(dftest.at["a", "sub_df"])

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
                       ]
    time_exceptions_df = pd.DataFrame(time_exceptions, columns=["type", "delta_start", "delta_end"])
    time_exceptions_df.set_index("type", inplace=True)
    print(time_exceptions_df)

    # Input df alike output from Frank in order to test functionality of my block
    input_test = [[],]
    input_test_df = pd.DataFrame(input_test, columns=["Start Datetime", "End Datetime", 
                                                      "Student Groups", "Type", "Building"])
    
    print(match_exceptions_to_type(time_exceptions_df, "Lecture"))
    print(match_exceptions_to_type(time_exceptions_df, "Colstructie"))
    print(match_exceptions_to_type(time_exceptions_df, "Mentor Meeting"))
    print(match_exceptions_to_type(time_exceptions_df, "Written Exam with registration on campus"))
    print(match_exceptions_to_type(time_exceptions_df, "Mentor Meeting") == False)
    print(match_exceptions_to_type(time_exceptions_df, "Written Exam with registration on campus") == False)
    #print(create_timeline(8., 12., 4, date(2026, 10, 6)))
    
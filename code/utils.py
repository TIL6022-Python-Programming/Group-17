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
from datetime import datetime

def downloader():
    return 

def function_name_simonas(df:pd.DataFrame, time_exceptions_df:pd.DataFrame) -> pd.DataFrame:
    """_summary_

    Args:
        df (pd.DataFrame): 2D data structure of all events across all modelling dates and student groups
        time_exceptions_df (pd.DataFrame): data structure denoting which event types have an exceptional starting
        or ending time

    Returns:
        pd.DataFrame: Nested data structure where first layer is accessed by datetime as df[datetime, "schedule"]. 
        This layer is 2D, arranged with columns of time-intervals and rows of student groups. Cells are filled 
        with building number, or NaN if no events exists in the given (student group, time) combination
    """

    # make structure of times, spaced at 15 minute intervals 8-22
    # TODO: change to take min and max from starting and ending values from Frank
    day_start = 8.5     # in hours, as decimal number
    day_end = 21.5      # in hours, as decimal number
    hour_intervals = 4.  # how many times to split the hour (4 -> 15min intervals)

    # TODO: should this be inside the dates loop so that the actual date can be attached to the datetimes?
    times_hhmm = create_timeline(day_start, day_end, hour_intervals)

    # PER DATE
    # make empty df with timeline as column headers and student groups as row headers
    # loop through subset of events that is happening on DATE
    # add to df the building number in row=studentgroup and columns that are <> start and end time of event
    
    df_dates = df["Start date"].unique()                # TODO: update colname
    schedule_df = pd.DataFrame(index=df_dates, columns=["schedule"], dtype=object)

    for d in df_dates:
        df_studentgroups = df["Student Groups"].unique()# TODO: update colname
        df_dayfiltered = df.query("Start date = @d")    # Get subset happening on day d

        # Initialise DataFrame stucture for day d
        timeline_df = pd.DataFrame(index=df_studentgroups, columns=times_hhmm)

        # Go through each event in calendar on that day
        for event in df_dayfiltered:
            student_groups = event["Student Groups"]    # Can be multiple groups # TODO: update colname

            # Starting/ending times of events have to be adjusted depending on event type
            # (e.g. lectures end 15 minutes early, and students show up early to exams)
            time_start = event["Starting Time"] # TODO: update colname
            time_end = event["Ending Time"]     # TODO: update colname
            event_type = event["Type"]          # TODO: update colname

            # This is applicable if any of the "type"s in time_exceptions_df are contained in the event's type 
            if any(t in event_type for t in time_exceptions_df["type"]):
                time_start += time_exceptions_df.loc[event_type, "delta_start"]
                time_end += time_exceptions_df.loc[event_type, "delta_end"]

            # Find which intervals of the timeline the event covers
            # Since times_hhmm are used as the *starting* times of each interval, we use >= and <
            time_interval = times_hhmm >= time_start and times_hhmm < time_end # TODO: time or datetime
    
            # Save building number in appropriate (student group, time) location in df
            # Cells which are not filled, are NaN by default
            timeline_df.loc[student_groups, time_interval] = event["Building"]

        # Save to master DataFrame
        schedule_df.at[d, "schedule"] = timeline_df

    return schedule_df

def create_timeline(day_start:float, day_end:float, hour_intervals:int) -> np.ndarray:
    """Create a np.ndarray consisting of the starting times of evenly spaced time intervals, starting at
    day_start, ending at day_end (inclusive), and with hour_intervals in each hour.

    Args:
        day_start (float): starting time of day as hours in decimal format (e.g. 8.)
        day_end (float): ending time of day as hours in decimal format (e.g. 18.)
        hour_intervals (int): number of intervals per hour

    Returns:
        np.ndarray: starting times of each interval as datetime objects
    """

    assert day_start < day_end, "day_start must be smaller than day_end"
    assert type(hour_intervals) == int, "hour_intervals must be type int"
    assert 60 % hour_intervals == 0, ("hour_intervals must split the hour in integer parts as events "
                                     "only start on whole minutes")
    
    dt = 1 / hour_intervals
    times_decimal = np.arange(day_start, day_end+dt, dt)
    times_hhmm = np.zeros(np.shape(times_decimal), dtype='datetime64[m]')

    for i, t in enumerate(times_decimal):
        t = round(t, 10)                # avoid floating point error (1.9999999999999998 = 2)
        hrs = int(t)                    # truncate decimal to get whole hours
        mins = round((t - hrs) * 60)    # remainder x 60 for minutes, round gives better vals than int 
        mins %= 60                      # avoid odd cases of rounding and mins becoming 60 (set to 0)
        time_string = "%d:%02d" % (hrs, mins)

        times_hhmm[i] = datetime.strptime(time_string, "%H:%M")

    return times_hhmm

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

    # DataFrame of how certain exceptional event types should be adapted in the timetable
    # Will check if the event type contains these "type"s. Name does not have to match start to end, just be
    # generalizable (like "exam" which is not a used type, but a word that appears in multiple variations)
    time_exceptions = [["exam", -15, 0],        # Students often show up early for exams, but can stay entire time
                       ["lecture", 0, -15],     # Lectures are done 15 minutes before indicated
                       ["colstructie", 0, -15]  # assumed = to lectures 
                       ["seminar", 0, -15]      # assumed = to lectures 
                       ["exercise class", 0, -15]  # assumed = to lectures 
                       ["project", 0, -15]      # assumed = to lectures 
                       ["practicum", 0, -15]    # assumed = to lectures 
                       ["werkcollege", 0, -15]  # assumed = to lectures 
                       ]
    time_exceptions_df = pd.DataFrame(time_exceptions, columns=["type", "delta_start", "delta_end"])
    time_exceptions_df.set_index("type", inplace=True)
    print(time_exceptions_df)

    #df_test = function_name_simonas(df_Frank, time_exceptions_df)
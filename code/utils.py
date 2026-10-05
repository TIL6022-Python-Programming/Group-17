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

def function_name_simonas() -> pd.DataFrame:
    # make structure of times, spaced at 15 minute intervals 8-22
    # TODO: change to take min and max from starting and ending values from Frank
    day_start = 8.5     # in hours, as decimal number
    day_end = 21.5      # in hours, as decimal number
    hour_intervals = 4.  # how many times to split the hour (4 -> 15min intervals)

    times_hhmm = create_timeline(day_start, day_end, hour_intervals)

    # PER DATE
    # make empty df with only the column headers
    # loop through each student group
    # loop through times within which they are somewhere and add building number to df
    timeline_df = pd.DataFrame(columns=times_hhmm)



    
    # TODO: lectures end at '45, but actually at '30
    # output: 2D df, student group as rows, time as columns. Building number or NaN
    return 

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
    assert 60 % hour_intervals == 0, ("hour_intervals must split the hour in integer parts as appointments "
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
        #str(hrs) + ':' + str(mins%60) # % to avoid cases where mins=60
        print(t, time_string)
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

    print(create_timeline(1,4,2))
    print(create_timeline(1,4,3))
    print(create_timeline(1,4,4))
    print(create_timeline(1,4,5))
    print(create_timeline(1,4,6))
    print(create_timeline(1,4,7))
    print(create_timeline(1,4,8))
    #df_test = function_name_simonas()
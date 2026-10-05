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

def downloader():
    return 

def function_name_simonas() -> pd.DataFrame:
    # make structure of times, spaced at 15 minute intervals 8-22
    day_start = 8.
    day_end = 22.
    day_intervals = 4.  # how many times to split the hour

    times = np.linspace(day_start, day_end, 1/day_intervals)

    # make empty df with only the column headers¨
    # loop through each student group
    # loop through times within which they are somewhere and add building number to df


    
    # TODO: lectures end at '45, but actually at '30
    # output: 2D df, student group as rows, time as columns. Building number or NaN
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


    df_test = function_name_simonas()
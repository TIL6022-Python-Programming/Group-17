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

def downloader():
    return 

def function_name_simonas():
    return

def function_name_twan():
    return

def function_name_dani():
    return

import datetime as dt

class TramScheduleBuilder():
    """
    Object of tram schedule. One object per tram/direction.
    """
    def __init__(self, id: str, direction: str, departure_time: dt.datetime):
        self.dept = departure_time
        self.id = id

        # Direction is passed from what's read in the csv. 
        # Appends the departure time at the starting station with timedelta as read from HTM schedule (accessed on 06-10)
        if direction == "south":
            self.station = self.dept + dt.timedelta(minutes = 0)
            self.zuidpoort = self.dept + dt.timedelta(minutes = 3)
            self.julianalaan = self.dept + dt.timedelta(minutes = 5)
            self.aula = self.dept + dt.timedelta(minutes = 7)
            self.mekelpark = self.dept + dt.timedelta(minutes = 8)
            self.berlageweg = self.dept + dt.timedelta(minutes = 10)
            self.schoemakerstraat = self.dept + dt.timedelta(minutes = 11)
        else:
            self.schoemakerstraat = self.dept + dt.timedelta(minutes = 0)
            self.berlageweg = self.dept + dt.timedelta(minutes = 1)
            self.mekelpark = self.dept + dt.timedelta(minutes = 3)
            self.aula = self.dept + dt.timedelta(minutes = 4)
            self.julianalaan = self.dept + dt.timedelta(minutes = 6)
            self.zuidpoort = self.dept + dt.timedelta(minutes = 8)
            self.station = self.dept + dt.timedelta(minutes = 11)

    def get_timetable_row(self) -> pd.Series:
        """gets initialised values and puts them neatly into a pandas.Series object, to be passed into the schedule dataframe

        Returns:
            pd.Series: _description_
        """
        row = pd.Series([self.id,
            self.station, 
            self.zuidpoort, 
            self.julianalaan, 
            self.aula, 
            self.mekelpark, 
            self.berlageweg, 
            self.schoemakerstraat])
        return row

    
def create_timetable(dienstregeling_path: str) -> pd.DataFrame:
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
    schedule_df = pd.DataFrame(data=None, columns=["ID",
                                                   "Station",
                                                   "Zuidpoort",
                                                   "Julianalaan",
                                                   "Aula",
                                                   "Mekelpark",
                                                   "Berlageweg",
                                                   "Schoemakerstraat"])

    # iterate over the rows in the dienstregeling.csv file
    for i, tram in starttimes_df.iterrows():
        start_time = dt.datetime(tram["year"],
                                 tram["month"],
                                 tram["day"],
                                 tram["hour"],
                                 tram["minute"])
        schedule = TramScheduleBuilder(tram['id'],
                                       tram['direction'],
                                       start_time)
        # print(schedule.get_timetable_row())
        schedule_df.loc[i] = schedule.get_timetable_row().values
    return schedule_df


if __name__ == "__main__":
    ## Test the code here! but remove before committing to main
    debug = True
    if debug:
        print("Hello World")
        print(create_timetable("code/files/dienstregeling.csv"))
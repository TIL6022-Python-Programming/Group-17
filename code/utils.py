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

def function_name_simonas():
    return

def function_name_twan():
    return

def function_name_dani():
    return

import datetime as dt

class TramScheduleBuilder():
    def __init__(self, id, direction: str, departure_time: dt.datetime):
        self.dept = departure_time
        self.id = id
        if direction == "south":
            self.station = self.dept + dt.timedelta(minutes = 0)
            self.zuidpoort = self.dept + dt.timedelta(minutes = 3)
            self.julianalaan = self.dept + dt.timedelta(minutes = 2)
            self.aula = self.dept + dt.timedelta(minutes = 2)
            self.mekelpark = self.dept + dt.timedelta(minutes = 1)
            self.berlageweg = self.dept + dt.timedelta(minutes = 2)
            self.schoemakerstraat = self.dept + dt.timedelta(minutes = 1)
        if direction == "north":
            self.schoemakerstraat = self.dept + dt.timedelta(minutes = 0)
            self.berlageweg = self.dept + dt.timedelta(minutes = 1)
            self.mekelpark = self.dept + dt.timedelta(minutes = 2)
            self.aula = self.dept + dt.timedelta(minutes = 1)
            self.julianalaan = self.dept + dt.timedelta(minutes = 2)
            self.zuidpoort = self.dept + dt.timedelta(minutes = 2)
            self.station = self.dept + dt.timedelta(minutes = 3)

    def get_timetable_row(self):
        row = [self.id,
               self.station, 
               self.zuidpoort, 
               self.julianalaan, 
               self.aula, 
               self.mekelpark, 
               self.berlageweg, 
               self.schoemakerstraat]
        return row

    
def create_timetable(dienstregeling_path: str) -> pd.DataFrame:
    starttimes_df = pd.read_csv(dienstregeling_path)
    schedule_df = pd.DataFrame(data=None, columns=["ID", 
                                                   "Station",
                                                   "Zuidpoort",
                                                   "Julianalaan",
                                                   "Aula",
                                                   "Mekelpark",
                                                   "Berlageweg",
                                                   "Schoemakerstraat"])
    for i, tram in starttimes_df.iterrows():
        start_time = dt.datetime(starttimes_df["year"],
                                 starttimes_df["month"],
                                 starttimes_df["day"],
                                 starttimes_df["hour"],
                                 starttimes_df["minute"])
        schedule = TramScheduleBuilder(starttimes_df['id'],
                                       starttimes_df['direction'],
                                       start_time)
        schedule_df.loc[i] = schedule.get_timetable_row()
    return schedule_df


if __name__ == "__main__":
    ## Test the code here! but remove afterwards
    debug = True
    if debug:
        print(create_timetable("dienstregeling.csv").head())
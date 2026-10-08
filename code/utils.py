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
import os

def downloader():
    return 

def function_name_simonas():
    return

def function_name_twan():
    return

## Test files for Dani
testfile_dani =  os.path.join(r'C:\Users\daniv\Documents\AA_TU Delft\Msc Transport, Infrastuctuur en Logistiek\TIL Y1\TIL Python Programming\Project', 'test_ODT-pairs.xlsx')
testdf_dani = pd.read_excel(testfile_dani)
#print(testdf_dani.head())

## Variables for Dani
class student_yeargroup():
    def __init__(self, amount_of_students, amount_of_groups):
        self.amount_of_students = amount_of_students
        self.amount_of_groups = amount_of_groups
        self.groupsize = self.amount_of_students / self.amount_of_groups

student_groups = {"BKY1": student_yeargroup(416, 54), "BKY2": student_yeargroup(366, 48), "BKY3": student_yeargroup(366, 40)}



def calculate_travelers_per_tram(student_movements, tram_schedule, tram_to_building_mapping, student_groups):
    ## Convert groupname to amount of students
    for row in student_movements["Group"].index: 
        student_movements.at[row, "Group"]
        

    ## Convert origin and destination building numbers to tramstops 

    ## Determine travel needs per student group (yes/no travel need + direction)

    ## Compare travel needs with tram schedule to determine if travel is possible

    ## Add travelers to tram business per segment
    
    return #tram_schedule with business per segment

calculate_travelers_per_tram(testdf_dani, None, None, student_groups)




def timetable():
    return


if __name__ == "__main__":
    ## Test the code here! but remove afterwards
    debug = True
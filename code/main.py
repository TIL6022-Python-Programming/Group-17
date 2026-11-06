"""
PRE-NOTEBOOK code

Authored by:
Gijs Lagerweij
Twan van de Velde
Dani van der Eijk
Simonas Strasunkas
Frank van der Greft

Last edited: 2026-11-05

How to author:
- Add cell divisions in #--- wrapping
- If a cell needs a certain code, simulate the cell describing the function with an import statement.
- Comment inbetween cells where deemed necessary
"""
## -- Settings -----------------------------------------------
explain = True # True for printing inbetween results, False for quicker compute.
saving = True

# ------------------------------------------------------------

## -- Imports ------------------------------------------------
import pandas as pd
from tqdm import tqdm
# ------------------------------------------------------------

## -- Custom function imports --------------------------------
from utils import timetable # Loads and cleans the student timetables
from utils import create_daily_timetables # Creates the timetable per student set
from utils import populate_student_groups # Defines the amount of people in a certain student set
from utils import generate_ODT_pairs # Creates the linkages between origins and destinations per student set
from utils import read_student_timetable_populate_trams # Iterates over the ODT pairs and populates the trams with students 
from utils import create_additional_insights # Add some extra visualisation
from visualization import make_animation # Creates the animation of the tram busyness
# ------------------------------------------------------------


## -- Variable & constant definitions ------------------------


# ------------------------------------------------------------






## CODE
if __name__ == "__main__":
    ### Module 1: Download & Filter Data
    # All datasets have been downloaded manually and are stored in All_1 - All-9, in csv format. 
    # They need to be cleaned (combined, building numbers added, student sets normalised) and returned as one dataframe.
    df_filtered = timetable([f"datasets/All_{i}_csv.csv" for i in range(1, 9)])
    if saving: df_filtered.to_csv("output_data/MyTimetable_cleaned.csv")


    ### Module 2a: Create Daily Timetables
    # Regular classes begin at 45 minutes past the hour and we expect people to aim to be present at that time. 
    # For other types of activities this can be different. E.g. we expect people to be present at an exam hall 
    # roughly 15 minutes before the start of the exam.
    time_exceptions_df = pd.read_csv("datasets/time_exceptions.csv", comment="#")

    # Create timetables per student set from Module 1 output. 
    student_timetables_df = create_daily_timetables(df_filtered, time_exceptions_df)
    if saving:
        with pd.ExcelWriter("output_data/daily_timetables.xlsx") as writer:
            print("\n", "Saving the daily timetables:")
            for d in tqdm(student_timetables_df.index):
                student_timetables_df.at[d, "schedule"].to_excel(writer, sheet_name=d.strftime("%Y-%m-%d"))

    ### Module 2b: Populate Student Groups
    student_groups_names = student_timetables_df.iat[0,0].columns
    student_groups_df = populate_student_groups("datasets/study_data.csv", student_groups_names)
    if saving: student_groups_df.to_csv("output_data/student_groups.csv")

    ### Module 3: Create Student ODT sets
    ODT_pairs = generate_ODT_pairs(student_timetables_df)    
    ODT_pairs["Departuretime (Ot)"] = pd.to_datetime(ODT_pairs["Departuretime (Ot)"]) #This is fallback
    ODT_pairs["Arrivaltime (Dt)"]   = pd.to_datetime(ODT_pairs["Arrivaltime (Dt)"]) #This is fallback
    if saving: ODT_pairs.to_csv("output_data/ODT_pairs.csv")

    ### Module 4: Create Tram O-D-T Sets
    tram_schedule = pd.read_pickle("datasets/tram_q2_schedule_indexed.pkl").drop_duplicates()

    ### Module 5: Compute Load per Tram and Segment
    tbs = read_student_timetable_populate_trams(tram_schedule, ODT_pairs, student_groups_df)
    if saving: tbs.to_csv("output_data/tram_q2_occupancy_initial_results.csv")

    create_additional_insights(pd.read_csv("output_data/tram_q2_occupancy_initial_results.csv"))

    ### Module 6: Visualize the results
    make_animation()

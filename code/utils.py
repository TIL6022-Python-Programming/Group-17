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

#Hierin werken! Schrijf meer functies hieronder waar nodig. Regels terug te vinden op GitHub
#Push na een bepaalde stap, maar nog niet merge_request. 
#Doel: Vanuit mijn input (3D-dataframe) een output (Tabel) genereren.
#Gegevens output: Origin, destination, Departure_time (from_home t=0), Arrival_time, student_group
#Gegevens input: time_slot(per_15min), student_group, building_number
#zie foto: lees af wanneer welke tijdsloten in gebouw x zijn. Bij verplaatsing, neem departure_time de eerste NAN na een nummer. Neem arrival time als eerste nummer na een NAN. 

Origin = "O"
Destination = "D"
Departure_time = "Ot"
Arrival_time = "Dt"
Student_group = "Sg"

import pandas as pd
import numpy as np

# Laad de pickle file in
input_df = pd.read_pickle("output_schedule_test.pkl")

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

print(output_df)

def function_name_dani():
    return

def timetable():
    return

if __name__ == "__main__":
    ## Test the code here! but remove afterwards
    debug = True
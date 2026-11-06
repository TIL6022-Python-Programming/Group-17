import matplotlib
import pandas as pd
import numpy as np
import os
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
import matplotlib.animation as animation
from matplotlib.animation import FFMpegWriter, FuncAnimation
from matplotlib.colors import Normalize
from pathlib import Path
import imageio_ffmpeg

from PIL import Image

matplotlib.rcParams["animation.ffmpeg_path"] = imageio_ffmpeg.get_ffmpeg_exe()
writer = FFMpegWriter(fps=5, bitrate=1800)

## Rewrite the dataframe
data_file = Path(__file__).resolve().parent.parent / 'output_data' / 'tram_q2_occupancy_initial_results.csv'
df_initial_data = pd.read_csv(data_file)

df_initial_data["key"] = df_initial_data["ID"].str[:8] + df_initial_data["ID"].str[9:]
new_columns = ["line1_rev pax", "line2_rev pax", "line3_rev pax", "line4_rev pax", "line5_rev pax", "line6_rev pax"]

south = df_initial_data[df_initial_data["Direction"] == "south"].copy()
north = df_initial_data[df_initial_data["Direction"] == "north"].copy()

north_pax_only = north.set_index("key")[north.columns[north.columns.str.endswith("Pax")].tolist()]
north_pax_only.columns = new_columns

south = south.join(north_pax_only, on="key").reset_index()
south[new_columns] = south[new_columns].fillna(0)

df_final_data = south.copy()


## Generate plot and background image
background_image = mpimg.imread(Path(__file__).with_name("Campus map v2.png"))
image_height, image_width = background_image.shape[:2]

figure = plt.figure(figsize=(6, 6/ image_width * image_height))
ax = figure.add_axes([0,0,1,1])
ax.axis('off')

ax.imshow(background_image, alpha=0.7)

## Define busyness percentage and resulting colors and linewidths.
def busyness(busyness_value):
    percentage = round(busyness_value / 240 * 100, 0)

    if percentage < 25:
        return ("#00FF00", 2, percentage)  # Green
    elif percentage < 50:
        return ("#FFFF00", 2, percentage)  # Yellow
    elif percentage < 75:
        return ("#FFA500", 2.5, percentage)  # Orange
    elif percentage < 100:
        return ("#FF0000", 3.5, percentage)  # Red
    else:
        return ("#8B0000", 4, percentage)  # Dark Red

## Make the tram segments
tram_segments = {
    "line1": ax.plot([15, 15, 108, 100, 87, 47, 34], [697, 684, 677, 568, 534, 490, 454], color='white', linewidth=2, solid_capstyle='round')[0],
    "line1_rev": ax.plot([7, 7, 100, 92, 81, 40, 26], [697, 676, 669, 570, 538, 494, 456], color='white', linewidth=2, solid_capstyle='round')[0],

    "line2": ax.plot([34, 29, 34, 146, 186], [454, 430, 422, 417, 396], color='white', linewidth=2, solid_capstyle='round')[0],
    "line2_rev": ax.plot([26, 21, 30, 144, 182], [456, 428, 414, 409, 388], color='white', linewidth=2, solid_capstyle='round')[0],

    "line3": ax.plot([220, 291, 375], [382, 348, 348], color='white', linewidth=2, solid_capstyle='round')[0],
    "line3_rev": ax.plot([216, 289, 375], [374, 340, 340], color='white', linewidth=2, solid_capstyle='round')[0],

    "line4": ax.plot([408, 580], [348, 348], color='white', linewidth=2, solid_capstyle='round')[0],
    "line4_rev": ax.plot([408, 580], [340, 340], color='white', linewidth=2, solid_capstyle='round')[0],

    "line5": ax.plot([613, 764, 783], [348, 348, 344], color='white', linewidth=2, solid_capstyle='round')[0],
    "line5_rev": ax.plot([613, 764, 781], [340, 340, 336], color='white', linewidth=2, solid_capstyle='round')[0],

    "line6": ax.plot([815, 843, 856, 856], [335, 327, 309, 253], color='white', linewidth=2, solid_capstyle='round')[0],
    "line6_rev": ax.plot([813, 839, 848, 848], [327, 320, 307, 253], color='white', linewidth=2, solid_capstyle='round')[0]
}

## Define the columns for each tram segment
segment_columns = {
    "line1": df_final_data.columns[4],
    "line1_rev": df_final_data.columns[17],

    "line2": df_final_data.columns[6],
    "line2_rev": df_final_data.columns[18],

    "line3": df_final_data.columns[8],
    "line3_rev": df_final_data.columns[19],

    "line4": df_final_data.columns[10],
    "line4_rev": df_final_data.columns[20],

    "line5": df_final_data.columns[12],
    "line5_rev": df_final_data.columns[21],

    "line6": df_final_data.columns[14],
    "line6_rev": df_final_data.columns[22]
}
time_column = df_final_data.columns[9]    ## To animate all segments for a given tram at once, we use the time of that tram's arrival at the middle station on the route.


## Make dateTime text
datetime_text = ax.text(1060, 760, "", fontsize=10, color='black', ha='right', va='bottom', font='monospace')

## Make busyness percentage text
busyness_texts = {
    "line1": ax.text(145, 630, "", fontsize=6, color='black', ha='center', va='center'),
    "line1_rev": ax.text(55, 630, "", fontsize=6, color='black', ha='center', va='center'),

    "line2": ax.text(95, 435, "", fontsize=6, color='black', ha='center', va='center'),
    "line2_rev": ax.text(95, 395, "", fontsize=6, color='black', ha='center', va='center'),

    "line3": ax.text(310, 370, "", fontsize=6, color='black', ha='center', va='center'),
    "line3_rev": ax.text(290, 325, "", fontsize=6, color='black', ha='center', va='center'),

    "line4": ax.text(500, 365, "", fontsize=6, color='black', ha='center', va='center'),
    "line4_rev": ax.text(500, 325, "", fontsize=6, color='black', ha='center', va='center'),

    "line5": ax.text(690, 365, "", fontsize=6, color='black', ha='center', va='center'),
    "line5_rev": ax.text(690, 325, "", fontsize=6, color='black', ha='center', va='center'),

    "line6": ax.text(880, 325, "", fontsize=6, color='black', ha='center', va='center'),
    "line6_rev": ax.text(810, 295, "", fontsize=6, color='black', ha='center', va='center')
}

## Animate the image

def update(frame):
    print(frame)
    row = df_final_data.iloc[frame]

    ## Update the tram segments
    for line, segment in tram_segments.items():
        color, linewidth, percentage = busyness(row[segment_columns[line]])
        segment.set_color(color)
        segment.set_linewidth(linewidth)

    ## Update the busyness percentage texts
    for line, text in busyness_texts.items():
        text.set_text(str(busyness(row[segment_columns[line]])[2]) + "%")

    ## Update the datetime text
    datetime_text.set_text(row[time_column])

    return (tram_segments.values(), busyness_texts.values(), datetime_text)


def make_animation():
    Animation = FuncAnimation(
        figure,
        update,
        frames=len(df_final_data),
        interval=200,
        blit=False
    )

    Animation.save(
        Path(__file__).resolve().parent.parent / 'output_figures' / "tram_segments_animation.mp4",
        writer=writer,
        dpi=200
    ) 
    return

plt.close(figure)

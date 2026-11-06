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
writer = FFMpegWriter(fps=2, bitrate=1800)

## Test files for Dani
data_file = r'testdata.xlsx'
df_final_data = pd.read_excel(data_file, skiprows=1)

## Generate plot and background image
background_image = mpimg.imread(Path(__file__).with_name("Campus map v2.png"))
figure, ax = plt.subplots()
ax.axis('off')

ax.imshow(background_image, alpha=0.7)

## Define busyness percentage and resulting colors and linewidths.
def busyness(busyness_value):
    percentage = round(busyness_value / 240 * 100, 0)

    if percentage < 25:
        return ("#00FF00", 4, percentage)  # Green
    elif percentage < 50:
        return ("#FFFF00", 5, percentage)  # Yellow
    elif percentage < 75:
        return ("#FFA500", 6, percentage)  # Orange
    elif percentage < 100:
        return ("#FF0000", 7, percentage)  # Red
    else:
        return ("#8B0000", 8, percentage)  # Dark Red

## Make the tram segments
tram_segments = {
    "line1": ax.plot([11, 11, 104, 96, 84, 43, 30], [697, 680, 673, 569, 536, 492, 455], color='white', linewidth=2, solid_capstyle='round')[0],
    "line2": ax.plot([30, 25, 32, 145, 184], [455, 429, 418, 413, 392], color='white', linewidth=2, solid_capstyle='round')[0],
    "line3": ax.plot([218, 290, 375], [378, 344, 344], color='white', linewidth=2, solid_capstyle='round')[0],
    "line4": ax.plot([408, 580], [344, 344], color='white', linewidth=2, solid_capstyle='round')[0],
    "line5": ax.plot([613, 764, 782], [344, 344, 340], color='white', linewidth=2, solid_capstyle='round')[0],
    "line6": ax.plot([814, 841, 852, 852], [331, 323, 308, 253], color='white', linewidth=2, solid_capstyle='round')[0]
}

## Define the columns for each tram segment
segment_columns = {
    "line1": df_final_data.columns[3],
    "line2": df_final_data.columns[5],
    "line3": df_final_data.columns[7],
    "line4": df_final_data.columns[9],
    "line5": df_final_data.columns[11],
    "line6": df_final_data.columns[13],
}
time_column = df_final_data.columns[8]    ## To animate all segments for a given tram at once, we use the time of that tram's arrival at the middle station on the route.


## Make dateTime text
datetime_text = ax.text(1060, 760, "", fontsize=10, color='black', ha='right', va='bottom', font='monospace')

## Make busyness percentage text
busyness_texts = {
    "line1": ax.text(105, 630, "", fontsize=8, color='black', ha='center', va='center'),
    "line2": ax.text(95, 410, "", fontsize=8, color='black', ha='center', va='center'),
    "line3": ax.text(290, 345, "", fontsize=8, color='black', ha='center', va='center'),
    "line4": ax.text(500, 340, "", fontsize=8, color='black', ha='center', va='center'),
    "line5": ax.text(690, 340, "", fontsize=8, color='black', ha='center', va='center'),
    "line6": ax.text(850, 310, "", fontsize=8, color='black', ha='center', va='center')
}

## Animate the image

def update(frame):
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

Animation = FuncAnimation(
    figure,
    update,
    frames=len(df_final_data),
    interval=1000,
    blit=False
)

Animation.save(
    Path(__file__).with_name("tram_segments_animation.mp4"),
    writer=writer,
    dpi=200
) 

plt.close(figure)

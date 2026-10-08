import pandas as pd
import numpy as np
import os
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.animation import FuncAnimation
from matplotlib.colors import Normalize
from pathlib import Path



## Test files for Dani
testfile_dani =  os.path.join(r'C:\Users\daniv\Documents\AA_TU Delft\Msc Transport, Infrastuctuur en Logistiek\TIL Y1\TIL Python Programming\Project', 'test_final_data.xlsx')
testdf_dani = pd.read_excel(testfile_dani)
#print(testdf_dani.head())

## kaart met drukte per tramsegment, geanimeerd over de tijd

background_image = mpimg.imread(Path(__file__).parent.parent / "Campus map + new tramline.png")
figure, ax = plt.subplots(figsize=(10, 8))
ax.imshow(background_image)

import os
print(os.getcwd())


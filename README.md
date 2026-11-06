# Assessing the Schedule of HTM Tram 19 Based on Estimated Student Demand

**TIL6022 TIL Python Programming (2026/27 Q1)**

**6th of November, 2026**

**Repository link:** https://github.com/TIL6022-Python-Programming/Group-17

**Project Group 17**

**Contributors:**
- Dani van der Eijk [@Itsjdrummerboy](https://github.com/Itsjdrummerboy)
- Frank van der Greft [@FrenkGR](https://github.com/FrenkGR)
- Gijs Lagerweij [@Guiseppec](https://github.com/Guiseppec)
- Simonas Strasunskas [@simonas0505](https://github.com/simonas0505)
- Twan van de Velde [@Twanvdvelde](https://github.com/Twanvdvelde)


## 1. Overview
This project investigates how the recently extended HTM Tram 19 and its schedule align with the estimated demand of university students at TU Delft. This comparison is based on openly available data, such as timetables per study programme, student population of each group therein, and the tram's schedule and capacity.


## 2. Repository Structure
- `/`: Root directory. Contains the final report (`.ipynb` and `.html`), an overview of group rules established at the beginning of the project, and the virtual environment `.yml` file.
- `/code/`: Directory for all Python code developed during for use in this project. In utils.py all functions for modules 1-5 are defined. In visualization.py all functions for the animation are defined. Main.py contains the main functions.
- `/datasets/`: Directory housing all input data used in the analysis (see also Section 3.).
- `/output_data/`: Directory housing all output as data (e.g., `.csv` or `.xslx`).
- `/output_figures/`: Directory housing all outputted figures for use in the report.


## 3. Datasets Used
The datasets used in this project are described below, together with a description of how they were acquired, as some manual labour is required in the acquisition process. This description may be used if one wishes to perform the analysis for a different set of students or time period. The location in this repository of the downloaded data is also given. 

| Description | Source | Acquisition | Location in Repository |
| --- | --- | --- | --- |
| Student schedules | [MyTimetable](https://mytimetable.tudelft.nl/schedule) | In "Timetable view", add a selection of "Programme of study" timetables, and download for a selected range of time as CSV. Do not check any of the four boxes, and use "," as column delimiter. Note that no more than 15 programmes can be added, and that no more than 25 can be displayed and downloaded, at a time. | `/datasets/All_{i}_csv.csv` with `i` in [1,8] |
| Study programme data | [Studiekeuze123](https://www.studiekeuze123.nl/opleidingen) | For each study, locate its page and manually copy the statistics under the subpage "Tijdens de opleiding". Not all metrics are used in this code; only total number of registered students and number of registered first-year students | `/datasets/study_data.csv` |
| Additional study programme data | [TU Delft - Master programmes](https://www.tudelft.nl/onderwijs/opleidingen/masters) and [TU Delft - Facts and Figures](https://www.tudelft.nl/en/about-tu-delft/organisation/facts-and-figures) | Certain data is not available on Studiekeuze123, which was instead collected from the university's website. This includes the duration of the study programme, fraction of international students, and the study's "base" building. Additionally, the combined BSc TW/TN does not have a page on Studiekeuze123, so its demographics were solely taken from here. | `/datasets/study_data.csv` |
| Tram schedule | HTM | Manually looked up the schedule for one day. HTM doesn't provide tram schedules for far in the future. | `/datasets/daily_dienstregeling.csv` |


## 4. Installation Guide

To reproduce the analysis presented in the report, the following procedure is required:
1. Clone the repository from the link above
2. Create and activate the Conda virtual environment using `environment.yml`
3. If applicable, download data for a different set of student groups or time following the "Acquisition" descriptions above
4. Run the file `main.py`
    - Outputs will be saved to `/output_data/` and `/output_figures/`




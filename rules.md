# Rules during coding

## General coding rules
- Work in your own branch and make commits OFTEN
- Make a pull request to main only when your whole block from the functional flow is complete and tested, you have pulled from main, and checked that the integration of your code with existing code is good
- Make functions in `utils.py` in your own function - these will be combined in one ipynb later
- Follow PEP8 for variable naming
- All functions must have docstrings and preferably type-hinting


## Specific coding rules
- TU Delft buildings: denote using official building number, as string type, not integer
- Student groups: FF-PP-YX-GrY, where FF is the abbreviation of the faculty or programme owner (e.g. ME, AS, CEG, EEMCS), PP the abbreviation of the programme (e.g. KT, WB, TI; omitted if the faculty has only one programme), X the BSc year (1, 2, 3), and Y the group number or group code (e.g. 4 or A1). Parts are separated by hyphens.
- Use `datetime` objects for any time-related data

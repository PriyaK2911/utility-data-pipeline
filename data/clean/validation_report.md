# Validation report

Raw rows: substations=91, lines=155
Columns kept: substations=17, lines=15

## Cleaning
- Substations: 0 fully duplicated row(s) removed
- Lines: 3 fully duplicated row(s) removed
- substations.SOURCEDATE: 0 value(s) could not be read as a date
- substations.VAL_DATE: 0 value(s) could not be read as a date
- lines.SOURCEDATE: 0 value(s) could not be read as a date
- lines.VAL_DATE: 0 value(s) could not be read as a date
- Note: dates like 03-05-2017 are ambiguous (day-first or month-first). Confirm the source format before relying on them.

## Checks: substations
- Duplicate IDs: 0
- Missing or invalid coordinates: 0
- Status NOT AVAILABLE: 1

## Checks: transmission lines
- Rows sharing a duplicate ID (kept and flagged): 0
- Status NOT AVAILABLE (kept and flagged): 21
- Lines starting and ending at the same substation: 0

## Checks: network connectivity
- Line endpoints not found in the substation layer: 41 (26 distinct names)
  These may sit outside the study area, so treat them as flags to review, not errors.
  Examples: BASTROP ENERGY CENTER, BUDA, CLEAR SPRINGS, DECKER CREEK, ELGIN SWITCHING, FRIENDSHIP, GARFIELD, HOLLY STREET, KENT, LAGO VISTA
- Substations with no line attached: 3
- Substations whose LINES attribute differs from lines found here: 22 (informational, lines may be clipped to the study area)

## Output
- Substations: 91 rows -> data\clean\substations_clean.csv
- Lines: 152 rows -> data\clean\lines_clean.csv
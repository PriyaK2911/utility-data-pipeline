# Spatial check

Substations read: 91 (skipped, not points: 0)
Lines read: 152 (skipped, no line geometry: 0; exact duplicates dropped: 3)
Snap tolerance: 300 m
Each line end is matched to the nearest substation. For lines made of several parts, the start of the first part and the end of the last part are used.

## Snap distances (nearest substation to each line end)
- Line ends within tolerance: 266 of 304 (median distance 0 m)
- Ends just outside tolerance (300 to 900 m): 1. If this number is large, try a bigger --tolerance.

## Line check results
- OK: 113
- ONE_END_OUTSIDE: 32
- BOTH_ENDS_SAME_SUBSTATION: 3
- NO_SUBSTATION_NEARBY: 3
- NAME_MISMATCH: 1
- OK: both ends touch substations whose names match SUB_1 and SUB_2
- ONE_END_OUTSIDE: one end touches the matching substation, the other leaves the extract
- NAME_MISMATCH: the geometry touches a different substation than SUB_1 / SUB_2 say
- NO_SUBSTATION_NEARBY: neither end is near any substation in the layer

Lines to review (first 15):
  - line 313060 [BOTH_ENDS_SAME_SUBSTATION]: attributes say HOLLY POWER PLANT / NOT AVAILABLE, geometry touches HOLLY POWER PLANT / HOLLY POWER PLANT
  - line 309962 [NAME_MISMATCH]: attributes say HOLLY STREET / PEDERNALES, geometry touches HOLLY POWER PLANT / PEDERNALES
  - line 310014 [BOTH_ENDS_SAME_SUBSTATION]: attributes say DECKER / DECKER CREEK, geometry touches DECKER / DECKER
  - line 304352 [NO_SUBSTATION_NEARBY]: attributes say LYTTON SPRINGS / GARFIELD, geometry touches (none) / (none)
  - line 304626 [NO_SUBSTATION_NEARBY]: attributes say BASTROP ENERGY CENTER / LYTTON SPRINGS, geometry touches (none) / (none)
  - line 309017 [BOTH_ENDS_SAME_SUBSTATION]: attributes say HOLLY STREET / HOLLY POWER PLANT, geometry touches HOLLY POWER PLANT / HOLLY POWER PLANT
  - line 307451 [NO_SUBSTATION_NEARBY]: attributes say WOLF LANE / WYLDWOOD, geometry touches (none) / (none)
  Full list: data/clean/line_endpoint_snaps.csv

## Substations that share a name
- Names used more than once: 1
  - MARSHALL FORD: ID 301485 at (30.3900, -97.9075), lines snapped here: 5
  - MARSHALL FORD: ID 309475 at (30.3892, -97.9092), lines snapped here: 5
  Use the ID, not the name, to tell these apart.

## Connectivity from the snapped geometry
- Nodes: 114, edges: 136
- Components: 7; largest has 100 nodes (88%)
- Isolated substations: 3
- Compare these numbers with data/clean/network_report.md (the name-based version).

## Isolated substations: closest line end
- BRACKENRIDGE (ID 300028): closest line end is line 301645, 1,896 m away
- HARRIS (ID 307371): closest line end is line 306258, 1,531 m away
- UNKNOWN307170 (ID 307170): closest line end is line 312978, 66 m away
  A small distance suggests the tolerance is too tight. A large one suggests a real data gap.
# Network report

Lines read: 152
- Left out because STATUS is not IN SERVICE (--in-service-only): 0
- Left out because SUB_1 or SUB_2 is blank or 'NOT AVAILABLE': 1

## Graph summary
- Nodes: 115 (90 from the substation layer, 25 only named by lines)
- Edges (lines): 151
- Substation names used more than once: 1 (MARSHALL FORD)
  Nodes are keyed by name, so duplicates are merged into one node.
- Pairs of substations joined by more than one line: 11

## Connected components
- Components: 7
- Largest component: 100 nodes (87% of the network)
- Component 2: 6 node(s): CLEAR SPRINGS, ELGIN SWITCHING, UNKNOWN304304, UNKNOWN304621, UNKNOWN307710, ZORN
- Component 3: 4 node(s): COLTON, ELROY, WOLF LANE, WYLDWOOD
- Component 4: 2 node(s): SIM GIDEON, WEBBERVILLE
- Component 5: 1 node(s): BRACKENRIDGE
- Component 6: 1 node(s): UNKNOWN307170
- Component 7: 1 node(s): HARRIS

## Isolated substations (in the layer, no usable line)
- Count: 3
  - BRACKENRIDGE
  - HARRIS
  - UNKNOWN307170

## Line endpoints not in the substation layer
- Count: 25
- Possible spelling mismatches (similarity 0.8 or higher, ID-style names skipped): 0
- Full list saved to data/clean/unmatched_endpoints.csv
  Names with no close match are most likely outside the Austin extract.

(No --start given, so the demo uses the best-connected substation: MARSHALL FORD)

## Trace: everything within 2 hop(s) of MARSHALL FORD
- Reached 25 other node(s)
- 1 hop(s): BULLICK HOLLOW, HAMILTON, HICROSS, LAGO VISTA (outside layer), MCNEIL, SPICEWOOD, TRADING POST (outside layer), UNKNOWN306307 (outside layer)
- 2 hop(s): ANGUS VALLEY, BALCONES, BURLESON, CEDAR VALLEY, DECKER, DESSAU, FISKVILLE, HARRIS BRANCH, JUSTIN LANE, LYTTON SPRINGS (outside layer), PILOT KNOB, RIVERPLACE, SALEM WALK, SUMMIT, TAP302710, TAP302743, WILLIAMSON
# Refresh the Morning Board, Master Double List and pairs card (every load)

1. `python3 tools/hist-sync.py <history.json from NumberState hist/> <same path>` (adds the new draws to History Search).
2. Engine export (if /home/claude/engine exists): copy daily-results.js, island-results.js, p5-results.js to /home/claude/work/live/ns/,
   then `python3 /home/claude/engine/export_watch.py --out /tmp/exp.json`. Otherwise pass `-` (no watch marks, no hits).
3. First read NumberState's live mb-data.js and pass it as KEEP_MB=<path> (keeps the owner's own pairs for today).
   `python3 tools/morning-build.py <history.json> </tmp/exp.json or -> tools/mdl-dec11.json <outdir> <YYYY-MM-DD Chicago> [earlier exports, comma list]`
4. Write `window.NS_MDL=` + mdl-data.json + `;` to mdl-data.js.
5. Patch-publish (base_version = live version; check the live files' sha first, the owner edits these apps too):
   - NumberState: mb-data.js, mdl-data.js, pairs-today.js, hist/history.json
   - Trip Watch and Tic Tap Due: mb-data.js
   Never change any other file. Numbers and states only, no book names.

# Data fix Dec 28, 2026
Iowa Pick 3 and Pick 4 history from 2017-07-01 to 2022-09-30 (1,918 days) was an exact copy of Indiana. Those Iowa days were removed from History Search data (tools/fix_iowa.py). Real Iowa numbers for those days are not in the records.

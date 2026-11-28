import json, sqlite3, sys
p=sys.argv[1]
with sqlite3.connect(p) as c:
 c.row_factory=sqlite3.Row
 tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'dataset_%' ORDER BY name")]
 cols={t:[r[1] for r in c.execute(f'PRAGMA table_info("{t}")')] for t in tables}
 print(json.dumps({'tables':tables,'columns':cols},indent=2))

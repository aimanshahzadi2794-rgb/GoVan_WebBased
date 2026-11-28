import json, sqlite3, sys
from pathlib import Path
p=Path(sys.argv[1]); out=Path(sys.argv[2])
tables=['users','organizations','vehicles','routes','trips','bookings','guardian_links']
with sqlite3.connect(p) as c:
 c.row_factory=sqlite3.Row
 snap={t:[dict(r) for r in c.execute(f'SELECT * FROM "{t}" ORDER BY id')] for t in tables}
out.write_text(json.dumps(snap,sort_keys=True,indent=2,default=str),encoding='utf-8')
print(json.dumps({t:len(rows) for t,rows in snap.items()},sort_keys=True))

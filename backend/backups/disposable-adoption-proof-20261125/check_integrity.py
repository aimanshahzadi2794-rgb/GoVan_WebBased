import json, sqlite3, sys
p=sys.argv[1]
with sqlite3.connect(p) as c:
 print(json.dumps({'foreign_key_check':c.execute('PRAGMA foreign_key_check').fetchall(),'integrity_check':c.execute('PRAGMA integrity_check').fetchall()}))

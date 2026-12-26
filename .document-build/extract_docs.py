from docx import Document
from pathlib import Path
import json, sys
sys.stdout.reconfigure(encoding="utf-8")

def read_doc(path):
    doc=Document(path)
    result=[]
    for i,p in enumerate(doc.paragraphs):
        text=p.text.strip()
        if text:
            result.append({"type":"p","index":i,"style":p.style.name if p.style else "","text":text})
    for ti,t in enumerate(doc.tables):
        result.append({"type":"table","index":ti,"rows":[[c.text.strip() for c in row.cells] for row in t.rows]})
    return {"path":str(path),"sections":len(doc.sections),"paragraphs":len(doc.paragraphs),"tables":len(doc.tables),"content":result}

def table_index(path):
    doc=Document(path)
    needles=("firebase","firestore","smartfleet","smart fleet","pk r 1,200","1,200","500 million","100 million","2 million","306,200","21,389","break-even","break even","5–10 seconds","5-10 seconds","5–10 paying","payments","payment gateway","ride sharing","ride-sharing","rfid","billing","lives","real-time","real time","supabase")
    for i,t in enumerate(doc.tables):
        cells=[c.text.strip() for row in t.rows for c in row.cells]
        joined=" | ".join(cells)
        relevant=[n for n in needles if n in joined.lower()]
        if relevant:
            print(json.dumps({"table":i,"rows":len(t.rows),"cols":len(t.columns),"terms":relevant,"preview":cells[:12],"text":joined},ensure_ascii=False))

paths=sys.argv[1:]
if "--tables" in paths:
    paths.remove("--tables")
    for path in paths: table_index(path)
    raise SystemExit
for path in paths:
    print(json.dumps(read_doc(path),ensure_ascii=False))

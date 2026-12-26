from docx import Document
from lxml import etree
from pathlib import Path
import json

src=Document(r"C:\Users\Hanan\Desktop\FYP FALL 2026\Template-07 - Final Project Report-Entereprennural Ctaegory -v1.0.docx")
out=Document(r"C:\Users\Hanan\Desktop\GoVan_WebBased\output\GoVan_Final_Report_SRS_Aligned.docx")
def xml(node):
    return etree.tostring(node, method="c14n") if node is not None else b""
def run_props(p):
    return [xml(r._r.rPr) for r in p.runs]
def para_props(p):
    return xml(p._p.pPr)
def walk_tables(d):
    for ti,t in enumerate(d.tables):
        for ri,row in enumerate(t.rows):
            for ci,c in enumerate(row.cells):
                for pi,p in enumerate(c.paragraphs):
                    yield (ti,ri,ci,pi),p

issues=[]
if len(src.paragraphs)!=len(out.paragraphs): issues.append(f"paragraph count {len(src.paragraphs)} != {len(out.paragraphs)}")
if len(src.tables)!=len(out.tables): issues.append(f"table count {len(src.tables)} != {len(out.tables)}")
for i,(a,b) in enumerate(zip(src.paragraphs,out.paragraphs)):
    if para_props(a)!=para_props(b): issues.append(f"paragraph spacing/layout properties changed at P{i}")
    if run_props(a)!=run_props(b): issues.append(f"run formatting/font properties changed at P{i}")
for (key,a),(key2,b) in zip(walk_tables(src),walk_tables(out)):
    if key!=key2: issues.append(f"table traversal mismatch {key} vs {key2}"); break
    if para_props(a)!=para_props(b): issues.append(f"table paragraph spacing/layout properties changed at {key}")
    if run_props(a)!=run_props(b): issues.append(f"table run formatting/font properties changed at {key}")
if len(src.sections)!=len(out.sections): issues.append("section count changed")
for i,(a,b) in enumerate(zip(src.sections,out.sections)):
    for field in ("page_width","page_height","top_margin","bottom_margin","left_margin","right_margin"):
        if getattr(a,field)!=getattr(b,field): issues.append(f"section {i} {field} changed")
post_chapter6=[]
for i,(a,b) in enumerate(zip(src.paragraphs,out.paragraphs)):
    if i>=819 and a.text!=b.text: post_chapter6.append(f"P{i}")
for i,(a,b) in enumerate(zip(src.tables,out.tables)):
    if i>=110:
        ta=[[c.text for c in row.cells] for row in a.rows]
        tb=[[c.text for c in row.cells] for row in b.rows]
        if ta!=tb: post_chapter6.append(f"T{i}")
print(json.dumps({"paragraph_count":len(out.paragraphs),"table_count":len(out.tables),"sections":len(out.sections),"format_findings":issues[:50],"format_finding_count":len(issues),"changes_after_chapter_6":post_chapter6[:50],"post_chapter6_change_count":len(post_chapter6)},ensure_ascii=False,indent=2))

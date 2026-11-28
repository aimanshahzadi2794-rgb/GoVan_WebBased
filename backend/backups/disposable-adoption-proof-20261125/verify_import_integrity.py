import json, sqlite3, sys
p=sys.argv[1]
with sqlite3.connect(p) as c:
 maps=c.execute('SELECT source_entity,target_table,COUNT(*) FROM dataset_import_map GROUP BY source_entity,target_table ORDER BY source_entity').fetchall()
 source_count=c.execute('SELECT COUNT(*) FROM dataset_source_rows').fetchone()[0]
 mapped=c.execute('SELECT COUNT(*) FROM dataset_import_map').fetchone()[0]
 unresolved=c.execute('SELECT COUNT(*) FROM dataset_source_rows s LEFT JOIN dataset_import_map m ON m.source_name=s.source_name AND m.source_entity=s.source_entity AND m.source_id=s.source_id WHERE m.id IS NULL').fetchone()[0]
 dangling=[]
 for entity,target,count in maps:
  missing=c.execute(f'SELECT COUNT(*) FROM dataset_import_map m LEFT JOIN "{target}" t ON t.id=m.target_id WHERE m.source_entity=? AND t.id IS NULL',(entity,)).fetchone()[0]
  if missing:dangling.append({'entity':entity,'target':target,'missing_targets':missing})
 report={'mappings':mapped,'source_payload_rows':source_count,'unresolved_source_rows':unresolved,'mapping_counts':maps,'dangling_mappings':dangling,'foreign_key_check':c.execute('PRAGMA foreign_key_check').fetchall(),'integrity_check':c.execute('PRAGMA integrity_check').fetchall()}
 print(json.dumps(report,indent=2,default=list))
 open(sys.argv[2],'w',encoding='utf-8').write(json.dumps(report,indent=2,default=list))
 sys.exit(0 if mapped==112414 and unresolved==0 and not dangling and not report['foreign_key_check'] and report['integrity_check']==[('ok',)] else 1)

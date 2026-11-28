import json, sqlite3, sys
from pathlib import Path
before_path, after_db, report_path = map(Path, sys.argv[1:])
before=json.loads(before_path.read_text(encoding='utf-8'))
tables=['users','organizations','vehicles','routes','trips','bookings','guardian_links']
report={'database':str(after_db.resolve()),'tables':{},'passed':True}
with sqlite3.connect(after_db) as conn:
 conn.row_factory=sqlite3.Row
 for table in tables:
  prior=before[table]
  current_cols=[r['name'] for r in conn.execute(f'PRAGMA table_info("{table}")')]
  original_cols=list(prior[0].keys()) if prior else ['id']
  missing_cols=sorted(set(original_cols)-set(current_cols))
  current=[dict(r) for r in conn.execute(f'SELECT * FROM "{table}" ORDER BY id')]
  old_by_id={r['id']:r for r in prior}
  new_by_id={r['id']:r for r in current}
  missing_ids=sorted(set(old_by_id)-set(new_by_id))
  additional_ids=sorted(set(new_by_id)-set(old_by_id))
  changed=[]
  for ident in sorted(set(old_by_id)&set(new_by_id)):
   differences={k:{'before':old_by_id[ident][k],'after':new_by_id[ident].get(k)} for k in original_cols if old_by_id[ident][k]!=new_by_id[ident].get(k)}
   if differences: changed.append({'id':ident,'columns':differences})
  item={'before_count':len(prior),'after_count':len(current),'original_columns':original_cols,'migration_added_columns':sorted(set(current_cols)-set(original_cols)),'missing_columns':missing_cols,'missing_ids':missing_ids,'additional_ids':additional_ids,'changed_original_values':changed,'passed':not (missing_cols or len(prior)!=len(current) or missing_ids or additional_ids or changed)}
  report['tables'][table]=item
  report['passed'] &= item['passed']
report_path.write_text(json.dumps(report,indent=2,sort_keys=True),encoding='utf-8')
print(json.dumps({t:{'before':v['before_count'],'after':v['after_count'],'added_columns':v['migration_added_columns'],'missing_ids':v['missing_ids'],'additional_ids':v['additional_ids'],'changed':len(v['changed_original_values']),'passed':v['passed']} for t,v in report['tables'].items()},indent=2))
print('preservation_passed='+str(report['passed']))
sys.exit(0 if report['passed'] else 1)

import json
from pathlib import Path
r=Path(r'C:\Users\HP EliteDesk i5\Desktop\Closer_AW_Rebuttal_Library')
c=r/'catalog.json';p=r/'03_Popup_Config'/'popup_order.json'
catalog=json.loads(c.read_text(encoding='utf-8-sig'));cfg=json.loads(p.read_text(encoding='utf-8-sig'))
item={'id':'NIN-001','objection_id':'not_interested','title':"I'm not interested — payment concern clarification",'file':'01_Drafts/Im_Not_Interested/04_Im_Not_Interested_EN_DRAFT.txt','status':'draft','approved_by':None,'approved_at':None}
assert not any(x['id']=='NIN-001' for x in catalog['rebuttals'])
catalog['rebuttals'].append(item)
assert 'not_interested' not in cfg['objections']
cfg['objections']['not_interested']={'display_name':"I'm not interested",'trigger_phrases':["I'm not interested"],'primary_id':'NIN-001','secondary_id':None,'reserve_ids':[],'manual_override_allowed':True,'safety_note':'Never present after firm refusal, opt-out, or do-not-call request'}
assert cfg['active_in_live_copilot'] is False
c.write_text(json.dumps(catalog,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
p.write_text(json.dumps(cfg,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print('REGISTERED')

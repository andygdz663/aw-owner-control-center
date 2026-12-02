import json
from pathlib import Path
root=Path(__file__).resolve().parent.parent
cp=root/'catalog.json';pp=root/'03_Popup_Config'/'popup_order.json'
c=json.loads(cp.read_text(encoding='utf-8-sig'));p=json.loads(pp.read_text(encoding='utf-8-sig'))
item={'id':'CBK-001','objection_id':'callback_request','title':'Can you call me back?','file':'01_Drafts/Callback_Request/04_Callback_Request_EN_DRAFT.txt','status':'draft','approved_by':None,'approved_at':None}
existing=[r for r in c['rebuttals'] if r['id']==item['id']]
if existing: assert existing==[item]
else: c['rebuttals'].append(item)
entry={'display_name':'Can you call me back?','trigger_phrases':['Can you call me back?','Can I call you back?'],'primary_id':'CBK-001','secondary_id':None,'reserve_ids':[],'manual_override_allowed':True}
assert p['objections'].get('callback_request',entry)==entry
p['objections']['callback_request']=entry
assert p['active_in_live_copilot'] is False
cp.write_text(json.dumps(c,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
pp.write_text(json.dumps(p,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print('CALLBACK_DRAFT_REGISTERED')

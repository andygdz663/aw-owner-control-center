from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent.parent
catalog_path=ROOT/'catalog.json'
config_path=ROOT/'03_Popup_Config'/'popup_order.json'
catalog=json.loads(catalog_path.read_text(encoding='utf-8-sig'))
config=json.loads(config_path.read_text(encoding='utf-8-sig'))
entries=[
('THK-001','think_about_it','Money concern','01_Drafts/I_Want_To_Think_About_It/01_LEFT_Money_EN_DRAFT.txt'),
('THK-002','think_about_it','Spouse review','01_Drafts/I_Want_To_Think_About_It/02_UP_Spouse_EN_DRAFT.txt'),
('WHY-001','why_calling','Why are you calling','01_Drafts/Why_Are_You_Calling/05_Why_Are_You_Calling_EN_DRAFT.txt'),
('COV-001','already_covered','Factory warranty why now','01_Drafts/I_Already_Have_Coverage/06_Factory_Warranty_Why_Get_It_Now_EN_DRAFT.txt'),
('CAR-001','care_for_car','Maintenance','01_Drafts/I_Take_Good_Care_Of_My_Car/07A_Maintenance_PRIMARY_EN_DRAFT.txt'),
('CAR-002','care_for_car','Repair cost','01_Drafts/I_Take_Good_Care_Of_My_Car/07C_Repair_Cost_SECONDARY_EN_DRAFT.txt'),
('CAR-003','care_for_car','Insurance comparison','01_Drafts/I_Take_Good_Care_Of_My_Car/07B_Insurance_RESERVE_EN_DRAFT.txt'),
('INF-001','send_information','Send information first','01_Drafts/Send_Me_Information_First/08A_Send_Me_Information_First_PRIMARY_EN_DRAFT.txt'),
('BUD-001','on_budget','Family budget','01_Drafts/Im_On_A_Budget/09B_Im_On_A_Budget_PRIMARY_EN_DRAFT.txt')]
by_id={x['id']:x for x in catalog['rebuttals']}
for rid,oid,title,rel in entries:
    assert (ROOT/rel).is_file(),rel
    item={'id':rid,'objection_id':oid,'title':title,'file':rel,'status':'draft','approved_by':None,'approved_at':None}
    if rid in by_id: assert by_id[rid]==item,'Conflicting ID '+rid
    else: catalog['rebuttals'].append(item)
def add(oid,name,phrases,primary,secondary=None,reserve=None):
    setup={'display_name':name,'trigger_phrases':phrases,'primary_id':primary,'secondary_id':secondary,'reserve_ids':reserve or [],'manual_override_allowed':True}
    old=config['objections'].get(oid)
    if old is not None: assert old==setup,'Conflicting objection '+oid
    else: config['objections'][oid]=setup
add('think_about_it','I want to think about it',['I want to think about it'], 'THK-001','THK-002')
add('why_calling','Why are you calling',['Why are you calling','Why do I need this'], 'WHY-001')
add('already_covered','I already have coverage',['I have factory warranty','I already have coverage'], 'COV-001')
add('care_for_car','I take good care of my car',['I take good care of my car','I maintain my car'], 'CAR-001','CAR-002',['CAR-003'])
add('send_information','Send me information first',['Can you send me information first','Send me the paperwork'], 'INF-001')
add('on_budget',"I'm on a budget",["I'm on a budget",'Fixed income','Tight budget'], 'BUD-001')
assert config['active_in_live_copilot'] is False
catalog_path.write_text(json.dumps(catalog,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
config_path.write_text(json.dumps(config,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print('INTEGRATED',len(catalog['rebuttals']),'drafts',len(config['objections']),'objections; live disabled')

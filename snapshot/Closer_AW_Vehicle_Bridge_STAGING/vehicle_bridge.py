"""Manual NHTSA vehicle lookup; no inbound server."""
import json, re, threading, urllib.request, urllib.parse, urllib.error
from pathlib import Path

STATE = Path(__file__).with_name("vehicle_state.json")
lock = threading.Lock()
current = {"year":"","make":"","model":"","complaints":[],"component_issues":{"mechanical":[],"electrical":[]},"status":"Enter vehicle manually"}
YEAR = re.compile(r"^(?:19|20)\d{2}$")
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 .\-/]{0,49}$")
def valid(v):
    return isinstance(v,dict) and YEAR.fullmatch(str(v.get("year",""))) and all(NAME.fullmatch(str(v.get(k,""))) for k in ("make","model"))

COMPONENTS = {
 "mechanical": {
  "Transmission pump": r"\b(?:transaxle|transmission)\s+(?:oil\s+)?pump\b",
  "Transmission": r"\btransmission\b|\btransaxle\b|\bgearbox\b",
  "Radiator fan": r"\bradiator\s+fan\b|\bcooling fan\b",
  "Radiator": r"\bradiator\b",
  "Fuel injector": r"\bfuel injectors?\b|\binjectors?\b",
  "Fuel pump": r"\bfuel pump\b",
  "Crankshaft position sensor": r"\bcrank\s*shaft(?: position)? sensor\b",
  "Engine": r"\bengine\b|\bengine stall(?:s|ed|ing)?\b",
  "Steering rack and pinion": r"\brack and pinion\b",
  "Steering system": r"\bsteer(?:ing)?\b",
  "Brake system": r"\bbrak(?:e|es|ing)\b",
  "Suspension": r"\bsuspension\b|\bshock absorbers?\b|\bstruts?\b",
  "Water pump": r"\bwater pump\b",
  "Exhaust system": r"\bexhaust\b|\bcatalytic converter\b",
 },
 "electrical": {
  "Electric power steering (EPS)": r"\belectric power steering\b|\bEPS\b",
  "Alternator": r"\balternator\b",
  "Battery": r"\bbatter(?:y|ies)\b",
  "Wiring / electrical wiring": r"\bwiring\b|\bwire harness\b",
  "Engine control module (ECM/PCM)": r"\b(?:ECM|PCM|engine control module|powertrain control module)\b",
  "Ignition coil": r"\bignition coils?\b",
  "Starter motor": r"\bstarter motor\b|\bstarter\b",
  "Power window motor": r"\bpower window\b|\bwindow motor\b",
  "Electrical system": r"\belectrical system\b|\belectrical failure\b",
 },
}

# Broad U.S. independent-shop planning ranges in USD, not VIN-specific quotes.
# Values are (parts_low, parts_high, labor_low, labor_high).
REPAIR_ESTIMATES = {
 "Transmission pump": (300,1200,600,1800), "Transmission": (1800,4500,1000,2500),
 "Radiator fan": (100,450,100,350), "Radiator": (150,600,150,500),
 "Fuel injector": (150,800,150,700), "Fuel pump": (150,600,200,600),
 "Crankshaft position sensor": (30,180,100,350), "Engine": (2500,8000,1500,5000),
 "Steering rack and pinion": (400,1500,400,1200), "Brake system": (250,1000,200,700),
 "Suspension": (200,1200,200,1000), "Water pump": (50,300,250,900),
 "Exhaust system": (150,2500,150,1000), "Electric power steering (EPS)": (300,1500,200,900),
 "Alternator": (150,600,100,350), "Battery": (100,350,0,100),
 "Wiring / electrical wiring": (50,800,150,1200), "Engine control module (ECM/PCM)": (250,1500,100,500),
 "Ignition coil": (40,300,80,250), "Starter motor": (100,450,100,350),
 "Power window motor": (50,250,100,300),
}
def attach_repair_estimates(component_issues):
    for category, items in component_issues.items():
        for item in items:
            values=REPAIR_ESTIMATES.get(item["name"])
            if values:
                pl,ph,ll,lh=values
                item["repair_cost"]={"currency":"USD","basis":"broad US independent-shop estimate; not vehicle-specific","parts_low":pl,"parts_high":ph,"labor_low":ll,"labor_high":lh,"total_low":pl+ll,"total_high":ph+lh}
            else:
                item["repair_cost"]=None
    return component_issues

def extract_component_issues(rows):
    found={}
    for row in rows:
        summary=str(row.get("summary") or row.get("complaintDescription") or "")
        text=summary+" "+str(row.get("components") or "")
        matched=[]
        for category,items in COMPONENTS.items():
            for name,pattern in items.items():
                if re.search(pattern,text,re.I):
                    matched.append((category,name))
        # Prefer a named subcomponent over a broad parent-system label for the same complaint.
        names={name for _,name in matched}
        if "Transmission pump" in names:
            matched=[x for x in matched if x[1]!="Transmission"]
        if "Radiator fan" in names:
            matched=[x for x in matched if x[1]!="Radiator"]
        if "Electric power steering (EPS)" in names:
            matched=[x for x in matched if x[1]!="Steering system"]
        for category,name in matched:
            key=(category,name)
            if key not in found:
                found[key]={"name":name,"reports":0,"example":summary[:420]}
            found[key]["reports"]+=1
    return {category:sorted([v for (cat,_),v in found.items() if cat==category],
                            key=lambda x:(-x["reports"],x["name"]))
            for category in ("mechanical","electrical")}

def snapshot():
    with lock: return {**current,"component_issues":{k:list(v) for k,v in current["component_issues"].items()}}
generation=0
def refresh():
    global generation
    with lock:
        if not all(current[k] for k in ("year","make","model")): return False
        generation+=1
        token=generation
        vehicle={k:current[k] for k in ("year","make","model")}
        current["complaints"]=[]
        current["component_issues"]={"mechanical":[],"electrical":[]}
        current["status"]="Refreshing NHTSA complaints…"
    threading.Thread(target=lookup,args=(vehicle,token),daemon=True).start()
    return True
def fetch_rows(make, model, year):
    query=urllib.parse.urlencode({"make":make,"model":model,"modelYear":year})
    req=urllib.request.Request("https://api.nhtsa.gov/complaints/complaintsByVehicle?"+query,headers={"User-Agent":"CloserAW-VehicleFacts/0.1"})
    try:
        with urllib.request.urlopen(req,timeout=15) as response:
            data=json.load(response)
    except urllib.error.HTTPError as exc:
        # NHTSA uses HTTP 400 for some valid zero-result searches.
        try:
            data=json.loads(exc.read().decode("utf-8","replace"))
        except Exception:
            raise
        if data.get("message")=="Results returned successfully" and data.get("count")==0:
            return []
        raise
    rows=data.get("results",[])
    return rows if isinstance(rows,list) else []

def lookup(vehicle,token=None):
    if token is None: token=generation
    try:
        variants=[vehicle["model"]]
        family_fallback=False
        if vehicle["make"].strip().casefold()=="gmc" and vehicle["model"].strip().casefold()=="sierra":
            variants=["Sierra 1500","Sierra 2500","Sierra 3500"]
            family_fallback=True
        rows=[]
        successful=[]
        for model in variants:
            part=fetch_rows(vehicle["make"],model,vehicle["year"])
            rows.extend(part)
            successful.append(model)
        component_issues=attach_repair_estimates(extract_component_issues(rows))
        summaries=[]
        for row in rows[:5]:
            text=str(row.get("summary") or row.get("complaintDescription") or "").strip()
            if text: summaries.append(text[:420])
        with lock:
            if token==generation and all(current[k]==vehicle[k] for k in vehicle):
                current["complaints"]=summaries
                current["component_issues"]=component_issues
                if family_fallback:
                    current["status"]=f"NHTSA GMC Sierra family reports: {len(rows)} returned across Sierra 1500/2500/3500; exact series not specified"
                else:
                    current["status"]=f"NHTSA reports: {len(rows)} returned for {vehicle['year']} {vehicle['make']} {vehicle['model']}; showing {len(summaries)} summaries"
    except Exception as exc:
        with lock:
            if token==generation and all(current[k]==vehicle[k] for k in vehicle):
                current["status"]=f"NHTSA lookup failed: {type(exc).__name__}: {str(exc)[:180]}"

def clear_vehicle():
    global generation
    with lock:
        generation+=1
        current.update(year="",make="",model="",complaints=[],component_issues={"mechanical":[],"electrical":[]},status="Enter vehicle manually")

def set_vehicle(year,make,model):
    global generation
    v={"year":str(year).strip(),"make":str(make).strip(),"model":str(model).strip()}
    if not valid(v): return False
    with lock:
        generation+=1
        token=generation
        current.update(v)
        current["complaints"]=[]
        current["component_issues"]={"mechanical":[],"electrical":[]}
        current["status"]="Loading NHTSA complaints..."
    threading.Thread(target=lookup,args=(v,token),daemon=True).start()
    return True


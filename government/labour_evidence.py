"""Qualify an exact archived public aggregate capture without new source access."""
import json
from decimal import Decimal
from pathlib import Path
import re
from government import city_state as state, statcan_labour_journal as journal, statcan_labour as source

FOLDER="government/evidence/statcan-labour-cma"
VERSION="qualified-statcan-labour-cma-history-v1"
CLASSIFICATION="qualified_historical_cma_labour_estimates_not_hrm"
def need(ok,msg):state.require(ok,msg)
def read(root,relative,limit):
    p=Path(root)
    for part in relative.split("/"):
        need(part not in ("",".",".."),"Unsafe labour evidence path")
        p=p/part
        need(not p.is_symlink(),"Symlink labour evidence")
    need(p.is_file() and 0<p.stat().st_size<=limit,"Missing or oversized labour evidence")
    raw=p.read_bytes();need(0<len(raw)<=limit,"Population evidence bound")
    return raw

def load_checkpoint(root=state.ROOT):
    folder=Path(root)/FOLDER
    for ancestor in (Path(root)/"government",Path(root)/"government/evidence",folder):
        need(not ancestor.is_symlink(),"Symlink labour archive")
    if not folder.exists():return None,{}
    need(folder.is_dir(),"Invalid labour archive")
    checkpoint=json.loads(read(root,FOLDER+"/checkpoint.json",262144))
    need(set(checkpoint)=={"schemaVersion","journalHead","files"} and checkpoint["schemaVersion"]=="statcan-labour-cma-journal-checkpoint-v1"
         and journal.SHA.fullmatch(checkpoint["journalHead"]),"Invalid exact journal checkpoint")
    pins=checkpoint["files"];need(type(pins) is dict and 1<=len(pins)<=1+journal.MAX_ATTEMPTS*5,"Journal file count bound")
    files={};total=0
    for path,pin in pins.items():
        need(path=="scope.json" or re.fullmatch(r"attempts/[0-9]{6}/(?:reservation|outcome)\.json",path) or
             re.fullmatch(r"raw/[0-9a-f]{64}\.json",path),"Unexpected checkpoint path")
        need(set(pin)=={"gitBlob","bytes"} and journal.SHA.fullmatch(pin["gitBlob"]),"Invalid blob pin")
        body=read(root,FOLDER+"/journal/"+path,8*1024*1024);total+=len(body)
        need(len(body)==pin["bytes"] and state.git_blob_hash(body)==pin["gitBlob"] and total<=journal.MAX_TOTAL,"Archived journal byte identity mismatch")
        files[path]=body
    folder=Path(root)/FOLDER/"journal"
    actual=set()
    for p in folder.rglob("*"):
        need(not p.is_symlink(),"Symlink journal entry")
        if p.is_file():actual.add(p.relative_to(folder).as_posix())
        else:need(p.is_dir(),"Unexpected journal entry")
    need(actual==set(files),"Unlisted archive file")
    return checkpoint,files

def second_extract(files,capture):
    """Independent direct extraction from the three immutable source bodies."""
    objects={}
    for method,digest in capture["rawSha256"].items():
        raw=files["raw/"+digest+".json"]
        need(state.digest(raw)==digest,"Labour raw SHA-256 mismatch")
        doc=json.loads(raw,parse_float=Decimal)
        need(type(doc) is list and len(doc)==1 and doc[0]["status"]=="SUCCESS","Publisher response not successful")
        obj=doc[0]["object"];need(str(obj["productId"])==str(source.PID) and obj["responseStatusCode"]==0,"Wrong labour product")
        objects[method]=obj
    meta,series,points=(objects[k] for k in source.METHODS)
    need(meta["cubeTitleEn"]==source.TITLE and meta["frequencyCode"]==6,"Labour table mismatch")
    dims={d["dimensionPositionId"]:d for d in meta["dimension"]}
    need(len(meta["dimension"])==len(dims)==3 and set(dims)=={1,2,3},"Unexpected labour dimensions")
    coord=series["coordinate"].split(".")
    need(len(coord)==10 and coord[3:]==["0"]*7 and points["coordinate"]==series["coordinate"]==capture["geography"]["coordinate"],"Labour coordinate mismatch")
    members=[]
    for i,name in enumerate(("Geography","Labour force characteristics","Statistics"),1):
        d=dims[i];need(d["dimensionNameEn"]==name,"Labour dimension title mismatch")
        match=[m for m in d["member"] if str(m["memberId"])==coord[i-1]]
        need(len(match)==1 and match[0]["terminated"]==0,"Invalid exact member")
        members.append(match[0])
    g,m,s=members
    need(g["memberNameEn"] in source.NAMES and g["classificationCode"]==source.GEO and g["vintage"]==2021
         and m["memberNameEn"]==source.MEASURE and s["memberNameEn"]==source.STATISTIC
         and series["SeriesTitleEn"]==";".join(x["memberNameEn"] for x in members)
         and series["vectorId"]==points["vectorId"]==capture["vectorId"] and series["memberUomCode"]==239
         and series["scalarFactorCode"]==series["terminated"]==0 and series["frequencyCode"]==6 and series["decimals"]==1,
         "Independent CMA, measure, unit or vector identity mismatch")
    rows=[]
    for x in points["vectorDataPoint"]:
        date=state.date(x["refPerRaw"])
        need(date.day==1 and x["refPer"]==x["refPerRaw"] and x["refPer2"]==x["refPerRaw2"]==""
             and x["frequencyCode"]==6 and x["scalarFactorCode"]==x["securityLevelCode"]==x["statusCode"]==x["symbolCode"]==0
             and x["decimals"]==1,"Unexpected labour observation grain or flag")
        value=x["value"];need(type(value) in (int,Decimal),"Invalid rate token")
        tenths=Decimal(value)*10
        need(tenths.is_finite() and tenths==tenths.to_integral_value() and 0<=tenths<=1000,"Invalid exact unemployment rate")
        rows.append({"referenceDate":date.isoformat(),"sourceRefPer":x["refPer"],"sourceRefPerRaw":x["refPerRaw"],"rateTenthsPercent":int(tenths),
                     "releaseTimeAsReported":x["releaseTime"],"statusCode":x["statusCode"],"symbolCode":x["symbolCode"]})
    rows.sort(key=lambda x:x["referenceDate"])
    months=[state.date(x["referenceDate"]).year*12+state.date(x["referenceDate"]).month for x in rows]
    need(len(rows)==5 and months==list(range(months[0],months[0]+5)) and rows==capture["observations"],"Independent labour extraction disagrees")
    return rows

def qualify(checkpoint,files,policy):
    need(checkpoint is not None and checkpoint["schemaVersion"]=="statcan-labour-cma-journal-checkpoint-v1" and journal.SHA.fullmatch(checkpoint["journalHead"]),"Exact labour checkpoint required")
    checked=journal.inspect(files,policy);last=checked["last"]
    need(last is not None and last["status"]=="captured_candidate","No successful latest labour capture")
    attempt=last["attemptId"];capture=last["capture"];reservation=journal.load_json(files,"attempts/"+attempt+"/reservation.json")
    rows=second_extract(files,capture)
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"status":"qualified_historical_context",
          "journalHead":checkpoint["journalHead"],"sourceCommit":reservation["sourceCommit"],"attemptId":attempt,
          "reservationId":last["reservationId"],"capturedAt":last["finishedAt"],"availableByDate":journal.timestamp(last["finishedAt"]).date().isoformat(),
          "table":"14-10-0459-01","title":source.TITLE,
          "geography":{"name":capture["geography"]["memberNames"][0],"type":"census metropolitan area","sgc2021":"205","boundaryVintage":2021},
          "measure":"Unemployment rate","statistic":"Estimate","unit":"tenths_percent","seasonallyAdjusted":True,
          "frequency":"monthly_three_month_moving_average","sourceReleaseTimeAsReported":capture["geography"]["releaseTime"],"vectorId":capture["vectorId"],
          "observations":rows,"latestEstimate":rows[-1],"rawSha256":capture["rawSha256"],"licence":capture["licence"],"attribution":capture["attribution"],
          "checks":{"journalReplayPassed":True,"independentExtractionMatched":True,"sameReleaseIndexedRowMatched":capture["sameReleaseIndexedRowMatched"],
                    "originalBytesVerified":True,"sourceRequestsDuringQualification":0},
          "hrmUnemploymentRate":None,"districtUnemploymentRate":None,"predictiveModelAdmissionAllowed":False,"realWorldActionAllowed":False,
          "limitations":["Halifax CMA is not the HRM census subdivision; no geographic crosswalk or district allocation is implied.",
                         "Estimates are seasonally adjusted overlapping three-month moving averages, not independent monthly observations.",
                         "Survey estimates may be revised; retained dates and capture identities do not establish current conditions or predictive validity.",
                         "No individual or employer information, current HRM rate, causal effect or actual municipal action is inferred."]}
    return {**body,"projectionId":state.identity(body)}

def public_projection(root=state.ROOT):
    checkpoint,files=load_checkpoint(root)
    return None if checkpoint is None else qualify(checkpoint,files,source.policy(root))

if __name__=="__main__":print(json.dumps(public_projection(),indent=2))

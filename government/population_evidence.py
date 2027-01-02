"""Qualify an exact archived public aggregate capture without new source access."""
import json
from decimal import Decimal
from pathlib import Path
import re
from government import city_state as state, statcan_journal as journal, statcan_population as source

FOLDER="government/evidence/statcan-population"
VERSION="qualified-statcan-population-history-v1"
CLASSIFICATION="qualified_historical_population_estimates_not_current_city_state"
def need(ok,msg):state.require(ok,msg)
def read(root,relative,limit):
    p=Path(root)
    for part in relative.split("/"):
        need(part not in ("",".",".."),"Unsafe population evidence path")
        p=p/part
        need(not p.is_symlink(),"Symlink population evidence")
    need(p.is_file() and 0<p.stat().st_size<=limit,"Missing or oversized population evidence")
    raw=p.read_bytes();need(0<len(raw)<=limit,"Population evidence bound")
    return raw

def load_checkpoint(root=state.ROOT):
    checkpoint=json.loads(read(root,FOLDER+"/checkpoint.json",262144))
    need(set(checkpoint)=={"schemaVersion","journalHead","files"} and checkpoint["schemaVersion"]=="statcan-population-journal-checkpoint-v1"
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
    """Separate direct extraction of the public series, without the adapter parser."""
    objects={}
    for name,digest in capture["rawSha256"].items():
        raw=files["raw/"+digest+".json"]
        need(state.digest(raw)==digest,"Raw SHA-256 mismatch")
        doc=json.loads(raw,parse_float=Decimal)
        need(type(doc) is list and len(doc)==1 and doc[0]["status"]=="SUCCESS","Source response unsuccessful")
        o=doc[0]["object"];need(str(o["productId"])==str(source.PID) and o["responseStatusCode"]==0,"Wrong source product")
        objects[name]=o
    meta,series,points=(objects[k] for k in source.METHODS)
    need(meta["cubeTitleEn"]==source.TITLE and meta["frequencyCode"]==12 and len(meta["dimension"])==1
         and meta["dimension"][0]["dimensionNameEn"]=="Geography","Wrong source title/grain")
    matches=[m for m in meta["dimension"][0]["member"] if m["classificationCode"]==source.GEO and m["vintage"]==2021]
    need(len(matches)==1,"Ambiguous census subdivision")
    g=matches[0];coord=".".join([str(g["memberId"])]+["0"]*9)
    need(g["memberNameEn"] in source.NAMES and g["memberUomCode"]==249 and g["terminated"]==0
         and series["coordinate"]==points["coordinate"]==coord and series["vectorId"]==points["vectorId"]==capture["vectorId"]
         and series["SeriesTitleEn"]==g["memberNameEn"] and series["memberUomCode"]==249
         and series["scalarFactorCode"]==series["decimals"]==series["terminated"]==0 and series["frequencyCode"]==12,
         "Independent geography, unit or vector binding failed")
    rows=[]
    for x in points["vectorDataPoint"]:
        date=state.date(x["refPerRaw"])
        need((date.month,date.day)==(7,1) and state.date(x["refPer"]).year==date.year
             and x["refPer2"]==x["refPerRaw2"]=="" and x["scalarFactorCode"]==x["decimals"]==x["securityLevelCode"]==0
             and x["statusCode"]==0 and x["symbolCode"]==0 and x["frequencyCode"]==12,
             "Only unflagged July 1 annual integer person observations admitted")
        value=x["value"]
        need(type(value) in (int,Decimal) and Decimal(value).is_finite() and Decimal(value)==Decimal(value).to_integral_value() and 0<value<=100_000_000,"Invalid raw person count")
        persons=int(value)
        rows.append({"referenceDate":date.isoformat(),"persons":persons,"releaseTimeAsReported":x["releaseTime"],
                     "sourceRefPer":x["refPer"],"sourceRefPerRaw":x["refPerRaw"],"statusCode":x["statusCode"],"symbolCode":x["symbolCode"]})
    rows.sort(key=lambda x:x["referenceDate"])
    need(len(rows)==5 and rows==capture["observations"],"Second extraction disagrees with capture")
    need([int(x["referenceDate"][:4]) for x in rows]==list(range(int(rows[0]["referenceDate"][:4]),int(rows[0]["referenceDate"][:4])+5)),"Annual continuity mismatch")
    return rows

def qualify(checkpoint,files,policy):
    checked=journal.inspect(files,policy);last=checked["last"]
    need(last is not None and last["status"]=="captured_candidate","No successful latest source capture in checkpoint")
    attempt=last["attemptId"];capture=last["capture"];reservation=journal.load_json(files,"attempts/"+attempt+"/reservation.json")
    rows=second_extract(files,capture)
    latest=rows[-1];first=rows[0]
    captured=journal.timestamp(last["finishedAt"]);date=captured.date().isoformat()
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"status":"qualified_historical_context",
          "journalHead":checkpoint["journalHead"],"sourceCommit":reservation["sourceCommit"],"attemptId":attempt,
          "reservationId":last["reservationId"],"capturedAt":last["finishedAt"],"availableByDate":date,
          "table":"17-10-0155-01","title":source.TITLE,"geography":{"name":capture["geography"]["memberNameEn"],
           "type":"census subdivision","sgc2021":source.GEO,"boundaryVintage":2021},
          "sourceReleaseTimeAsReported":capture["geography"]["releaseTime"],"vectorId":capture["vectorId"],
          "observations":rows,"latestEstimate":latest,"changePersons":latest["persons"]-first["persons"],
          "changeBasisPointsRounded":round((latest["persons"]-first["persons"])*10000/first["persons"]),
          "rawSha256":capture["rawSha256"],"licence":capture["licence"],"attribution":capture["attribution"],
          "checks":{"journalReplayPassed":True,"independentExtractionMatched":True,"sameReleaseIndexedRowMatched":capture["sameReleaseIndexedRowMatched"],
                    "originalBytesVerified":True,"sourceRequestsDuringQualification":0},
          "currentPopulation":None,"districtPopulation":None,"predictiveModelAdmissionAllowed":False,"realWorldActionAllowed":False,
          "limitations":["Annual July 1 population estimates, not census counts or a live population estimate.",
                         "Only the 2021-boundary Halifax census subdivision is covered. No district allocation.",
                         "The second extractor independently checks the same source bytes; it is not a second population measurement.",
                         "Evidence cutoff is inclusive by UTC calendar date; exact acquisition timestamp is retained.",
                         "No current funding, service-demand, causal or predictive model is inferred."]}
    return {**body,"projectionId":state.identity(body)}

def public_projection(root=state.ROOT):
    checkpoint,files=load_checkpoint(root)
    return qualify(checkpoint,files,source.policy(root))

if __name__=="__main__":
    print(json.dumps(public_projection(),indent=2))

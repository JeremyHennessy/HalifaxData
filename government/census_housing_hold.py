"""Replay the exact unsuccessful independent 2021 Census Profile attempt."""
import json
from pathlib import Path
from government import city_state as state, population_evidence, statcan_journal as journal

FOLDER="government/evidence/census-housing-2021-hold"
HEAD="191b501d9ea4982580992ddeba14f0ac2d35f767"
PINS={"scope.json":["3638f8df6ba2e730462e3c6beb24ad314891ba42",1237],"attempts/000001/reservation.json":["9c33cc682d4ce9a4ed399365c140881e08234128",401],"attempts/000001/outcome.json":["4f5a49a71f6004d3ad3738fd25174701cd393c8b",421]}
LANDING="https://www12.statcan.gc.ca/census-recensement/2021/dp-pd/prof/details/download-telecharger.cfm?Lang=E"
def need(ok,msg):state.require(ok,msg)

def hold(root=state.ROOT):
    files={}
    for path,(pin,size) in PINS.items():
        raw=population_evidence.read(root,FOLDER+"/"+path,16384)
        need(len(raw)==size and state.git_blob_hash(raw)==pin,"Census held journal byte identity mismatch")
        files[path]=raw
    seen=set()
    for p in (Path(root)/FOLDER).rglob("*"):
        need(not p.is_symlink(),"Symlink in Census held archive")
        if p.is_file():seen.add(p.relative_to(Path(root)/FOLDER).as_posix())
        else:need(p.is_dir(),"Unexpected held archive entry")
    need(seen==set(PINS),"Unlisted Census archive entry")
    scope=journal.load_json(files,"scope.json")
    r=journal.load_json(files,"attempts/000001/reservation.json")
    o=journal.load_json(files,"attempts/000001/outcome.json")
    need(scope["schemaVersion"]=="census-housing-profile-one-capture-v1" and scope["catalogue"]=="98-401-X2021018"
         and scope["dguid"]=="2021A00051209034" and scope["landingURL"]==LANDING and scope["maxRequests"]==2
         and scope["recurring"] is False and scope["legacyHistoryComplete"] is False
         and scope["applicationPublicationAllowed"] is False and scope["modelAdmissionAllowed"] is False,"Census scope mismatch")
    need(r["schemaVersion"]=="census-profile-reservation-v1" and r["scopeSha256"]==state.digest(files["scope.json"])
         and r["landingURL"]==LANDING and r["maxRequests"]==2 and r["workflowRunId"]=="46887849392"
         and r["sourceCommit"]=="3c558c6b5bde2f5f1268b6de5dd20030f3e994f9","Census reservation mismatch")
    finished=journal.timestamp(o["finishedAt"])
    need(o["schemaVersion"]=="census-profile-outcome-v1" and o["reservationSha256"]==state.digest(files["attempts/000001/reservation.json"])
         and finished>=journal.timestamp(r["reservedAt"]) and o["status"]=="held" and o["httpStatus"]==403
         and o["failureCode"]=="http_error" and o["sourceRequests"]==1 and o["halifaxRows"]==0
         and o["rawRetained"] is False and o["rawBytes"] is None and o["rawSha256"] is None
         and o["projectionSha256"] is None and o["applicationPublicationAllowed"] is False and o["modelAdmissionAllowed"] is False,"Census outcome mismatch")
    return {"sourceId":scope["sourceId"],"publisher":"Statistics Canada","catalogue":scope["catalogue"],"geography":scope["geography"],"dguid":scope["dguid"],
            "status":"held","journalHead":HEAD,"sourceCommit":r["sourceCommit"],"workflowRunId":r["workflowRunId"],"attemptId":"000001",
            "reservedAt":r["reservedAt"],"finishedAt":o["finishedAt"],"availableByDate":finished.date().isoformat(),
            "requestURL":LANDING,"requestMethods":["GET"],"sourceRequests":1,"observationsAdmitted":0,"httpStatus":403,"failureCode":"http_error",
            "downloadAttempted":False,"rawResponseRetained":False,"preciseCauseEstablished":False,"actualPublisherDenialEstablished":False,
            "http403Observed":True,"retryAllowed":False,"modelAdmissionAllowed":False,"applicationPublicationAllowed":False,
            "journalReplayPassed":True,"journalBytesVerified":True,"currentAccessibility":None,"licence":scope["licence"],"attribution":scope["attribution"],
            "nextAction":"Preserve the exact route hold. Do not retry the landing page or fetch the same archive through another route to bypass it.",
            "limitations":["The runner received HTTP 403 for the discovery landing URL; the reason and publisher-wide accessibility are unknown.",
                           "The linked CSV archive was never requested; no 2021 Halifax housing observation was admitted.",
                           "A public catalogue and open licence do not establish operational accessibility. No housing shortage or current baseline is inferred."]}

if __name__=="__main__":print(json.dumps(hold(),indent=2))

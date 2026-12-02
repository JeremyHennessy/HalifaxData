"""Private, read-only source intake preflight. No transport or admission.

Hashes supplied bytes and checks normalized candidate schemas; does not
authenticate a publisher, complete a history, grant reuse or issue a receipt.
Never emits raw documents, organization labels, record IDs or actual balances.
"""
import argparse
import hashlib
import json
import os
import re
import stat
from pathlib import Path
from government import source_admission, evidence_recovery, fiscal_reconciliation, district_overlap_screen, district_time

ROOT=Path(__file__).resolve().parents[1]
VERSION="private-evidence-intake-v1"
MAX_RAW=64*1024*1024
MAX_NORMALIZED=32*1024*1024
MAX_MANIFEST=65536

def need(ok,msg):
    if not ok:raise ValueError(msg)

def keys(obj,fields):
    need(type(obj) is dict and set(obj)==set(fields),"Unexpected or missing intake fields")

def sha(value):
    need(type(value) is str and re.fullmatch(r"[a-f0-9]{64}",value) is not None,"Canonical SHA-256 required")
    return value

def text(value,limit=200,nullable=False):
    if value is None and nullable:return value
    need(type(value) is str and 0<len(value)<=limit and value==value.strip() and all(ord(c)>=32 and ord(c)!=127 for c in value),"Bounded explicit text required")
    return value

def parse(raw):
    def pairs(items):
        d={}
        for k,v in items:
            need(k not in d,"Duplicate JSON property")
            d[k]=v
        return d
    def bad(_):
        raise ValueError("Nonfinite JSON number")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=bad)

def directory(path,repo):
    p=Path(path).expanduser().absolute()
    need(p.is_dir() and not any(x.is_symlink() for x in (p,*p.parents)),"Explicit regular private staging directory required")
    p=p.resolve()
    need(not p.is_relative_to(Path(repo).resolve()),"Intake must remain outside repository")
    if os.name=="posix":need(p.stat().st_mode&0o077==0,"Private directory must be mode 0700 or stricter")
    return p

def read_file(root,filename,limit):
    # Intentionally flat input; no path traversal, nested directory or archive extraction.
    need(type(filename) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}",filename) is not None and filename not in (".",".."),"Flat private filename required")
    path=root/filename
    need(not path.is_symlink(),"No symlink intake file")
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0))
    try:
        a=os.fstat(fd)
        need(stat.S_ISREG(a.st_mode) and 0<a.st_size<=limit,"Missing, nonregular or oversized input")
        if os.name=="posix":need(a.st_mode&0o077==0,"Private input must be mode 0600 or stricter")
        with os.fdopen(fd,"rb",closefd=False) as f:raw=f.read(limit+1)
        b=os.fstat(fd);visible=path.lstat()
        sig=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        need(len(raw)==a.st_size and len(raw)<=limit and sig(a)==sig(b)==sig(visible),"Input changed during read")
        return raw
    finally:os.close(fd)

def load_descriptor(root,desc,limit):
    keys(desc,("filename","sha256"))
    digest=sha(desc["sha256"])
    raw=read_file(root,desc["filename"],limit)
    need(hashlib.sha256(raw).hexdigest()==digest,"Supplied artifact hash mismatch")
    return raw

def vendor_projection(raw,source_hash,received_on):
    doc=parse(raw)
    keys(doc,("schemaVersion","perimeter","sourceArtifactSha256","currency","unit","stage","periodStart","periodEndExclusive","records"))
    need(doc["schemaVersion"]=="org-disbursement-candidate-v1" and doc["perimeter"]=="hrm" and
         doc["sourceArtifactSha256"]==source_hash and doc["currency"]=="CAD" and doc["unit"]=="integer_cad_cents" and
         doc["stage"]=="source_reported_disbursement_candidate","Explicit source, financial stage, perimeter and units required")
    first,last=district_time.day(doc["periodStart"]),district_time.day(doc["periodEndExclusive"])
    need(1<=(last-first).days<=366,"Explicit bounded reporting period required")
    received=district_time.day(received_on)
    rows=doc["records"]
    need(type(rows) is list and 0<len(rows)<=20000,"Bounded nonempty normalized payment candidate required")
    seen=set();known=0;missing=0;org=0;contract=0;project=0;invoice=0;negative=0;zero=0
    for r in rows:
        keys(r,("paymentId","organizationLabel","organizationId","paymentDate","amountCents","sourceLocator","sourceOwnedContractId","sourceOwnedProjectId","sourceOwnedInvoiceId"))
        pid=text(r["paymentId"])
        need(pid not in seen,"Duplicate candidate payment identity");seen.add(pid)
        text(r["organizationLabel"],250)
        d=district_time.day(r["paymentDate"]);need(first<=d<last,"Candidate date outside declared period")
        need(d<=received,"Candidate payment date after private receipt")
        text(r["sourceLocator"],250)
        for field in ("organizationId","sourceOwnedContractId","sourceOwnedProjectId","sourceOwnedInvoiceId"):text(r[field],nullable=True)
        amount=r["amountCents"]
        need(amount is None or type(amount) is int and abs(amount)<=10**15,"Integer cents or null required")
        if amount is None:missing+=1
        else:
            known+=1;negative+=amount<0;zero+=amount==0
        org+=r["organizationId"] is not None;contract+=r["sourceOwnedContractId"] is not None
        project+=r["sourceOwnedProjectId"] is not None;invoice+=r["sourceOwnedInvoiceId"] is not None
    return {"classification":"unadmitted_payment_projection_structure_only","candidateRows":len(rows),"reportedAmountRows":known,
            "missingAmountRows":missing,"negativeAmountRows":negative,"zeroAmountRows":zero,
            "sourceOwnedOrganizationIdPresentRows":org,"sourceOwnedContractIdPresentRows":contract,
            "sourceOwnedProjectIdPresentRows":project,"sourceOwnedInvoiceIdPresentRows":invoice,
            "identityCrosswalkVerified":False,"contractJoinVerified":False,"sourcePaymentStageVerified":False,
            "organizationOnlyPrivacyVerified":False,"paymentPopulationComplete":False,"amountAggregationAllowed":False}

def housing_projection(raw,source_hash,received_on):
    """One aggregate series, never a linked project or dwelling cohort."""
    doc=parse(raw)
    keys(doc,("schemaVersion","sourceArtifactSha256","geographyKind","geographyId",
              "geographyVintage","measure","unit","definitionLocator","adjustment",
              "methodologyVintage","observations"))
    need(doc["schemaVersion"]=="housing-aggregate-candidate-v1" and
         doc["sourceArtifactSha256"]==source_hash,"Housing candidate not bound to supplied source bytes")
    need(doc["geographyKind"] in ("hrm_municipality","halifax_cma"),
         "Separate municipal or metropolitan geography required")
    for k in ("geographyId","geographyVintage","definitionLocator","methodologyVintage"):
        text(doc[k],250)
    measures={"issued_permits":"permits","authorized_dwellings":"dwelling_units",
              "housing_starts":"dwelling_units","housing_completions":"dwelling_units"}
    need(type(doc["measure"]) is str and doc["measure"] in measures and
         measures[doc["measure"]]==doc["unit"],"Housing measure and unit mismatch")
    need(doc["adjustment"] in ("unadjusted","seasonally_adjusted"),"Explicit adjustment required")
    received=district_time.day(received_on)
    rows=doc["observations"]
    need(type(rows) is list and 0<len(rows)<=1200,"Bounded nonempty housing series required")
    previous_end=None
    known=missing=zero=0
    for row in rows:
        keys(row,("periodStart","periodEndExclusive","knownAt","count","sourceFlag","sourceLocator"))
        start=district_time.day(row["periodStart"])
        end=district_time.day(row["periodEndExclusive"])
        available=district_time.day(row["knownAt"])
        need(1<=(end-start).days<=366 and end<=available<=received,
             "Invalid housing period or evidence availability")
        need(previous_end is None or previous_end<=start,"Housing periods overlap or are unordered")
        previous_end=end
        count=row["count"]
        need(count is None or type(count) is int and 0<=count<=10**9,
             "Nonnegative integer housing count or null required")
        text(row["sourceFlag"],80)
        text(row["sourceLocator"],250)
        if count is None:missing+=1
        else:
            known+=1;zero+=count==0
    return {"classification":"unadmitted_aggregate_housing_structure_only",
            "geographyKind":doc["geographyKind"],"measure":doc["measure"],"unit":doc["unit"],
            "candidateRows":len(rows),"reportedCountRows":known,"missingCountRows":missing,
            "zeroCountRows":zero,"sourceDefinitionVerified":False,"geographyIdentityVerified":False,
            "revisionHistoryVerified":False,"sourceFlagsInterpreted":False,
            "populationComplete":False,"cohortLinkageVerified":False,"aggregationAllowed":False,
            "forecastAllowed":False}

def inspect(path,repo=ROOT):
    root=directory(path,repo)
    raw_manifest=read_file(root,"intake.json",MAX_MANIFEST)
    m=parse(raw_manifest)
    keys(m,("schemaVersion","kind","referenceId","sourceURL","providedBy","receivedOn","sourceArtifact","normalizedCandidate","legalOrder","metadata"))
    need(m["schemaVersion"]==VERSION and m["kind"] in ("finance","district","vendor_disbursements","housing_aggregate"),"Unknown intake kind")
    text(m["providedBy"],200);district_time.day(m["receivedOn"])
    url=text(m["sourceURL"],2048)
    # Unregistered candidate URLs are recorded as unqualified, never fetched.
    from urllib.parse import urlsplit
    parsed=urlsplit(url)
    need(parsed.scheme in ("http","https") and parsed.hostname and not parsed.username and not parsed.password and not parsed.fragment,"Explicit source URL required")
    original=source_admission.inspect(repo)
    recovery=evidence_recovery.inspect(repo)
    refs={r["id"]:r for r in original["entries"]}
    rid=text(m["referenceId"],80,nullable=True)
    if rid is not None:need(rid in refs and refs[rid]["url"]==url,"Exact original reference and URL mismatch")
    restricted=url in recovery["restrictions"]["reviewRequiredBeforeAnyRetryURLs"]
    roles=[m["sourceArtifact"],m["normalizedCandidate"]]
    if m["kind"]=="district":roles.extend((m["legalOrder"],m["metadata"]))
    else:need(m["legalOrder"] is None and m["metadata"] is None,"Unexpected district attachments")
    for r in roles:keys(r,("filename","sha256"))
    need(len({r["filename"] for r in roles})==len(roles) and all(r["filename"]!="intake.json" for r in roles),"Distinct immutable input roles required")
    source=load_descriptor(root,m["sourceArtifact"],MAX_RAW)
    source_hash=hashlib.sha256(source).hexdigest()
    normalized=load_descriptor(root,m["normalizedCandidate"],MAX_NORMALIZED)
    candidate_hash=hashlib.sha256(normalized).hexdigest()
    extra={}
    if m["kind"]=="finance":
        report=fiscal_reconciliation.reconcile(normalized,expected_sha256=candidate_hash)
        need(report["claimedSourceArtifactSha256"]==source_hash,"Fiscal transcription not bound to supplied source bytes")
        if report["stage"]=="audited_actual_candidate":
            need(district_time.day(report["periodEndExclusive"])<=district_time.day(m["receivedOn"]),
                 "Claimed audited actual period not complete at private receipt")
        checks={"classification":report["classification"],"perimeter":report["perimeter"],"statement":report["statement"],"arithmeticStatus":report["status"],
                "sourceScopeVerified":False,"accountingStageVerified":False,"monetaryScaleVerified":False}
    elif m["kind"]=="vendor_disbursements":
        checks=vendor_projection(normalized,source_hash,m["receivedOn"])
    elif m["kind"]=="housing_aggregate":
        checks=housing_projection(normalized,source_hash,m["receivedOn"])
    else:
        order=load_descriptor(root,m["legalOrder"],MAX_RAW)
        meta_raw=load_descriptor(root,m["metadata"],MAX_MANIFEST)
        metadata=parse(meta_raw)
        keys(metadata,("sourceArtifactSha256","geometrySha256","legalOrderSha256","idField","nameField","effectiveFrom","effectiveUntil","knownAt","declaredCoordinateFormat"))
        need(metadata["sourceArtifactSha256"]==source_hash and metadata["geometrySha256"]==candidate_hash and
             metadata["legalOrderSha256"]==hashlib.sha256(order).hexdigest(),"District metadata does not bind supplied artifacts")
        need(metadata["declaredCoordinateFormat"]=="RFC7946","Explicit coordinate format required")
        district_time.version({"geometrySha256":candidate_hash,"metadataSha256":hashlib.sha256(meta_raw).hexdigest(),"effectiveFrom":metadata["effectiveFrom"],"effectiveUntil":metadata["effectiveUntil"],"knownAt":metadata["knownAt"]})
        known=district_time.day(metadata["knownAt"],True)
        need(known is None or known<=district_time.day(m["receivedOn"]),
             "District known-at after private receipt")
        structural=district_overlap_screen.review(normalized,id_field=text(metadata["idField"],80),name_field=text(metadata["nameField"],80),expected_sha256=candidate_hash)
        checks={"classification":structural["classification"],"districtFeatureCount":structural["districtFeatureCount"],"totalVertices":structural["totalVertices"],
                "simpleRingChecksPassed":structural["simpleRingChecksPassed"],"ringsReviewed":structural["ringsReviewed"],"segmentPairChecks":structural["segmentPairChecks"],
                "strictHoleScreenPassed":structural["strictHoleScreenPassed"],"polygonsReviewed":structural["polygonsReviewed"],
                "holesReviewed":structural["holesReviewed"],"crossRingChecks":structural["crossRingChecks"],"crossRingCheckLimit":structural["crossRingCheckLimit"],
                "strictInteriorOverlapScreenPassed":structural["strictInteriorOverlapScreenPassed"],"polygonPairsReviewed":structural["polygonPairsReviewed"],
                "overlapChecks":structural["overlapChecks"],"overlapCheckLimit":structural["overlapCheckLimit"],
                "topologyValidated":False,"legalEffectiveDatesVerified":False,"geographicFitVerified":False,"officialSourceIdentityVerified":False}
        extra={"legalOrderSha256":m["legalOrder"]["sha256"],"metadataSha256":m["metadata"]["sha256"]}
    return {"schemaVersion":VERSION,"classification":"private_local_byte_binding_and_candidate_preflight_only",
            "intakeManifestSha256":hashlib.sha256(raw_manifest).hexdigest(),"kind":m["kind"],"referenceId":rid,
            "registeredReferenceIdentityMatched":rid is not None,"reviewRequiredBeforeSourceRetry":restricted,
            "rawSourceArtifactSha256":source_hash,"normalizedCandidateSha256":candidate_hash,**extra,"checks":checks,
            "sourceRequestsMade":0,"suppliedArtifactHashesMatch":True,"publisherAuthenticityVerified":False,
            "canonicalHistoryComplete":False,"independentReviewCompleted":False,"privacyAndRightsReviewed":False,
            "sourceAccessCleared":False,"collectionAuthorized":False,"migrationAuthorized":False,
            "modelAdmissionAllowed":False,"publicationAllowed":False,"actualLedgerPostings":[],
            "realWorldActionAllowed":False,
            "limits":["Private supplied copies only; byte equality does not establish origin, completeness, legal status or source semantics.",
                      "No original held source is retried. Historical and new restriction observations remain controlling.",
                      "No record contents, amounts, organization labels, raw source URLs or private paths are emitted.",
                      "Independent exact-byte source, transformation, privacy, rights and operational review remains required."]}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir",required=True)
    print(json.dumps(inspect(parser.parse_args().private_dir),indent=2))

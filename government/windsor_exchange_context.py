"""Dated public funding context; never a project ledger or model admission."""
import json
from government import city_state as state, population_evidence

PATH="government/research/20261204/windsor-exchange-funding-context.json"
BLOB="e6a13fdc1ebeb921cc1cb2a47f464addafe82f6f"
SIZE=5569
KNOWN="2026-12-04"
FLAGS=("originalSourceBytesRetained","broadReuseLicenceEstablished","sourceContentPublicationAllowed","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","actualDecisionAdopted","simulatedDecisionAdopted")
UNKNOWN=("currencyCode","currentProjectCost","currentFundingAvailable","currentSpend","approvedMunicipalContribution","currentCompletionDate","observedTrafficEffect","observedHousingCompletions","selectedAlternative")
EXPECTED=(("atf",2400000),("ntcf",23500000),("bcsf",28000000),("province",10750000))

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact Windsor funding research required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical Windsor funding record")
    state.require(d["schemaVersion"]=="windsor-exchange-funding-context-v1" and d["classification"]=="dated_primary_announcement_and_contribution_disclosure_not_project_accounts" and d["projectId"]=="windsor-street-exchange-redevelopment" and d["knownOn"]==KNOWN and d["announcedOn"]=="2026-11-27" and d["sourceAmountScale"]==1 and d["sourceCurrencySymbol"]=="$" and all(d[k] is False for k in FLAGS) and all(d[k] is None for k in UNKNOWN) and d["actualLedgerPostings"]==[],"Windsor authority or scope mismatch")
    state.require(tuple((f["id"],f["amount"]) for f in d["funding"])==EXPECTED and all(type(f["amount"]) is int and f["sourceId"]=="federal-announcement" for f in d["funding"]) and d["announcedScope"]["federalFundingConditionalOnAgreement"] is True,"Windsor funding mismatch")
    s=d["sources"]
    state.require(len(s)==2 and s[0]["id"]=="federal-announcement" and s[0]["publishedOn"]=="2026-11-27" and s[1]["id"]=="federal-disclosure" and s[1]["publishedOn"] is None and all(x["observedOn"]==KNOWN for x in s),"Windsor source chronology mismatch")
    g=d["disclosure"]
    state.require(g["reference"]=="278-2026-2027-Q2-00059" and g["agreementNumber"] is None and g["recipient"]=="Halifax Regional Water Commission" and g["recipientPerimeter"]=="halifax-water" and g["agreementStart"]=="2026-09-28" and g["agreementEnd"]=="2031-12-31" and g["linkedAnnouncementId"]=="bcsf" and g["sourceId"]=="federal-disclosure" and g["amount"]==d["funding"][2]["amount"] and g["housingUnitsExpectedToBeServed"]==5000 and g["housingUnitPrecision"]=="approximate_expected_service_not_completions" and g["transactionIdentityVerified"] is False and g["countAsAdditionalFunding"] is False,"Windsor utility disclosure or duplicate funding mismatch")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-windsor-exchange-funding-context-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,"displayedAnnouncementAmountSum":sum(f["amount"] for f in d["funding"]),"disclosureAddedToSum":False,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}

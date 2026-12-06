"""Public-safe retained prefix of the actual evidence operations journal.

Exact source branch bytes, not a live remote monitor or recurring collection.
Only already-public, bounded execution receipts are included; no private state.
"""
import json
from pathlib import Path
from government import city_state as state, population_evidence, evidence_checkpoint_journal as journal

VERSION="public-evidence-checkpoint-history-v2"
PAGE_RECORD_LIMIT=10
PAGE_BYTE_LIMIT=32000
MAX_PAGES=8
CLASSIFICATION="archived_evidence_checkins_not_live_monitor_or_policy"
FOLDER="government/evidence/evidence-checkpoints-v1"
HEAD="d981e56a7282d92a476921d16c169979dd3bccb8"
PINS={
    "scope.json":("9d1be00bd0cc0e66c2fb163a88881a38e0678da0",346),
    "receipts/000001.json":("91ca32fec008a7a873c6296b2c4d20b95d4e137c",2521),
    "receipts/000002.json":("d9fdef94c1d560560444f62208ab4f630b6f200b",2652),
    "receipts/000003.json":("2dc39bfc7f72cf05b6889ab0fe0185d0c06445fd",2652),
    "receipts/000004.json":("494b6e54ceda6077dd8cfb8f9d5d413ec2c1f3c5",2905),
    "receipts/000005.json":("ac3818c958ed0393bc966cc0eaf1b97ea52b6429",2906),
    "receipts/000006.json":("949a8002226466047177d2226b833363604e0dc3",2930),
    "receipts/000007.json":("c55be80cae470d96211386a07ac7a117c77cd39c",2907),
    "receipts/000008.json":("39b045c37466a5e02173cd76f0e5dd36e9beee5e",2906),
    "receipts/000009.json":("ab093cbce18ca4aba677765d871e7c098e1e76b2",2907),
    "receipts/000010.json":("e17b7aa3e8187443eacef46015be1cd268c21e29",2907),
    "receipts/000011.json":("7642416a6a69ec19a818ec58eda48dc24096cdc4",2907),
    "receipts/000012.json":("d1d93ae1750f182d7a0e8af354995b3514134ff7",2931),
    "receipts/000013.json":("8a533b9e0518c64c2a8c96c544b98ea227d32cf8",2931),
    "receipts/000014.json":("8a33144c6189bc41f74e2e5e0b121091d5a6fe50",2907),
    "receipts/000015.json":("90077342bb939652c02b160b448ec18b6654eb78",2931),
    "receipts/000016.json":("738ceeeca415b8b8f1e209afdb42c9a977dfe184",2931),
    "receipts/000017.json":("1be558e34d6a63ec309a2e7562f7ba76f542507a",2935),
    "receipts/000018.json":("c6cc21116abb5c67ff6e9dc150f5463ad9edfb98",2907),
    "receipts/000019.json":("b2c3867e81470c7110722a6e763fb51b4cd84834",2931),
    "receipts/000020.json":("aa516959a5983c83f35ff2dbf4481e0f0d76bdea",2908),
    "receipts/000021.json":("138258e3f19db17f206ba93e9688044f2928d1f9",2931),
    "receipts/000022.json":("7df2544a41a003dbef2801b7e8a86026459b2a36",2906),
    "receipts/000023.json":("b014aacda262d0c3dc5ace6fd5bdd0b0aeeaacd5",2931),
    "receipts/000024.json":("e0fc95ee86dba81277d524e11b3b103b50eb5fb2",2931),
    "receipts/000025.json":("6f183cc8686ac88e95b61ebab81529dfb48524aa",2908),
    "receipts/000026.json":("0396273c939f38928a23a3f6ca8f4a56bd3ada5b",2931),
    "receipts/000027.json":("6e494524ddf8296d3e49b459c1734e6e10dfee4d",2908),
    "receipts/000028.json":("cfd4ef3e2414a55980987090b4e3c0f3274fd005",2908),
    "receipts/000029.json":("492bdbc94ee290006f8526b002b3038e9dd46983",2908),
    "receipts/000030.json":("ebf20b12973c0693329d66def3cfc25db7bcdaf3",2908),
    "receipts/000031.json":("463fab1071228a1c8a0c9ac5b82525e76fde1065",2931),
    "receipts/000032.json":("f7b123ff58f8163a795086e56aed210e6d15be0f",2931),
    "receipts/000033.json":("4929e4d9f1fee1f1e8fcf32d4febeb7ef1ef617b",2907),
    "receipts/000034.json":("08970337e34157dc4805936f5b4d2ae03fadacff",2931),
    "receipts/000035.json":("8b4f8efaf4b58bff444086605c65990acc56ff47",2907),
    "receipts/000036.json":("0b6c593443c7ba6b058b0f035a2aa1515d30ad8b",2907),
    "receipts/000037.json":("1fa9f4fd99d99b92b1493065835dd3cfff58cc36",2931),
    "receipts/000038.json":("15f6fe5bcd3c24c5f018b7ddd7bb899b5cd6532b",2931),
    "receipts/000039.json":("c68f9447bb78af415606bfb9dc577b4a047ac2f9",2907),
    "receipts/000040.json":("e51892b7cbea365210461bba49f14ae36dc3149d",2907),
    "receipts/000041.json":("a38fe86dc9e79b1a969e77fe4cafc82dd794137d",2907),
    "receipts/000042.json":("70dc1409adc2c1147c9fba8f7c405aee93942033",2935),
    "receipts/000043.json":("7c0a8bc6c4a0ab8673078a1a390d23caf170b601",2931),
    "receipts/000044.json":("c551750f48f11c7882334ae1f1f0570a63b6555b",2907),
    "receipts/000045.json":("af18b0c01e078d7d6b2301ccba8d85357b85ed09",2907),
    "receipts/000046.json":("b51b7f8c3e72c54fb84afc0115143ff027d11d95",2907),
    "receipts/000047.json":("c8ed2b78fe82e4fab9e2fabb6038402132b0236e",2931),
    "receipts/000048.json":("fcbab29f70349f244bde9a605a9fb7da9a1714ea",2931),
    "receipts/000049.json":("3d3b5debd730345caf424d9279c6eaf059a9eda9",2931),
    "receipts/000050.json":("8d4f7c97c8ba3c345839777d759f08f123eecb09",2935),
    "receipts/000051.json":("cf836e902db9246f0ae38105e6e7b827facd2b7e",3109),
    "receipts/000052.json":("b999a7e28a9773207735ec58901a88e616c0f66f",3133),
}
def need(ok,msg):state.require(ok,msg)

def archive(root=state.ROOT):
    files={}
    for path,(blob,size) in PINS.items():
        raw=population_evidence.read(root,FOLDER+"/"+path,journal.MAX_FILE)
        need(len(raw)==size and state.git_blob_hash(raw)==blob,"Evidence checkpoint archive identity mismatch")
        files[path]=raw
    found=set()
    for path in (Path(root)/FOLDER).rglob("*"):
        need(not path.is_symlink(),"Symlink in checkpoint archive")
        if path.is_file():found.add(path.relative_to(Path(root)/FOLDER).as_posix())
        else:need(path.is_dir(),"Unexpected checkpoint archive entry")
    need(found==set(PINS),"Unlisted evidence checkpoint archive entry")
    return files

def bounded_pages(rows):
    """Version 2: contiguous pages retain the original v1 byte bound per page."""
    need(bool(rows) and len(rows)<=PAGE_RECORD_LIMIT*MAX_PAGES,"Checkpoint history v2 coverage exceeds bound")
    pages=[]
    for start in range(0,len(rows),PAGE_RECORD_LIMIT):
        chunk=rows[start:start+PAGE_RECORD_LIMIT]
        need(len(journal.encode(chunk))<=PAGE_BYTE_LIMIT,"Checkpoint history page exceeds byte bound")
        need([x["body"]["sequence"] for x in chunk]==list(range(start+1,start+1+len(chunk))),"Checkpoint history page sequence mismatch")
        pages.append({"firstSequence":start+1,"lastSequence":start+len(chunk),"records":chunk})
    need(len(pages)<=MAX_PAGES,"Checkpoint history exceeds page bound")
    return pages

def public_projection(root=state.ROOT):
    files=archive(root)
    rows=journal.inspect(files)
    need(bool(rows),"No observed check-in receipt")
    # The first observed run is a protected immutable prefix. Later records
    # extend the archive through exact branch pins, not rewritten history.
    first=rows[0]
    need(first["receiptId"]=="f94c8b818162794212f22e580d824f98a573b81f02cb4d5ab5e8351d417a82db" and
         first["body"]["sourceCommit"]=="3a1300ee0c506f428a8fc6e4679cd6fcca557765" and
         first["body"]["workflowRunId"]=="46909061350" and first["body"]["workflowEvent"]=="push",
         "Initial observed check-in identity mismatch")
    pages=bounded_pages(rows)
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,
          "archivedJournalHead":HEAD,"scopeGitBlob":PINS["scope.json"][0],
          "archivePins":{path:{"gitBlob":blob,"bytes":size} for path,(blob,size) in PINS.items()},
          "pages":pages,"pageRecordLimit":PAGE_RECORD_LIMIT,"pageByteLimit":PAGE_BYTE_LIMIT,
          "maximumPages":MAX_PAGES,"recordCount":len(rows),
          "chainReplayPassed":True,"originalBytesVerified":True,
          "latestArchivedObservedAt":rows[-1]["body"]["observedAt"],
          "scheduledEvidenceCheckinCount":sum(x["body"]["workflowEvent"]=="schedule" for x in rows),
          "recurringSourceAcquisitionEstablished":False,"recurringGovernmentCycleEstablished":False,
          "actualLedgerPostings":[],"realWorldActionAllowed":False,"collectionAuthorized":False,
          "privateHistoryPublished":False,
          "limitations":["Exact retained prefix, not the current remote branch tip or a live scheduler monitor.",
                         "A push or manual execution is not a scheduled run. A scheduled offline check-in is not source ingestion or government policy implementation.",
                         "Historical receipts are hash-chain replayed; this does not rerun every historical source commit.",
                         "Zero admitted observations during a check-in is an operation count, not a current city value."]}
    return {**body,"projectionId":state.identity(body)}

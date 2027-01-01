"""Strict additive public workbench packaging. No private state or research bytes."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import sys
from code_bundles import digest, bundle_id

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from government import operating_world_eighth_public, operating_world_corrective_public, operating_world_coordinated_public, operating_world_service_recovery_public, operating_world_transit_margin_public, operating_world_transit_feedback_public, operating_world_transit_public, source_admission, transfer_context, autonomous_simulation, longitudinal_simulation, population_evidence, citywide_policy, population_benchmark, citywide_frontier, citywide_trajectory, operational_source_status, operating_agenda, operating_world_public, operating_world_matched_public, operating_world_successor_public, evidence_checkpoint_public, library_service_evidence, reported_entity_context, housing_spa_context, budget_approval_context, community_wellbeing_context, homelessness_count_context, supportive_housing_context, planning_requirements_context, development_pipeline_context, planning_decision_review, building_permit_context, operating_world_paired_public, housing_construction_context, housing_transit_access_context, labour_market_context, operating_world_progression_public, utility_rate_context, development_value_context, price_index_context, operating_reassessment_public, council_intelligence_leads, budget_direction_context, adaptive_signal_context, council_decision_briefs, engagement_calendar, transit_draft_budget, mill_cove_context, market_stock_context, engagement_followup, construction_price_context, council_capital_docket, utility_traffic_notices, budget_calendar_context, municipal_road_advisory, provincial_affordability_context, november_labour_release, provincial_budget_engagement, windsor_exchange_context, robie_corridor_readiness, school_travel_context

CODE_FILES=(
    "cityos/catalog.js","cityos/evidence.js","cityos/main.js","cityos/policy-cycle.js",
    "cityos/lifecycle-model.js","cityos/lifecycle.js","cityos/browser-cycle.js","cityos/history-view.js","cityos/shell.css",
    "government/model.js","government/operations-model.js","government/procurement-model.js",
    "government/funding-model.js","government/utility-approval-model.js",
    "app/tenders.js","app/model.js","app/transfers.js","app/budget-tables.js",
    "app/water-projects.js","app/water-approvals.js","app/institution.js",
)
GENERATED="cityos/public-context.js"
EVIDENCE_PARTITION="cityos/public-evidence-checkins.js"
MAX_EVIDENCE_PARTITION=512_000
# This replayed public projection grows independently of static module size.
# Keep generation and retention aligned; do not raise the static-code limit.
MAX_GENERATED_CONTEXT=1_048_576
PINNED={
    "government/source-map.json":"a51a338929182a2222e269aa972b88829c0d1b9a",
    "government/authority.json":"5ebd5112789b9320f8660e0ab59dfe56eb6028bb",
}
def need(ok,message):
    if not ok:raise ValueError(message)
def read(root,path,limit=2_000_000):
    p=Path(root)
    for part in PurePosixPath(path).parts:
        need(part not in ("",".",".."),"Invalid public build path")
        p=p/part
        need(not p.is_symlink(),"Symlink in workbench input")
    need(p.is_file() and 0<p.stat().st_size<=limit,"Missing or oversized workbench input: "+path)
    raw=p.read_bytes()
    need(len(raw)<=limit,"Oversized workbench input")
    return raw
def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
def registry(root,validated):
    code=read(root,"cityos/catalog.js").decode()
    prefix="Object.freeze(";end=".map(e=>"
    need(code.count(prefix)>=1 and end in code,"Registry syntax")
    entries=json.loads(code.split(prefix,1)[1].split(end,1)[0])
    need(len(entries)==39 and len({e["path"] for e in entries})==39,"Exact registry population")
    for e in entries:
        path,receipt=e["path"],e["reviewPath"]
        need(path in validated and receipt in validated,"Workbench evidence not in original verified public allowlist")
        a,r=read(root,path),read(root,receipt)
        need(len(a)==e["artifactBytes"] and len(r)==e["receiptBytes"] and git_blob(a)==e["artifactGitBlob"] and git_blob(r)==e["receiptGitBlob"],"Registry exact byte identity mismatch: "+e["id"])
        j=json.loads(r)
        need(j["status"]=="accepted" and j["reviewedOn"]==e["reviewedOn"] and j["indexSha256" if e["id"]=="tenders" else "bundleSha256"]==digest(a),"Registry receipt binding mismatch")
    return entries
def safe_context(root):
    # Derive an explicitly limited navigation projection; never copy the private
    # research docket or legal-source claims into public artifacts.
    source_admission.inspect(root)
    docs={}
    for path,pin in PINNED.items():
        raw=read(root,path);need(git_blob(raw)==pin,"Research routing input changed");docs[path]=json.loads(raw)
    m,a=docs["government/source-map.json"],docs["government/authority.json"]
    need(a["realWorldActionAllowed"] is False and a["automaticDecisionApproval"] is False and all(r["canExecute"] is False for r in a["roles"]),"Authority gate")
    departments={k:{"name":v["name"],"gaps":v["gaps"]} for k,v in m["departments"].items()}
    refs=[{k:r[k] for k in ("id","originalURL","title","departments")} for r in m["mapping"]]
    collections=[{k:c[k] for k in ("id","sourcePath","departments")} for c in m["collections"]]
    authority={"classification":"hypothetical_roles_and_unqualified_action_domains_only",
               "roles":[{k:r[k] for k in ("id","responsibility","canExecute")} for r in a["roles"]],
               "register":[{"domain":r["domain"],"authorizer":"Not established","operator":"Not established","status":"action_specific_review_required"} for r in a["register"]],
               "automaticDecisionApproval":False,"realWorldActionAllowed":False}
    t=transfer_context.report(root,cutoff="2026-11-30")
    need(t["status"]=="historical_context_replayed" and t["actualLedgerPostings"]==[] and t["currentHrmAllocation"] is None and t["realWorldActionAllowed"] is False,"Unsafe transfer report")
    experiment=autonomous_simulation.public_projection(root)
    need(experiment["realWorldActionAllowed"] is False and experiment["actualLedgerPostings"]==[] and experiment["privateHistoryPublished"] is False,"Unsafe autonomous experiment")
    trajectory=longitudinal_simulation.public_projection(root)
    need(trajectory["baselineDecisionId"]==experiment["recordId"] and trajectory["snapshotId"]==experiment["snapshotId"],"Longitudinal baseline mismatch")
    population=population_evidence.public_projection(root)
    need(population["currentPopulation"] is None and population["districtPopulation"] is None and population["realWorldActionAllowed"] is False,"Unsafe population evidence")
    citywide=citywide_policy.public_projection(root)
    need(citywide["baselineDecisionId"]==experiment["recordId"] and citywide["snapshotId"]==experiment["snapshotId"],"Citywide baseline mismatch")
    benchmark=population_benchmark.public_projection(root)
    need(benchmark["sourceProjectionId"]==population["projectionId"] and benchmark["journalHead"]==population["journalHead"],"Population benchmark evidence mismatch")
    frontier=citywide_frontier.compute(citywide)
    need(frontier["citywideId"]==citywide["citywideId"],"Citywide frontier baseline mismatch")
    cityTrajectory=citywide_trajectory.compute(citywide,citywide_trajectory.profile(root))
    need(cityTrajectory["citywideId"]==citywide["citywideId"] and cityTrajectory["frontierId"]==frontier["frontierId"],"Citywide trajectory baseline mismatch")
    sourceOperations=operational_source_status.report(root)
    need(sourceOperations["unrestrictedCollectionAuthorized"] is False and sourceOperations["sourceRequestsDuringReport"]==0 and sourceOperations["qualifiedSources"][0]["projectionId"]==population["projectionId"],"Unsafe source operations projection")
    agenda=operating_agenda.public_projection(root)
    need(agenda["realWorldActionAllowed"] is False and agenda["privateHistoryPublished"] is False and agenda["persisted"] is False,"Unsafe agenda projection")
    world=operating_world_public.public_projection(root)
    need(world["periodSemanticReplayPassed"] is True and world["realWorldActionAllowed"] is False and world["privateHistoryPublished"] is False and world["scheduledCycleExecutionEstablished"] is False,"Unsafe executed world projection")
    matchedAuthority=operating_world_matched_public.public_projection(root)
    need(matchedAuthority['periodSemanticReplayPassed'] is True and matchedAuthority['result']['realWorldActionAllowed'] is False,'Unsafe matched authority projection')
    retainedRecords,linkedGovernment,pairedGovernment,progressionGovernment=operating_world_progression_public.canonical_history(root)
    transitAlternative=operating_world_transit_public.public_projection(root,expected=retainedRecords)
    transitFeedback=operating_world_transit_feedback_public.public_projection(root,expected=retainedRecords)
    transitMargin=operating_world_transit_margin_public.public_projection(root,expected=retainedRecords)
    serviceRecovery=operating_world_service_recovery_public.public_projection(root,expected=retainedRecords)
    coordinatedRecovery=operating_world_coordinated_public.public_projection(serviceRecovery)
    correctiveRecovery=operating_world_corrective_public.public_projection(coordinatedRecovery)
    eighthExecution=operating_world_eighth_public.public_projection(progressionGovernment,correctiveRecovery)
    need(progressionGovernment['periodSemanticReplayPassed'] is True and progressionGovernment['privateHistoryPublished'] is False and progressionGovernment['result']['realWorldActionAllowed'] is False,'Unsafe matched progression projection')
    entities=reported_entity_context.public_projection(root)
    need(entities["record"]["proposal"]["modelAdmissionAllowed"] is False and entities["privateHistoryPublished"] is False and entities["realWorldActionAllowed"] is False,"Unsafe reported entity context")
    planningReview=planning_decision_review.public_projection(root)
    need(planningReview["realWorldActionAllowed"] is False and planningReview["privateHistoryPublished"] is False and planningReview["record"]["proposal"]["newCapitalCommitmentAllowed"] is False,"Unsafe planning review")
    priceIndices=price_index_context.public_projection(root)
    need(priceIndices["modelAdmissionAllowed"] is False and priceIndices["privateHistoryPublished"] is False and priceIndices["realWorldActionAllowed"] is False and priceIndices["collectionAuthorized"] is False,"Unsafe price-index context")
    developmentValues=development_value_context.public_projection(root)
    need(developmentValues["modelAdmissionAllowed"] is False and developmentValues["privateHistoryPublished"] is False and developmentValues["realWorldActionAllowed"] is False and developmentValues["collectionAuthorized"] is False,"Unsafe development value context")
    utilityRates=utility_rate_context.public_projection(root)
    need(utilityRates["modelAdmissionAllowed"] is False and utilityRates["privateHistoryPublished"] is False and utilityRates["realWorldActionAllowed"] is False and utilityRates["collectionAuthorized"] is False,"Unsafe utility charge context")
    labourMarket=labour_market_context.public_projection(root)
    need(labourMarket["modelAdmissionAllowed"] is False and labourMarket["privateHistoryPublished"] is False and labourMarket["realWorldActionAllowed"] is False and labourMarket["collectionAuthorized"] is False,"Unsafe labour market context")
    housingTransitAccess=housing_transit_access_context.public_projection(root)
    need(housingTransitAccess["modelAdmissionAllowed"] is False and housingTransitAccess["privateHistoryPublished"] is False and housingTransitAccess["realWorldActionAllowed"] is False and housingTransitAccess["collectionAuthorized"] is False,"Unsafe housing-transit context")
    housingConstruction=housing_construction_context.public_projection(root)
    need(housingConstruction["modelAdmissionAllowed"] is False and housingConstruction["privateHistoryPublished"] is False and housingConstruction["realWorldActionAllowed"] is False,"Unsafe construction context")
    buildingPermits=building_permit_context.public_projection(root)
    need(buildingPermits["modelAdmissionAllowed"] is False and buildingPermits["privateHistoryPublished"] is False and buildingPermits["realWorldActionAllowed"] is False,"Unsafe permit context")
    developmentPipeline=development_pipeline_context.public_projection(root)
    need(developmentPipeline["modelAdmissionAllowed"] is False and developmentPipeline["privateHistoryPublished"] is False and developmentPipeline["realWorldActionAllowed"] is False,"Unsafe development pipeline context")
    planningRequirements=planning_requirements_context.public_projection(root)
    need(planningRequirements['modelAdmissionAllowed'] is False and planningRequirements['privateHistoryPublished'] is False and planningRequirements['realWorldActionAllowed'] is False,'Unsafe planning requirements context')
    supportiveHousing=supportive_housing_context.public_projection(root)
    need(supportiveHousing['modelAdmissionAllowed'] is False and supportiveHousing['privateHistoryPublished'] is False and supportiveHousing['realWorldActionAllowed'] is False,'Unsafe supportive housing context')
    homelessness=homelessness_count_context.public_projection(root)
    need(homelessness['modelAdmissionAllowed'] is False and homelessness['privateHistoryPublished'] is False and homelessness['realWorldActionAllowed'] is False,'Unsafe homelessness context')
    community=community_wellbeing_context.public_projection(root)
    need(community['modelAdmissionAllowed'] is False and community['privateHistoryPublished'] is False and community['realWorldActionAllowed'] is False,'Unsafe community context')
    budgetApproval=budget_approval_context.public_projection(root)
    need(budgetApproval['modelAdmissionAllowed'] is False and budgetApproval['privateHistoryPublished'] is False and budgetApproval['realWorldActionAllowed'] is False,'Unsafe budget approval context')
    housingSpa=housing_spa_context.public_projection(root)
    need(housingSpa['modelAdmissionAllowed'] is False and housingSpa['privateHistoryPublished'] is False and housingSpa['realWorldActionAllowed'] is False,'Unsafe housing SPA context')
    libraries=library_service_evidence.public_projection(root)
    need(libraries["originalSourceBytesRetained"] is False and libraries["modelAdmissionAllowed"] is False and libraries["realWorldActionAllowed"] is False,"Unsafe library context")
    reassessment=operating_reassessment_public.public_projection(root)
    need(reassessment['privateHistoryPublished'] is False and reassessment['realWorldActionAllowed'] is False and reassessment['collectionAuthorized'] is False and reassessment['recurringGovernmentCycleEstablished'] is False,'Unsafe reassessment projection')
    councilLeads=council_intelligence_leads.public_projection(root)
    need(councilLeads["collectionAuthorized"] is False and councilLeads["modelAdmissionAllowed"] is False and councilLeads["sourceContentPublicationAllowed"] is False and councilLeads["realWorldActionAllowed"] is False,"Unsafe discovery navigation")
    budgetDirection=budget_direction_context.public_projection(root)
    need(budgetDirection['collectionAuthorized'] is False and budgetDirection['modelAdmissionAllowed'] is False and budgetDirection['realWorldActionAllowed'] is False and budgetDirection['actualLedgerPostings']==[], 'Unsafe preliminary budget direction')
    adaptiveSignals=adaptive_signal_context.public_projection(root)
    need(adaptiveSignals['collectionAuthorized'] is False and adaptiveSignals['modelAdmissionAllowed'] is False and adaptiveSignals['realWorldActionAllowed'] is False and adaptiveSignals['empiricalValidationEstablished'] is False and adaptiveSignals['actualLedgerPostings']==[], 'Unsafe adaptive signal context')
    from government import herring_cove_decision
    herringCove=herring_cove_decision.public_projection(root)
    need(all(herringCove[k] is False for k in ('collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed')) and herringCove['actualLedgerPostings']==[], 'Unsafe Herring Cove decision')
    decisionBriefs=council_decision_briefs.public_projection(root)
    need(decisionBriefs['sourceCollectionAuthorized'] is False and decisionBriefs['modelAdmissionAllowed'] is False and decisionBriefs['realWorldActionAllowed'] is False and decisionBriefs['verifiedCashSavings'] is None and decisionBriefs['actualLedgerPostings']==[], 'Unsafe council decision briefs')
    robieReadiness=robie_corridor_readiness.public_projection(root)
    need(all(robieReadiness[k] is False for k in ("collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","sourceContentPublicationAllowed")) and robieReadiness["actualLedgerPostings"]==[], "Unsafe Robie research")
    engagementCalendar=engagement_calendar.public_projection(root)
    need(engagementCalendar['sourceCollectionAuthorized'] is False and engagementCalendar['modelAdmissionAllowed'] is False and engagementCalendar['realWorldActionAllowed'] is False and engagementCalendar['actualLedgerPostings']==[], 'Unsafe engagement calendar')
    transitDraft=transit_draft_budget.public_projection(root)
    need(transitDraft['collectionAuthorized'] is False and transitDraft['modelAdmissionAllowed'] is False and transitDraft['realWorldActionAllowed'] is False and transitDraft['sourceContentPublicationAllowed'] is False and transitDraft['actualLedgerPostings']==[], 'Unsafe draft transit budget')
    millCove=mill_cove_context.public_projection(root)
    need(millCove['collectionAuthorized'] is False and millCove['modelAdmissionAllowed'] is False and millCove['realWorldActionAllowed'] is False and millCove['sourceContentPublicationAllowed'] is False and millCove['actualLedgerPostings']==[], 'Unsafe Mill Cove context')
    marketStock=market_stock_context.public_projection(root)
    need(all(marketStock[k] is False for k in ('collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed')) and marketStock['actualLedgerPostings']==[], 'Unsafe market-stock context')
    schoolTravelResearch=school_travel_context.public_projection(root)
    need(all(schoolTravelResearch[k] is False for k in ("collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","sourceContentPublicationAllowed")) and schoolTravelResearch["actualLedgerPostings"]==[], "Unsafe school-travel research")
    engagementFollowup=engagement_followup.public_projection(root)
    need(all(engagementFollowup[k] is False for k in ('collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed')) and engagementFollowup['actualLedgerPostings']==[], 'Unsafe engagement follow-up')
    constructionPrices=construction_price_context.public_projection(root)
    need(all(constructionPrices[k] is False for k in ('collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed')) and constructionPrices['actualLedgerPostings']==[], 'Unsafe construction-price context')
    capitalDocket=council_capital_docket.public_projection(root)
    need(all(capitalDocket[k] is False for k in ('collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed')) and capitalDocket['actualLedgerPostings']==[], 'Unsafe council capital docket')
    utilityNotices=utility_traffic_notices.public_projection(root)
    need(all(utilityNotices[k] is False for k in ('collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed')) and utilityNotices['actualLedgerPostings']==[], 'Unsafe utility traffic notices')
    budgetCalendar=budget_calendar_context.public_projection(root)
    need(all(budgetCalendar[k] is False for k in ('collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed')) and budgetCalendar['actualLedgerPostings']==[], 'Unsafe budget calendar context')
    roadAdvisory=municipal_road_advisory.public_projection(root)
    need(all(roadAdvisory[k] is False for k in ("collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","sourceContentPublicationAllowed")) and roadAdvisory["actualLedgerPostings"]==[], "Unsafe road advisory")
    provincialAffordability=provincial_affordability_context.public_projection(root)
    need(all(provincialAffordability[k] is False for k in ("collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","sourceContentPublicationAllowed")) and provincialAffordability["actualLedgerPostings"]==[], "Unsafe provincial affordability context")
    novemberLabour=november_labour_release.public_projection(root)
    need(all(novemberLabour[k] is False for k in ("collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","sourceContentPublicationAllowed")) and novemberLabour["actualLedgerPostings"]==[], "Unsafe November labour release")
    provincialBudgetEngagement=provincial_budget_engagement.public_projection(root)
    need(all(provincialBudgetEngagement[k] is False for k in ("collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","sourceContentPublicationAllowed")) and provincialBudgetEngagement["actualLedgerPostings"]==[], "Unsafe provincial engagement context")
    windsorExchange=windsor_exchange_context.public_projection(root)
    need(all(windsorExchange[k] is False for k in ("collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","sourceContentPublicationAllowed","disclosureAddedToSum")) and windsorExchange["actualLedgerPostings"]==[], "Unsafe Windsor funding context")
    operationsHistory=evidence_checkpoint_public.public_projection(root)
    need(operationsHistory["chainReplayPassed"] is True and operationsHistory["privateHistoryPublished"] is False and operationsHistory["realWorldActionAllowed"] is False,"Unsafe operations history")
    return {"schemaVersion":"cityos-public-context-v1","classification":"navigation_metadata_and_replayed_retained_public_evidence",
            "map":{"departments":departments,"mapping":refs,"collections":collections},
            "authority":authority,"transferReport":t,"autonomousExperiment":experiment,"longitudinalExperiment":trajectory,"populationHistory":population,"citywideExperiment":citywide,"populationBenchmark":benchmark,"citywideFrontier":frontier,"citywideTrajectory":cityTrajectory,"sourceOperations":sourceOperations,"operatingAgenda":agenda,"operatingWorld":world,"matchedAuthority":matchedAuthority,"linkedGovernment":linkedGovernment,"pairedGovernment":pairedGovernment,"progressionGovernment":progressionGovernment,"transitAlternative":transitAlternative,"transitFeedback":transitFeedback,"transitMargin":transitMargin,"serviceRecovery":serviceRecovery,"coordinatedRecovery":coordinatedRecovery,"correctiveRecovery":correctiveRecovery,"eighthExecution":eighthExecution,"evidenceCheckins":operationsHistory,"libraryServiceEvidence":libraries,"reportedEntityContext":entities,"housingSpaContext":housingSpa,"budgetApprovalContext":budgetApproval,"communityWellbeingContext":community,"homelessnessCountContext":homelessness,"supportiveHousingContext":supportiveHousing,"planningRequirementsContext":planningRequirements,"developmentPipelineContext":developmentPipeline,"planningDecisionReview":planningReview,"buildingPermitContext":buildingPermits,"housingConstructionContext":housingConstruction,"housingTransitAccessContext":housingTransitAccess,"labourMarketContext":labourMarket,"utilityRateContext":utilityRates,"developmentValueContext":developmentValues,"priceIndexContext":priceIndices,"operatingReassessment":reassessment,"councilIntelligenceLeads":councilLeads,"budgetDirectionContext":budgetDirection,"adaptiveSignalContext":adaptiveSignals,"councilDecisionBriefs":decisionBriefs,"herringCoveDecision":herringCove,"engagementCalendar":engagementCalendar,"transitDraftBudget":transitDraft,"millCoveContext":millCove,"marketStockContext":marketStock,"engagementFollowup":engagementFollowup,"constructionPriceContext":constructionPrices,"capitalDocket":capitalDocket,"utilityTrafficNotices":utilityNotices,"budgetCalendarContext":budgetCalendar,"municipalRoadAdvisory":roadAdvisory,"provincialAffordability":provincialAffordability,"novemberLabourRelease":novemberLabour,"provincialBudgetEngagement":provincialBudgetEngagement,"windsorExchangeContext":windsorExchange,"robieCorridorReadiness":robieReadiness,"schoolTravelResearch":schoolTravelResearch,"collectionAuthorized":False,"realWorldActionAllowed":False}
def workbench_assets(root,validated):
    registry(root,set(validated))
    bodies={p:read(root,p,512000) for p in CODE_FILES}
    context=safe_context(root)
    # Keep the full admitted projection unchanged, under the same content-addressed workbench.
    history=context["evidenceCheckins"]
    partition=("export default "+json.dumps(history,ensure_ascii=True,separators=(",",":"))+";\n").encode()
    need(0<len(partition)<=MAX_EVIDENCE_PARTITION,"Generated evidence partition exceeds retention limit")
    core={**context,"evidenceCheckins":{"schemaVersion":"public-evidence-checkins-partition-v1","projectionId":history["projectionId"]}}
    bodies[EVIDENCE_PARTITION]=partition
    bodies[GENERATED]=("export default "+json.dumps(core,ensure_ascii=True,separators=(",",":"))+";\n").encode()
    need(0<len(bodies[GENERATED])<=MAX_GENERATED_CONTEXT,"Generated public context exceeds retention limit")
    for path,raw in bodies.items():
        if not path.endswith(".js"):continue
        for dep in re.findall(r"""(?:from\s+|import\s*\(?\s*)['"]([^'"]+)['"]""",raw.decode()):
            need(dep.startswith(("./","../")) and posixpath.normpath(posixpath.join(posixpath.dirname(path),dep)) in bodies,"Unlisted workbench dependency: "+path+" / "+dep)
    hashes={p:digest(b) for p,b in bodies.items()}
    identity=bundle_id(hashes)
    assets={f"workbench/{identity}/{p}":b for p,b in bodies.items()}
    html=read(root,"cityos/index.html").decode()
    cutoff='id="cutoff" value="2026-12-03"'
    need(html.count(cutoff)==1,"Default evidence date anchor")
    # Include the explicit known-at date of the admitted public decision brief,
    # not its future meeting date or the runtime clock. The cutoff is not a freshness claim.
    latest=max(context["sourceOperations"]["latestCheckpointAvailableByDate"],
               context["evidenceCheckins"]["latestArchivedObservedAt"][:10],
               context["herringCoveDecision"]["availableByDate"],
               context["herringCoveDecision"]["designHandoff"]["availableByDate"],
               context["capitalDocket"]["awardFollowup"]["availableByDate"],
               context["transitAlternative"]["availableByDate"],
               context["coordinatedRecovery"]["availableByDate"],
               context["correctiveRecovery"]["availableByDate"],
               context["eighthExecution"]["availableByDate"])
    html=html.replace(cutoff,'id="cutoff" value="'+latest+'"')
    old='<link rel="stylesheet" href="shell.css"><script type="module" src="main.js"></script>'
    need(html.count(old)==1 and "</footer>" in html,"Workbench entry shape")
    entry=f"../workbench/{identity}/cityos/"
    boot=f"""<meta name="cityos-runtime" content="static"><link rel="stylesheet" href="{entry}shell.css"><script type="module">import("{entry}main.js").catch(()=>{{const c=document.getElementById("content");if(c){{c.replaceChildren();const p=document.createElement("p");p.textContent="This workbench version could not load. Reload the latest release; unavailable evidence is not zero.";const b=document.createElement("button");b.textContent="Reload latest workbench";b.onclick=()=>location.reload();c.append(p,b);}}}});</script>"""
    html=html.replace(old,boot).replace("</footer>",'<span><a href="../watchdog.html#/">Original public evidence desk</a></span></footer>')
    assets["cityos/index.html"]=html.encode()
    return {"id":identity,"entry":"cityos/","legacyEntry":"watchdog.html#/","files":hashes,
            "runtime":"public_static_browser_cycle_with_local_canonical_replay","unadmittedResearchPublished":False},assets
def default_entry(legacy):
    # Existing #/ bookmarked routes are preserved in the original document.
    # The default (no fragment) now goes to the new workbench. Explicit legacy
    # entry never redirects; a deployment rollback is the prior main/artifact.
    html=legacy.decode()
    need(html.count("</head>")==1,"Legacy entry shape")
    router='<script>if(!location.hash||location.hash==="#"){location.replace(new URL("cityos/"+location.search,location.href));}</script>'
    return html.replace("</head>",router+"</head>").encode()
def is_retired_workbench_path(path):
    m=re.fullmatch(r"workbench/[a-f0-9]{64}/(.+)",path)
    return m is not None and m[1] in (*CODE_FILES,GENERATED,EVIDENCE_PARTITION)

"""Loopback-only, read-only municipal workbench. No collector, DB or external transport."""
import argparse
import json
import mimetypes
from http.server import HTTPServer, ThreadingHTTPServer, BaseHTTPRequestHandler
from threading import BoundedSemaphore
from pathlib import Path
from government import operating_world_eighth_public, operating_world_corrective_public, operating_world_coordinated_public, operating_world_service_recovery_public, operating_world_transit_margin_public, operating_world_transit_feedback_public, operating_world_transit_public, cycle, city_state, transfer_context, history_view, autonomous_simulation, longitudinal_simulation, population_evidence, citywide_policy, population_benchmark, citywide_frontier, citywide_trajectory, operational_source_status, operating_agenda, operating_world_public, operating_world_matched_public, operating_world_successor_public, evidence_checkpoint_public, library_service_evidence, reported_entity_context, housing_spa_context, budget_approval_context, community_wellbeing_context, homelessness_count_context, supportive_housing_context, planning_requirements_context, development_pipeline_context, planning_decision_review, building_permit_context, operating_world_paired_public, housing_construction_context, housing_transit_access_context, labour_market_context, operating_world_progression_public, utility_rate_context, development_value_context, price_index_context, operating_reassessment_public, council_intelligence_leads, budget_direction_context, adaptive_signal_context, council_decision_briefs, engagement_calendar, transit_draft_budget, mill_cove_context, market_stock_context, engagement_followup, construction_price_context, council_capital_docket, utility_traffic_notices, budget_calendar_context, municipal_road_advisory, provincial_affordability_context, november_labour_release, provincial_budget_engagement, windsor_exchange_context, robie_corridor_readiness, school_travel_context
import sqlite3
from urllib.parse import urlsplit, parse_qs

ROOT=Path(__file__).resolve().parents[1]
MAX_FILE=2_000_000
MAX_OUTPUT=2_000_000
ALLOWLIST=frozenset(json.loads((ROOT/"cityos"/"serve-paths.json").read_bytes()))

def evaluate(raw, root=ROOT):
    config=cycle.parse(raw)
    records, summary=cycle.prepare(config,root=root)
    proposals={r["proposal"]["schemaVersion"]:r["proposal"] for kind,r in records if kind=="proposal"}
    result={"summary":summary,"departments":[
        {"schemaVersion":k,
         "historicalContext":proposals[k].get("historicalContext"),
         "historicalCohortEvidenceId":proposals[k].get("historicalCohortEvidenceId"),
         "assumptions":proposals[k]["assumptions"],"alternatives":proposals[k]["alternatives"],
         "limitations":proposals[k].get("limitations"),
         "decision":proposals[k]["decision"],
         "independentReview":proposals[k]["independentReview"]}
        for k in ("assessment-proposal-v1","mobility-feasibility-v1","housing-capacity-v1")],
        "resources":proposals["shared-resource-diagnostic-v1"]["poolChecks"],
        "persisted":False,"externallyAnchored":False,"operationalSchedulingAuthorized":False}
    city_state.require(summary["realWorldActionAllowed"] is False and summary["actualLedgerPostings"]==[] and summary["actualDecisionAdopted"] is False,"Unsafe cycle result")
    return result

class BoundedLoopbackServer(ThreadingHTTPServer):
    """Allow unrelated read-only requests to progress during a slow replay."""
    def __init__(self, *args, **kwargs):
        self._request_slots = BoundedSemaphore(4)
        super().__init__(*args, **kwargs)

    def process_request(self, request, client_address):
        self._request_slots.acquire()
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._request_slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._request_slots.release()


class Handler(BaseHTTPRequestHandler):
    server_version="HalifaxData-Loopback"
    sys_version=""
    def setup(self):
        self.request.settimeout(20)
        super().setup()
    def valid_host(self):
        return self.headers.get("Host")==f"127.0.0.1:{self.server.server_port}"
    def send_bytes(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; connect-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(data)
    def send_json(self,status,body):
        raw=json.dumps(body,ensure_ascii=False,separators=(",",":")).encode("utf-8")
        if len(raw)>MAX_OUTPUT:
            status=500;raw=b'{"error":"Bounded response exceeded"}'
        self.send_bytes(status,raw,"application/json; charset=utf-8")
    def do_GET(self):
        if not self.valid_host():
            self.send_json(403,{"error":"Loopback host required"});return
        parsed=urlsplit(self.path)
        if parsed.path=="/cityos/api/transfer-context":
            try:
                args=parse_qs(parsed.query,strict_parsing=True,max_num_fields=1)
                if set(args)!={"cutoff"} or len(args["cutoff"])!=1:raise ValueError("Exact cutoff required")
                self.send_json(200,transfer_context.report(cutoff=args["cutoff"][0]))
            except (ValueError,TypeError,KeyError,OverflowError):
                self.send_json(400,{"error":"Invalid cutoff or retained transfer evidence"})
            except OSError:
                self.send_json(503,{"error":"Retained transfer evidence unavailable"})
            return
        if self.path=="/cityos/api/autonomous-experiment":
            try:
                self.send_json(200,autonomous_simulation.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Autonomous experiment evidence or model unavailable"})
            return
        if self.path=="/cityos/api/longitudinal-experiment":
            try:
                self.send_json(200,longitudinal_simulation.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Longitudinal experiment evidence or model unavailable"})
            return
        if self.path=="/cityos/api/population-history":
            try:
                self.send_json(200,population_evidence.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Qualified population evidence unavailable"})
            return
        if self.path=="/cityos/api/citywide-experiment":
            try:
                self.send_json(200,citywide_policy.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Citywide experiment evidence or model unavailable"})
            return
        if self.path=="/cityos/api/population-benchmark":
            try:
                self.send_json(200,population_benchmark.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Population benchmark evidence unavailable"})
            return
        if self.path=="/cityos/api/citywide-frontier":
            try:
                self.send_json(200,citywide_frontier.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Citywide frontier unavailable"})
            return
        if self.path=="/cityos/api/citywide-trajectory":
            try:
                self.send_json(200,citywide_trajectory.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Citywide trajectories unavailable"})
            return
        if self.path=="/cityos/api/operating-agenda":
            try:
                self.send_json(200,operating_agenda.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Retained evidence agenda unavailable"})
            return
        if self.path=="/cityos/api/operating-world":
            try:
                self.send_json(200,operating_world_public.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Executed government history unavailable"})
            return
        if self.path=="/cityos/api/matched-authority":
            try:
                self.send_json(200,operating_world_matched_public.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Matched authority execution unavailable"})
            return
        if self.path=="/cityos/api/government-continuation":
            try:
                records, _, paired, progression = operating_world_progression_public.canonical_history(ROOT)
                service_recovery = operating_world_service_recovery_public.public_projection(
                    ROOT,expected=records,progression_projection=progression)
                coordinated = operating_world_coordinated_public.public_projection(service_recovery)
                correction = operating_world_corrective_public.public_projection(coordinated)
                self.send_json(200,{"pairedGovernment":paired,"progressionGovernment":progression,
                                    "transitAlternative":operating_world_transit_public.public_projection(ROOT,expected=records),
                                    "transitFeedback":operating_world_transit_feedback_public.public_projection(ROOT,expected=records),
                                    "transitMargin":operating_world_transit_margin_public.public_projection(ROOT,expected=records),
                                    "serviceRecovery":service_recovery,
                                    "coordinatedRecovery":coordinated,
                                    "correctiveRecovery":correction,
                                    "eighthExecution":operating_world_eighth_public.public_projection(progression,correction)})
            except (ValueError,TypeError,KeyError,OverflowError,OSError,StopIteration):
                self.send_json(503,{"error":"Matched government continuation unavailable"})
            return
        if self.path=="/cityos/api/paired-government":
            try:
                self.send_json(200,operating_world_paired_public.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError,StopIteration):
                self.send_json(503,{"error":"Paired government execution unavailable"})
            return
        if self.path=="/cityos/api/linked-government":
            try:
                self.send_json(200,operating_world_successor_public.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Linked government execution unavailable"})
            return
        if self.path=="/cityos/api/planning-decision-review":
            try:
                self.send_json(200,planning_decision_review.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Planning decision review unavailable"})
            return
        if self.path=="/cityos/api/price-index-context":
            try:
                self.send_json(200,price_index_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Reported price indices unavailable"})
            return
        if self.path=="/cityos/api/development-value-context":
            try:
                self.send_json(200,development_value_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Reported development values unavailable"})
            return
        if self.path=="/cityos/api/utility-rate-context":
            try:
                self.send_json(200,utility_rate_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Reported utility rate context unavailable"})
            return
        if self.path=="/cityos/api/labour-market-context":
            try:
                self.send_json(200,labour_market_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Reported labour market context unavailable"})
            return
        if self.path=="/cityos/api/housing-transit-access-context":
            try:
                self.send_json(200,housing_transit_access_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Reported housing-transit access context unavailable"})
            return
        if self.path=="/cityos/api/housing-construction-context":
            try:
                self.send_json(200,housing_construction_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Reported housing construction context unavailable"})
            return
        if self.path=="/cityos/api/building-permit-context":
            try:
                self.send_json(200,building_permit_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Reported permit context unavailable"})
            return
        if self.path=="/cityos/api/development-pipeline-context":
            try:
                self.send_json(200,development_pipeline_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Reported development pipeline unavailable"})
            return
        if self.path=="/cityos/api/planning-requirements-context":
            try:
                self.send_json(200,planning_requirements_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Reported planning requirements unavailable"})
            return
        if self.path=="/cityos/api/supportive-housing-context":
            try:
                self.send_json(200,supportive_housing_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Supportive housing announcement unavailable"})
            return
        if self.path=="/cityos/api/homelessness-count-context":
            try:
                self.send_json(200,homelessness_count_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Historical homelessness counts unavailable"})
            return
        if self.path=="/cityos/api/community-wellbeing-context":
            try:
                self.send_json(200,community_wellbeing_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Reported community evidence unavailable"})
            return
        if self.path=="/cityos/api/budget-approval-context":
            try:
                self.send_json(200,budget_approval_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Reported budget approval context unavailable"})
            return
        if self.path=="/cityos/api/housing-spa-context":
            try:
                self.send_json(200,housing_spa_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Historical housing programme context unavailable"})
            return
        if self.path=="/cityos/api/reported-entities":
            try:
                self.send_json(200,reported_entity_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Historical entity evidence unavailable"})
            return
        if self.path=="/cityos/api/library-service-evidence":
            try:
                self.send_json(200,library_service_evidence.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Historical library evidence unavailable"})
            return
        if self.path=="/cityos/api/windsor-exchange-context":
            try:
                self.send_json(200,windsor_exchange_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Windsor funding context unavailable"})
            return
        if self.path=="/cityos/api/provincial-budget-engagement":
            try:
                self.send_json(200,provincial_budget_engagement.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Provincial budget engagement unavailable"})
            return
        if self.path=="/cityos/api/november-labour-release":
            try:
                self.send_json(200,november_labour_release.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"November labour release unavailable"})
            return
        if self.path=="/cityos/api/provincial-affordability":
            try:
                self.send_json(200,provincial_affordability_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Provincial affordability context unavailable"})
            return
        if self.path=="/cityos/api/municipal-road-advisory":
            try:
                self.send_json(200,municipal_road_advisory.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Municipal road advisory unavailable"})
            return
        if self.path=="/cityos/api/budget-calendar-context":
            try:
                self.send_json(200,budget_calendar_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Budget calendar context unavailable"})
            return
        if self.path=="/cityos/api/utility-traffic-notices":
            try:
                self.send_json(200,utility_traffic_notices.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Utility traffic notices unavailable"})
            return
        if self.path=="/cityos/api/council-capital-docket":
            try:
                self.send_json(200,council_capital_docket.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Council capital docket unavailable"})
            return
        if self.path=="/cityos/api/construction-price-context":
            try:
                self.send_json(200,construction_price_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Construction-price context unavailable"})
            return
        if self.path=="/cityos/api/market-stock-context":
            try:
                self.send_json(200,market_stock_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Market-stock context unavailable"})
            return
        if self.path=="/cityos/api/mill-cove-context":
            try:
                self.send_json(200,mill_cove_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Mill Cove context unavailable"})
            return
        if self.path=="/cityos/api/transit-draft-budget":
            try:
                self.send_json(200,transit_draft_budget.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Draft transit budget unavailable"})
            return
        if self.path=="/cityos/api/school-travel-research":
            try:
                self.send_json(200,school_travel_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"School-travel research unavailable"})
            return
        if self.path=="/cityos/api/engagement-followup":
            try:
                self.send_json(200,engagement_followup.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Engagement follow-up unavailable"})
            return
        if self.path=="/cityos/api/engagement-calendar":
            try:
                self.send_json(200,engagement_calendar.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Engagement calendar unavailable"})
            return
        if self.path=="/cityos/api/robie-corridor-readiness":
            try:
                self.send_json(200,robie_corridor_readiness.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Robie research unavailable"})
            return
        if self.path=="/cityos/api/herring-cove-decision":
            try:
                from government import herring_cove_decision
                self.send_json(200,herring_cove_decision.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError,StopIteration):
                self.send_json(503,{"error":"Herring Cove decision unavailable"})
            return
        if self.path=="/cityos/api/council-decision-briefs":
            try:
                self.send_json(200,council_decision_briefs.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Council decision briefs unavailable"})
            return
        if self.path=="/cityos/api/adaptive-signal-context":
            try:
                self.send_json(200,adaptive_signal_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Adaptive signal context unavailable"})
            return
        if self.path=="/cityos/api/budget-direction-context":
            try:
                self.send_json(200,budget_direction_context.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Preliminary budget direction unavailable"})
            return
        if self.path=="/cityos/api/council-intelligence-leads":
            try:
                self.send_json(200,council_intelligence_leads.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Council intelligence discovery unavailable"})
            return
        if self.path=="/cityos/api/operating-reassessment":
            try:
                self.send_json(200,operating_reassessment_public.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Retained government reassessment unavailable"})
            return
        if self.path=="/cityos/api/evidence-checkins":
            try:
                self.send_json(200,evidence_checkpoint_public.public_projection(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Retained evidence check-ins unavailable"})
            return
        if self.path=="/cityos/api/source-operations":
            try:
                self.send_json(200,operational_source_status.report(ROOT))
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                self.send_json(503,{"error":"Retained source operations unavailable"})
            return
        if self.path=="/cityos/api/capabilities":
            self.send_json(200,{"mode":"local_read_only","cycleAvailable":True,"historyAvailable":getattr(self.server,"simulation_history",None) is not None,"realWorldActionAllowed":False,"persisted":False});return
        if self.path=="/cityos/api/history":
            path=getattr(self.server,"simulation_history",None)
            if path is None:
                self.send_json(404,{"error":"No explicitly selected private simulation history"});return
            try:
                self.send_json(200,history_view.inspect(path))
            except (ValueError,TypeError,KeyError,OverflowError,OSError,sqlite3.Error):
                self.send_json(409,{"error":"Private history unavailable or complete replay failed"})
            return
        if self.path=="/":
            self.send_response(302)
            self.send_header("Location","/cityos/")
            self.send_header("Content-Length","0")
            self.end_headers()
            return
        path="cityos/index.html" if self.path=="/cityos/" else self.path.removeprefix("/")
        if path not in ALLOWLIST:
            self.send_json(404,{"error":"Path not in preview allowlist"});return
        try:
            file=ROOT
            for part in path.split("/"):
                if part in ("",".",".."):raise ValueError("Unsafe path")
                file=file/part
                if file.is_symlink():raise ValueError("Symlink")
            if not file.is_file() or file.stat().st_size>MAX_FILE:raise ValueError("Unavailable")
            with file.open("rb") as f:raw=f.read(MAX_FILE+1)
            if len(raw)>MAX_FILE:raise ValueError("Oversized")
            kind={".js":"text/javascript",".css":"text/css",".html":"text/html",".json":"application/json"}.get(file.suffix)
            if kind is None:raise ValueError("Unsupported type")
            self.send_bytes(200,raw,kind+"; charset=utf-8")
        except (OSError,ValueError):
            self.send_json(404,{"error":"Retained preview file unavailable"})
    def do_POST(self):
        if not self.valid_host() or self.headers.get("Origin")!=f"http://127.0.0.1:{self.server.server_port}":
            self.send_json(403,{"error":"Exact same-origin loopback request required"});return
        if self.path not in ("/cityos/api/cycle","/cityos/api/history-prefix"):
            self.send_json(404,{"error":"No such operation"});return
        if self.headers.get("Content-Type")!="application/json" or self.headers.get("Transfer-Encoding") is not None:
            self.send_json(415,{"error":"Bounded JSON request required"});return
        try:
            n=int(self.headers["Content-Length"])
            if not 0<n<=cycle.MAX_INPUT_BYTES:raise ValueError("Input size")
            raw=self.rfile.read(n)
            if len(raw)!=n:raise ValueError("Incomplete body")
            if self.path=="/cityos/api/history-prefix":
                path=getattr(self.server,"simulation_history",None)
                if path is None:
                    self.send_json(404,{"error":"No explicitly selected private simulation history"});return
                request=cycle.parse(raw)
                if not isinstance(request,dict) or set(request)!={"expectedCount","expectedHead"}:raise ValueError("Exact checkpoint fields required")
                result=history_view.compare(path,expected_count=request["expectedCount"],expected_head=request["expectedHead"])
            else:result=evaluate(raw)
            self.send_json(200,result)
        except (ValueError,TypeError,KeyError,OverflowError):
            self.send_json(400,{"error":"Scenario rejected: check explicit inputs, cutoff and existing model gates."})
        except (OSError,sqlite3.Error):
            self.send_json(503,{"error":"Retained model or history evidence unavailable."})
    def log_message(self,format,*args):
        # Do not log supplied assumptions or private paths.
        pass

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=4174)
    p.add_argument("--history-db",help="Explicit existing private simulation database; read only, never collection state")
    args=p.parse_args()
    history=history_view.private_path(args.history_db) if args.history_db else None
    with BoundedLoopbackServer(("127.0.0.1",args.port),Handler) as server:
        server.simulation_history=history
        print(f"CITYOS_READY {server.server_port}",flush=True)
        server.serve_forever()

if __name__=="__main__":
    main()

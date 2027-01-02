import {verifiedJSON} from '../app/tenders.js';
import {validateTransfers,validateTransferLinks} from '../app/transfers.js';
import {validateBudgetTables} from '../app/budget-tables.js';

const ROOTS={
 transfers:{path:'data/transfers/records.json',review:'data/transfers/publication-review.json',hash:'435378cc7cc0d196fbac6c5dbea58a1c697632b71e96cde1ed51b408b9aa4804',receipt:'d9bdf1e8a27d8ef46a4dc18310bd75e836ea6a9e2dcc7006bbb55a742c635911',id:'federal-transfer-facts-independent-review-20261028'},
 links:{path:'data/transfers/links.json',review:'data/transfers/links-review.json',hash:'f02408efd4af24583643890e25eed3a006ffddd62cd9ea863ea538e03d2021e4',receipt:'e0635d974c444e7f0523c3d519e5e5a85c5e5a62ca289f594aec326068ec1767',id:'transfer-budget-links-independent-review-20261028'},
 budget:{path:'data/budget-tables/records.json',review:'data/budget-tables/publication-review.json',hash:'549807f3e2d26e9398d91abb663e6973c8c531a0d1ec7e2e69e702e0bbe21b07',receipt:'96570b9b759e238b538445527c8bfe383b8fe23e5b9038461ee6318b282202b9',id:'independent-budget-addendum-tables-review-20261028'}
};
const YEARS=['2023-24','2024-25','2025-26','2026-27'];
const PRIMARY=['CHT','CST','EQ'];
const OTHER=['TFF','CHT_DEDUCTION','CHT_REIMBURSEMENT'];
const need=(ok,message)=>{if(!ok)throw Error(message);};
const sumNumeric=rows=>rows.length?rows.reduce((n,r)=>n+BigInt(r.rawValue),0n).toString():null;

async function retained(key,signal,fetcher){
 const p=ROOTS[key],review=await verifiedJSON(p.review,p.receipt,null,signal,fetcher);
 need(review.status==='accepted'&&review.evidenceId===p.id&&review.reviewedOn==='2026-10-28'&&review.bundleSha256===p.hash,'Exact accepted funding evidence required');
 return {bundle:await verifiedJSON(p.path,p.hash,null,signal,fetcher),review};
}
export async function loadFunding({signal,fetcher=fetch}={}){
 const b=await retained('budget',signal,fetcher);
 validateBudgetTables(b.bundle,b.review);
 const t=await retained('transfers',signal,fetcher);
 validateTransfers(t.bundle,t.review);
 const l=await retained('links',signal,fetcher);
 validateTransferLinks(l.bundle,l.review,t.bundle,b.bundle);
 const {records,summaries,coverage}=t.bundle;
 need(records.length===358&&coverage.paymentDates===86&&coverage.monthlyTables===43&&coverage.numericSlots===268&&summaries.length===12&&b.bundle.records.length===219&&l.bundle.links.length===3,'Unexpected reviewed funding population');
 const primary=[],other=[];
 for(const year of YEARS){
  for(const program of PRIMARY){
   const s=summaries.filter(r=>r.fiscalYear===year&&r.programCode===program);
   need(s.length===1,'Missing or duplicated primary program summary');
   const group=records.filter(r=>r.fiscalYear===year&&r.programCode===program);
   const dates=group.map(r=>r.paymentDate).sort();
   primary.push({fiscalYear:year,programCode:program,payerPerimeter:'canada',reportedRecipientPerimeter:'nova-scotia',stage:'source_reported_primary_program_payment_disclosure',currencyContext:'CAD inferred from Canadian government report; not explicit code',unit:'source_dollars',sourceReportedSum:s[0].sourceReportedSum,observedPaymentDates:s[0].paymentDateCount,fullFiscalYearDatesPresent:s[0].fullFiscalYearDatesPresent,firstPaymentDate:dates[0],lastPaymentDate:dates.at(-1),sourceObservationIds:group.map(r=>r.id),recipientAccrualReconciled:false,hrmAllocation:null,actualLedgerEligible:false});
  }
  for(const program of OTHER){
   const group=records.filter(r=>r.fiscalYear===year&&r.programCode===program);
   const numeric=group.filter(r=>r.presence==='present');
   other.push({fiscalYear:year,programCode:program,observedSourceSlots:group.length,numericSourceSlots:numeric.length,blankSourceSlots:group.length-numeric.length,numericCellsSubtotal:sumNumeric(numeric),sourceObservationIds:group.map(r=>r.id),completeAdjustmentCoverageEstablished:false,netPaymentEstablished:false});
  }
 }
 const links=l.bundle.links.map(link=>({
  linkId:link.id,fiscalYear:link.fiscalYear,programCode:link.programCode,
  federal:{perimeter:'canada',stage:'source_reported_primary_program_payment_disclosure',reportedNumber:link.comparison.reportedPrimaryPaymentSum,currencyExplicitlySpecified:false,observationIds:link.payments.observationIds},
  provincial:{perimeter:'nova-scotia',stage:link.budget.stage,reportedScaledForecast:link.comparison.scaledBudgetNumber,currency:link.budget.currency,sourceMultiplier:link.budget.multiplier,observationId:link.budget.observationId,reportingPerimeter:link.budget.reportingPerimeter},
  equalNumericValues:link.comparison.equalNumericValues,accountingReconciliationEstablished:false,sharedTransactionId:null,recipientBookingVerified:false,hrmAllocation:null,actualLedgerEligible:false
 }));
 need(primary.length===12&&other.length===12&&new Set(links.map(x=>x.programCode)).size===3,'Incomplete funding context');
 return {classification:'reviewed_historical_cross_government_context_not_interentity_ledger',
  primary,other,links,coverage:{...coverage,blankSourceSlots:coverage.valueSlots-coverage.numericSlots},
  evidence:Object.fromEntries(Object.entries(ROOTS).map(([k,p])=>[k,{artifactSha256:p.hash,receiptSha256:p.receipt,reviewId:p.id,reviewedOn:'2026-10-28'}])),
  actualLedgerBalances:{hrm:null,'halifax-water':null,'nova-scotia':null,canada:null},actualLedgerPostings:[],
  netTransfersReconciled:false,hrmFundingAvailable:null,currentFinancialPosition:null,collectionAuthorized:false,publicationAllowed:false,realWorldActionAllowed:false};
}

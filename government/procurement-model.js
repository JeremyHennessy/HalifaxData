import {verifiedJSON,validateTenderIndex,validateTenderShard} from '../app/tenders.js';

export const LABELS=Object.freeze(['Halifax Regional Municipality (HRM)','Halifax Regional Municipality','Halifax Water']);
export const INDEX_SHA='4118d8b43061fafc195c9b65504f7ef8589edd4cfec93ddc62e9a3126bbce062';
export const RECEIPT_SHA='5c3127455432454e413ed4b8d220dc4bc58a56038b73a6ea01f084d997c29827';
const need=(ok,message)=>{if(!ok)throw Error(message);};
const sign=r=>r.reportedAmount===null?'unreported':/^-?0+(?:\.0+)?$/.test(r.reportedAmount)?'reportedZero':r.reportedAmount.startsWith('-')?'reportedNegative':'reportedPositive';
const chronology=r=>{const {tender_start_date:a,tender_close_date:b,awarded_date:c}=r.dateFields;return a===null||b===null||c===null?'unknown':a<=b&&b<=c?'ordered':'nonsequential';};
function frequencies(values){const m=new Map();for(const v of values)m.set(v,(m.get(v)??0)+1);return m;}
export function describeGroup(rows,label){
 need(LABELS.includes(label)&&rows.every(r=>r.publisherEntityLabel===label),'Exact publisher label required');
 const strings=frequencies(rows.map(r=>r.tenderId));
 const dates=rows.map(r=>r.dateFields.awarded_date).filter(d=>d!==null).sort();
 const years=Object.fromEntries([...frequencies(dates.map(d=>d.slice(0,4)))].sort(([a],[b])=>a.localeCompare(b)));
 const amounts={unreported:0,reportedZero:0,reportedNegative:0,reportedPositive:0};
 const order={unknown:0,ordered:0,nonsequential:0};
 const categoryFlags={construction:0,goods:0,service:0};
 for(const row of rows){amounts[sign(row)]++;order[chronology(row)]++;for(const k of Object.keys(categoryFlags))if(row.categories[k]==='Y')categoryFlags[k]++;}
 return {label,observationCount:rows.length,distinctTenderStrings:strings.size,repeatedTenderStrings:[...strings.values()].filter(n=>n>1).length,rowsSharingRepeatedString:[...strings.values()].filter(n=>n>1).reduce((a,b)=>a+b,0),firstReportedAwardDate:dates[0]??null,lastReportedAwardDate:dates.at(-1)??null,reportedAwardYearCounts:years,unknownAwardDateCount:rows.length-dates.length,amountPresenceAndSign:amounts,dateSequence:order,categoryFlags,categoryFlagsAreNonexclusive:true,amountAggregationAllowed:false,currentContractCount:null,paymentTotal:null,currentProcurementCapacity:null};
}
export async function loadProcurement({signal,fetcher=fetch,onProgress=()=>{}}={}){
 // Receipt and index are pinned independently. Never substitute a different
 // accepted snapshot or a cached partial result.
 const review=await verifiedJSON('data/tenders/publication-review.json',RECEIPT_SHA,null,signal,fetcher);
 need(review.status==='accepted'&&review.indexSha256===INDEX_SHA&&review.evidenceId==='fresh-minimum-tender-review-20261028'&&review.reviewedOn==='2026-10-28','Exact reviewed tender receipt required');
 const index=validateTenderIndex(await verifiedJSON('data/tenders/tender-index.json',INDEX_SHA,null,signal,fetcher));
 need(index.recordCount===33670&&index.shards.length===34&&index.capturedOn==='2026-10-28'&&index.publisherLabelCount===239,'Unexpected retained snapshot');
 const groups=Object.fromEntries(LABELS.map(k=>[k,[]]));
 const ids=new Set(),sourceIds=new Set(),publishers=new Set(),strings=new Set();
 let done=0;
 // Sequential bounded local/repository artifact reads, not publisher transport.
 for(const shard of index.shards){
  const body=await verifiedJSON('data/tenders/'+shard.path,shard.sha256,shard.bytes,signal,fetcher);
  for(const r of validateTenderShard(body,shard.records)){
   need(!ids.has(r.id)&&!sourceIds.has(r.sourceRowId),'Duplicate source observation');
   ids.add(r.id);sourceIds.add(r.sourceRowId);publishers.add(r.publisherEntityLabel);strings.add(r.tenderId);
   if(Object.hasOwn(groups,r.publisherEntityLabel))groups[r.publisherEntityLabel].push(r);
  }
  onProgress(++done,index.shards.length);
 }
 need(ids.size===index.recordCount&&publishers.size===index.publisherLabelCount&&strings.size===index.uniqueTenderStringCount,'Snapshot completeness mismatch');
 const summaries=LABELS.map(label=>describeGroup(groups[label],label));
 const overlaps=[];
 for(let i=0;i<LABELS.length;i++)for(let j=i+1;j<LABELS.length;j++){
  const left=LABELS[i],right=LABELS[j],a=new Set(groups[left].map(r=>r.tenderId)),b=new Set(groups[right].map(r=>r.tenderId));
  overlaps.push({left,right,sharedTenderStrings:[...a].filter(x=>b.has(x)).length,legalEntityIdentityEstablished:false});
 }
 return {classification:'reviewed_historical_tender_observation_context',indexSha256:INDEX_SHA,receiptSha256:RECEIPT_SHA,reviewId:review.evidenceId,capturedOn:index.capturedOn,verifiedShardCount:done,verifiedObservationCount:ids.size,summaries,overlaps,groups,combinedLegalEntityIdentityEstablished:false,actualLedgerPostings:[],currentContractCount:null,collectionAuthorized:false,publicationAllowed:false,realWorldActionAllowed:false};
}
export function selectObservations(report,{label,year='',page=1,pageSize=25}){
 need(LABELS.includes(label)&&Object.hasOwn(report.groups,label),'Choose an exact publisher label');
 need(year===''||/^\d{4}$/.test(year),'Invalid reported award year');
 need(Number.isSafeInteger(page)&&page>=1&&Number.isSafeInteger(pageSize)&&pageSize>=1&&pageSize<=100,'Invalid page');
 const rows=report.groups[label].filter(r=>!year||r.dateFields.awarded_date?.startsWith(year+'-')).sort((a,b)=>(b.dateFields.awarded_date??'').localeCompare(a.dateFields.awarded_date??'')||a.id.localeCompare(b.id));
 const pageCount=Math.max(1,Math.ceil(rows.length/pageSize));
 need(page<=pageCount,'Page outside selected observations');
 return {label,year,total:rows.length,page,pageCount,pageSize,rows:rows.slice((page-1)*pageSize,page*pageSize)};
}

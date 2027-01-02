// Offline research only. Does not fetch sources, write observations, or enter the public build.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
export function analyzeMunicipalFinancing(records) {
  const rows=new Map(), ids=new Set();
  function value(row,key){
    const m=row.measures[key];
    if(m?.presence==="missing"&&m.rawValue===null)return null;
    if(m?.presence!=="present"||typeof m.rawValue!=="string"||!/^[-]?\d+$/.test(m.rawValue)||!Number.isSafeInteger(Number(m.rawValue)))throw new Error("Unsupported exact integer measure");
    return Number(m.rawValue);
  }
  function safe(n){if(!Number.isSafeInteger(n))throw new Error("Unsafe arithmetic");return n;}
  for(const row of records){
    const i=row.provenance.rowIndex;
    if(!Number.isSafeInteger(i)||i<0||rows.has(i)||ids.has(row.id))throw new Error("Duplicate or invalid source identity");
    ids.add(row.id);
    const o=value(row,"operating_surplus_deficit_before_financing_and_transfers"), t=value(row,"total_financing_and_transfers"), n=value(row,"annual_surplus_deficit_");
    rows.set(i,{year:row.fiscalYearLabel, expected:o===null||t===null?null:safe(o+t), observed:n});
  }
  const counts={exact:0,missing:0,nonzero:0,overTwoSourceUnits:0}, byYear={};
  for(const row of rows.values()){
    const y=byYear[row.year]??={exact:0,missing:0,nonzero:0,overTwoSourceUnits:0};
    const residual=row.expected===null||row.observed===null?null:safe(row.expected-row.observed);
    const k=residual===null?"missing":residual===0?"exact":"nonzero";counts[k]++;y[k]++;
    if(residual!==null&&Math.abs(residual)>2){counts.overTwoSourceUnits++;y.overTwoSourceUnits++;}
  }
  // Exploratory index-offset sensitivity only; not evidence of actual row assignment.
  const offsets=[];
  for(let offset=-25;offset<=25;offset++){
    let comparable=0,exact=0,withinTwoSourceUnits=0;
    for(const [i,row] of rows){
      const other=rows.get(i+offset);
      if(i<190||i>260||row.expected===null||row.expected===0||!other||other.observed===null)continue;
      comparable++;const residual=safe(row.expected-other.observed);
      if(residual===0)exact++;
      if(Math.abs(residual)<=2)withinTwoSourceUnits++;
    }
    offsets.push({offset,comparable,exact,withinTwoSourceUnits});
  }
  return {classification:"unadmitted_offline_diagnostic",sourceUnitsOnly:true,correctionAuthorized:false,publicationAuthorized:false,counts,byYear,offsets,withinFiscalYears:compareWithinFiscalYears(records)};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const bytes=readFileSync(process.argv[2]??'data/municipal/records.json');
 const hash=createHash('sha256').update(bytes).digest('hex');
 if(hash!=='11e06c5f27b27eeb0f64075d94fa082ca2b9a7fb366b2385397ec81ceba6e628')throw new Error('Unreviewed input identity');
 const report=analyzeMunicipalFinancing(JSON.parse(bytes).records);
 console.log(JSON.stringify({...report,inputSha256:hash},null,2));
}

// Same-year and same-expected-row sensitivity; never an authorization to relocate source values.
export function compareWithinFiscalYears(records) {
  const years=new Map(), indices=new Set(), identities=new Set();
  const value=(row,key)=>{
    const m=row.measures[key];
    if(m?.presence==="missing"&&m.rawValue===null)return null;
    if(m?.presence!=="present"||typeof m.rawValue!=="string"||!/^[-]?\d+$/.test(m.rawValue))throw Error("Invalid exact integer measure");
    return BigInt(m.rawValue);
  };
  for(const row of records){
    const i=row.provenance.rowIndex;
    if(!Number.isSafeInteger(i)||i<0||indices.has(i)||typeof row.sourceRowId!=="string"||!row.sourceRowId||identities.has(row.sourceRowId)||typeof row.fiscalYearLabel!=="string")throw Error("Invalid or duplicate source row");
    indices.add(i);identities.add(row.sourceRowId);
    const o=value(row,"operating_surplus_deficit_before_financing_and_transfers"),t=value(row,"total_financing_and_transfers"),n=value(row,"annual_surplus_deficit_");
    if(!years.has(row.fiscalYearLabel))years.set(row.fiscalYearLabel,new Map());
    years.get(row.fiscalYearLabel).set(i,{expected:o===null||t===null?null:o+t,observed:n});
  }
  const report=[];
  for(const [year,rows] of [...years].sort((a,b)=>a[0].localeCompare(b[0]))){
    const keys=[...rows.keys()].sort((a,b)=>a-b),span=keys.at(-1)-keys[0];
    if(span!==keys.length-1||span>1000)throw Error("Noncontiguous or unbounded fiscal source cohort");
    const offsets=[];
    for(let offset=-span;offset<=span;offset++){
      const result={offset,pairs:0,exact:0,nonzeroExpected:0,nonzeroExact:0,withinOne:0,matchedCohort:{pairs:0,originalExact:0,shiftedExact:0,nonzeroExpected:0,originalNonzeroExact:0,shiftedNonzeroExact:0}};
      for(const [i,row] of rows){
        const candidate=rows.get(i+offset)?.observed??null;
        if(row.expected===null||candidate===null)continue;
        const nonzero=row.expected!==0n, exact=row.expected===candidate;
        result.pairs++;result.exact+=Number(exact);result.nonzeroExpected+=Number(nonzero);result.nonzeroExact+=Number(nonzero&&exact);result.withinOne+=Number(row.expected-candidate>=-1n&&row.expected-candidate<=1n);
        if(row.observed===null)continue;
        const c=result.matchedCohort,originalExact=row.expected===row.observed;
        c.pairs++;c.originalExact+=Number(originalExact);c.shiftedExact+=Number(exact);c.nonzeroExpected+=Number(nonzero);c.originalNonzeroExact+=Number(nonzero&&originalExact);c.shiftedNonzeroExact+=Number(nonzero&&exact);
      }
      if(result.pairs)offsets.push(result);
    }
    report.push({year,rows:rows.size,offsets});
  }
  return {classification:"unadmitted_offline_diagnostic",correctionAuthorized:false,publicationAuthorized:false,years:report};
}

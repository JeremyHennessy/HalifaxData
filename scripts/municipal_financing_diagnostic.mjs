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
  return {classification:"unadmitted_offline_diagnostic",sourceUnitsOnly:true,correctionAuthorized:false,publicationAuthorized:false,counts,byYear,offsets};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const bytes=readFileSync(process.argv[2]??'data/municipal/records.json');
 const hash=createHash('sha256').update(bytes).digest('hex');
 if(hash!=='11e06c5f27b27eeb0f64075d94fa082ca2b9a7fb366b2385397ec81ceba6e628')throw new Error('Unreviewed input identity');
 const report=analyzeMunicipalFinancing(JSON.parse(bytes).records);
 console.log(JSON.stringify({...report,inputSha256:hash},null,2));
}

// Trusted optional XLSX renderer. Scientific projection is prepared/replayed by Python.
import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';
const args=Object.fromEntries(process.argv.slice(2).reduce((a,v,i,all)=>i%2?a:[...a,[v.slice(2),all[i+1]]],[]));
const host=createRequire(path.resolve(args.modules,'__ecology_excel_host__.cjs'));
const {Workbook,SpreadsheetFile}=await import(pathToFileURL(host.resolve('@oai/artifact-tool')).href);
const data=JSON.parse(await fs.readFile(args.input,'utf8'));
const workbook=Workbook.create();
function col(n){let s='';for(n++;n;n=Math.floor((n-1)/26))s=String.fromCharCode(65+(n-1)%26)+s;return s;}
for(const table of data.sheets){
 const sheet=workbook.worksheets.add(table.name);sheet.showGridLines=false;
 const values=[table.columns,...table.rows].map(row=>row.map(v=>typeof v==='string'&&v.startsWith('=')?"'"+v:v));
 const last=col(table.columns.length-1);const range=sheet.getRange(`A1:${last}${values.length}`);
 range.values=values;range.format.font={name:'Arial',size:10};range.format.verticalAlignment='center';range.format.wrapText=true;
 range.setNumberFormat('General');range.format.rowHeight=30;
 const header=sheet.getRange(`A1:${last}1`);header.format.fill='#243B53';header.format.font={name:'Arial',size:10,bold:true,color:'#FFFFFF'};header.format.rowHeight=44;
 header.format.horizontalAlignment='center';
 table.columns.forEach((key,i)=>{
  const width=key.includes('quote')||key.includes('reason')||key==='extractor'||key==='reviewer'?64:key.endsWith('_link')?40:key==='value'||key==='scope'||key==='target'?42:24;
  sheet.getRange(`${col(i)}1:${col(i)}${values.length}`).format.columnWidth=width;
 });
 for(let r=1;r<values.length;r++){
  let lines=1;
  values[r].forEach((v,c)=>{if(typeof v==='string'){const width=table.columns[c].includes('quote')||table.columns[c].includes('reason')||['extractor','reviewer'].includes(table.columns[c])?64:['value','scope','target'].includes(table.columns[c])?42:24;lines=Math.max(lines,...v.split('\n').map(t=>Math.ceil(t.length/Math.max(8,width/1.5))));}});
  sheet.getRange(`A${r+1}:${last}${r+1}`).format.rowHeight=Math.min(409,Math.max(28,lines*14+8));
 }
 sheet.freezePanes.freezeRows(1);sheet.freezePanes.freezeColumns(Math.min(3,table.columns.length));
 if(table.rows.length){const t=sheet.tables.add(`A1:${last}${values.length}`,true,`EcologyTable${data.sheets.indexOf(table)+1}`);t.showFilterButton=true;}
}
workbook.recalculate();
const errors=await workbook.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:10},maxChars:1500});
console.log(errors.ndjson);
if(args.previews){
 await fs.mkdir(args.previews,{recursive:true});
 for(let i=0;i<data.sheets.length;i++){
  const table=data.sheets[i];const preview=await workbook.render({sheetName:table.name,range:`A1:${col(Math.min(table.columns.length-1,8))}${Math.min(table.rows.length+1,7)}`,scale:1.5,format:'png'});
  await fs.writeFile(path.join(args.previews,`${i+1}.png`),new Uint8Array(await preview.arrayBuffer()));
 }
}
const output=await SpreadsheetFile.exportXlsx(workbook);await output.save(args.output);

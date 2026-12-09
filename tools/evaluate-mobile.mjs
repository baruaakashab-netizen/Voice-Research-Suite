// Local, blinded-label evaluation for the experimental mobile algorithm.
// Run: node tools/evaluate-mobile.mjs study-manifest.json > study-results.json
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {dirname, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {readWave,describe,compare} from '../mobile/signal.mjs';

export function summarize(predictions) {
  const matrix=[[0,0,0],[0,0,0]]; // columns A, B, no usable decision
  for(const {truth,match} of predictions) matrix[truth][match===null?2:match]++;
  const correct=matrix[0][0]+matrix[1][1], total=predictions.length;
  const accepted=total-matrix[0][2]-matrix[1][2];
  const recalls=matrix.map((row,i)=>row[i]/row.reduce((a,b)=>a+b,0));
  return {matrix,total,accepted,coverage:accepted/total,correct,
    accepted_accuracy:accepted ? correct/accepted : null,
    balanced_recall_including_no_decision:recalls.every(Number.isFinite)?(recalls[0]+recalls[1])/2:null};
}

export async function audit(manifest, readClip) {
  if(!Array.isArray(manifest) || !manifest.length) throw Error('Expected a nonempty array.');
  const people=new Map(),seen=new Set();
  for(const [index,r] of manifest.entries()){
    if(!r || !/^[A-Za-z0-9_-]{1,32}$/.test(r.speaker??'') ||
      typeof r.session!=='string' || !r.session.trim() || !['enroll','test'].includes(r.split) ||
      ![0,1].includes(r.label) || typeof r.file!=='string') throw Error('Invalid manifest row '+(index+1));
    const raw=await readClip(r.file);
    const clip=readWave(raw); const hash=createHash('sha256').update(String(clip.rate))
      .update(Buffer.from(clip.samples.buffer,clip.samples.byteOffset,clip.samples.byteLength)).digest('hex');
    if(seen.has(hash)) throw Error('Duplicate decoded recording at row '+(index+1));
    seen.add(hash);
    let feature=null;
    try {feature=describe(clip).feature;}
    catch(e){if(r.split==='enroll') throw Error('Enrollment quality failed at row '+(index+1));}
    if(!people.has(r.speaker)) people.set(r.speaker,[]);
    people.get(r.speaker).push({...r,feature});
  }
  const speakers=[];
  for(const [speaker,rows] of people){
    const train=rows.filter(r=>r.split==='enroll'), held=rows.filter(r=>r.split==='test');
    const sessions=new Set(train.map(r=>r.session));
    if(held.some(r=>sessions.has(r.session))) throw Error('Enrollment/test session overlap for '+speaker);
    const groups=[0,1].map(i=>train.filter(r=>r.label===i).map(r=>r.feature));
    if(groups.some(g=>g.length<3) || new Set(held.map(r=>r.label)).size!==2) throw Error('Insufficient enrollment or test class coverage for '+speaker);
    const pred=held.map(r=>({truth:r.label,match:r.feature?compare(groups,r.feature).match:null}));
    speakers.push({speaker,...summarize(pred),quality_rejections:held.filter(r=>!r.feature).length});
  }
  return {algorithm:'mobile spectral reference comparison v0.2',speakers};
}

if(process.argv[1] && import.meta.url===pathToFileURL(resolve(process.argv[1])).href){
  try{
    const path=resolve(process.argv[2]);const manifest=JSON.parse(await readFile(path,'utf8'));
    const report=await audit(manifest,async f=>{const b=await readFile(resolve(dirname(path),f));return Uint8Array.from(b).buffer;});
    console.log(JSON.stringify(report,null,2));
  }catch(e){console.error(e.message);process.exitCode=1;}
}

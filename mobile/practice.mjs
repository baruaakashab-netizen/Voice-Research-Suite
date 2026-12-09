import {compare, describe, example, readWave} from './signal.mjs';

const el = id => document.getElementById(id);
const groups = [[], []];
let busy = false, generation = 0, stopCapture = null;

function message(title, detail) {
  el('headline').textContent = title;
  el('detail').textContent = detail;
}

function draw(samples) {
  const canvas = el('wave'), ctx = canvas.getContext('2d');
  ctx.clearRect(0,0,canvas.width,canvas.height);
  if (!samples) return;
  ctx.fillStyle = '#17675f';
  for (let col=0; col<canvas.width; col++) {
    const a = Math.floor(col*samples.length/canvas.width);
    const b = Math.floor((col+1)*samples.length/canvas.width);
    let lo=0, hi=0;
    for(let i=a;i<b;i++) { lo=Math.min(lo,samples[i]); hi=Math.max(hi,samples[i]); }
    ctx.fillRect(col,(1-hi)*canvas.height/2,1,Math.max(1,(hi-lo)*canvas.height/2));
  }
}

function update() {
  groups.forEach((g,i)=>el('count'+i).textContent=g.length+' enrolled · '+Math.max(0,3-g.length)+' more needed');
  for(const id of ['record','choose','demo','mode','name0','name1']) el(id).disabled=busy;
}

function showComparison(result, labels, seconds, demo=false) {
  const title = result.match === null ? 'No clear match' : 'Closest match: '+labels[result.match];
  message((demo?'Example · ':'')+title, seconds.toFixed(1)+' seconds analyzed. '+result.reason);
}

function consume(clip, mode) {
  const labels=[el('name0').value.trim(),el('name1').value.trim()];
  if(labels.some(x=>!x) || labels[0].toLowerCase()===labels[1].toLowerCase()) throw Error('Give each reference a different, nonempty label.');
  const {feature,seconds}=describe(clip);
  if(mode==='test') showComparison(compare(groups,feature),labels,seconds);
  else {
    const g=groups[Number(mode)];
    if(g.length>=15) throw Error('This reference already has 15 clips.');
    if(groups.flat().some(v=>v.every((x,i)=>Math.abs(x-feature[i])<1e-8))) throw Error('This recording has already been enrolled. Choose a different take.');
    g.push(feature);
    message('Reference clip added',labels[Number(mode)]+' now has '+g.length+' clip(s).');
  }
  draw(clip.samples);
}

async function task(work) {
  if(busy) return;
  busy=true; update(); const token=generation;
  try {await work(token);}
  catch(err) {
    if(token===generation) { draw(null);message('Could not analyze this clip',err.message || 'Please try again.'); }
  } finally {if(token===generation){busy=false;update();}}
}

el('choose').onclick=()=>el('file').click();
el('file').onchange=()=>task(async token=>{
  const file=el('file').files[0]; el('file').value='';
  if(!file) return;
  if(file.size>5000000) throw Error('Choose a WAV file smaller than 5 MB.');
  const bytes=await file.arrayBuffer();
  if(token===generation) consume(readWave(bytes),el('mode').value);
});

el('record').onclick=()=>task(async token=>{
  if(!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder)
    throw Error('Recording is unavailable in this browser. Choose a WAV file instead.');
  const mode=el('mode').value;
  message('Waiting for microphone','Allow microphone access, or choose a WAV file.');
  const stream=await navigator.mediaDevices.getUserMedia({audio:true});
  let ctx, recorder, timer;
  try {
    if(token!==generation || document.hidden) return;
    ctx=new AudioContext();
    recorder=new MediaRecorder(stream);
    const chunks=[];
    recorder.ondataavailable=e=>{if(e.data.size) chunks.push(e.data);};
    const finished=new Promise((resolve,reject)=>{
      recorder.onstop=resolve;
      recorder.onerror=()=>reject(Error('Microphone capture failed.'));
    });
    stopCapture=()=>{stream.getTracks().forEach(t=>t.stop());if(recorder.state==='recording')recorder.stop();};
    recorder.start();message('Recording…','Speak one short phrase. Recording stops after four seconds.');
    timer=setTimeout(()=>{if(recorder.state==='recording')recorder.stop();},4000);
    await finished;
    stream.getTracks().forEach(t=>t.stop());
    if(token!==generation) return;
    const decoded=await ctx.decodeAudioData(await new Blob(chunks,{type:recorder.mimeType}).arrayBuffer());
    if(token===generation) consume({samples:decoded.getChannelData(0),rate:decoded.sampleRate},mode);
  } finally {
    clearTimeout(timer);stream.getTracks().forEach(t=>t.stop());
    if(token===generation) stopCapture=null;
    if(ctx && ctx.state!=='closed') await ctx.close();
  }
});

el('demo').onclick=()=>task(async()=>{
  const refs=[0,1].map(g=>[0,1,2].map(t=>describe(example(g,t)).feature));
  const clip=example(0,4), input=describe(clip);
  showComparison(compare(refs,input.feature),['sound A','sound B'],input.seconds,true);
  draw(clip.samples);
  el('result').scrollIntoView({block:'center'});
});

function cancel() {
  generation++;const stop=stopCapture;stopCapture=null;if(stop)stop();
  busy=false;update();
}
function clear() {
  cancel();groups.forEach(g=>g.length=0);draw(null);
  el('name0').value='Habitual voice';el('name1').value='Practice target';el('mode').value='0';el('file').value='';
  update();message('Session cleared','No reference features or waveform remain on this screen.');
}
el('reset').onclick=clear;
window.addEventListener('pagehide',clear);
document.addEventListener('visibilitychange',()=>{if(document.hidden && busy){cancel();draw(null);message('Capture canceled','Start again when you are ready.');}});
update();

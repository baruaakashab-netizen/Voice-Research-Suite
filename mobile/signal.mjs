// Deliberately small offline baseline, separate from the Python research models.
const MIN_SECONDS = 0.5;
const MAX_SECONDS = 12;
const FREQUENCIES = [125, 180, 250, 360, 500, 710, 1000, 1400, 2000, 2800, 3600];

export function readWave(buffer) {
  const d = new DataView(buffer);
  const tag = (p) => String.fromCharCode(...new Uint8Array(buffer, p, 4));
  if (d.byteLength < 44 || tag(0) !== 'RIFF' || tag(8) !== 'WAVE') {
    throw Error('Choose an uncompressed 16-bit PCM WAV file.');
  }
  let channels, rate, dataOffset, size;
  for (let p = 12; p + 8 <= d.byteLength;) {
    const n = d.getUint32(p + 4, true), start = p + 8;
    if (n > d.byteLength - start) throw Error('The WAV file is incomplete.');
    if (tag(p) === 'fmt ') {
      if (n < 16 || d.getUint16(start, true) !== 1 || d.getUint16(start+14,true) !== 16)
        throw Error('Export the recording as 16-bit PCM WAV.');
      channels = d.getUint16(start+2,true);
      rate = d.getUint32(start+4,true);
    } else if (tag(p) === 'data') { dataOffset = start; size = n; }
    p = start + n + (n % 2);
  }
  if (![1,2].includes(channels) || !(rate >= 8000 && rate <= 96000) || dataOffset === undefined)
    throw Error('Use a mono or stereo WAV at 8–96 kHz.');
  const frames = size / (2 * channels);
  if (!Number.isInteger(frames) || frames < MIN_SECONDS*rate || frames > MAX_SECONDS*rate)
    throw Error('Use a clip lasting 0.5–12 seconds.');
  const samples = new Float32Array(frames);
  for (let i=0; i<frames; i++) {
    let sum=0;
    for(let ch=0;ch<channels;ch++) sum+=d.getInt16(dataOffset+2*(i*channels+ch),true);
    samples[i]=sum/(32768*channels);
  }
  return {samples,rate};
}

export function describe({samples,rate}) {
  if (!Number.isFinite(rate) || rate<8000 || rate>96000 || samples.length/rate<MIN_SECONDS || samples.length/rate>MAX_SECONDS)
    throw Error('Use a clip lasting 0.5–12 seconds at 8–96 kHz.');
  const n = Math.round(.04*rate), hop=Math.round(.02*rate);
  let clipped=0,active=0;
  for(const x of samples) {
    if (!Number.isFinite(x)) throw Error('Invalid audio sample.');
    if(Math.abs(x)>.985) clipped++;
  }
  if(clipped/samples.length>.02) throw Error('Audio is clipping. Lower the input level and try again.');
  const weights=Array.from({length:n},(_,i)=>.5-.5*Math.cos(2*Math.PI*i/(n-1)));
  const coeffs=FREQUENCIES.map(f=>2*Math.cos(2*Math.PI*f/rate));
  const feature=coeffs.map(()=>0);
  for(let p=0;p+n<=samples.length;p+=hop) {
    let power=0; for(let i=0;i<n;i++) power+=samples[p+i]**2;
    if(power/n<1e-5) continue;
    active++;
    const band=coeffs.map(k=>{
      let a=0,b=0;
      for(let i=0;i<n;i++){const next=samples[p+i]*weights[i]+k*a-b;b=a;a=next;}
      return Math.max(1e-12,a*a+b*b-k*a*b)/(power*n);
    });
    band.forEach((v,i)=>feature[i]+=Math.log10(Math.max(1e-7,v)));
  }
  if(active < 8) throw Error('Too little active audio. Move closer and try again.');
  return {feature:feature.map(v=>v/active), seconds:samples.length/rate};
}

const distance=(a,b)=>Math.sqrt(a.reduce((s,x,i)=>s+(x-b[i])**2,0)/a.length);
const centroid=rows=>rows[0].map((_,i)=>rows.reduce((s,r)=>s+r[i],0)/rows.length);

export function compare(groups, clip) {
  if(groups.length!==2 || groups.some(g=>g.length<3)) throw Error('Add three different clips to each reference first.');
  const centers=groups.map(centroid);
  const gap=distance(...centers);
  const spread=groups.map((g,i)=>Math.max(...g.map(x=>distance(x,centers[i]))));
  const ds=centers.map(c=>distance(c,clip));
  const best=ds[0]<=ds[1]?0:1;
  if(gap<.12 || gap<Math.max(...spread)) return {match:null,reason:'The enrolled references overlap.'};
  if(ds[best]>Math.max(.22,2*spread[best],.6*gap)) return {match:null,reason:'The clip is outside the enrolled examples.'};
  if(Math.abs(ds[0]-ds[1]) < .2*gap) return {match:null,reason:'The clip is similarly close to both references.'};
  return {match:best,reason:'Closest acoustic reference in this session.'};
}

export function example(group, take) {
  const rate=16000, samples=new Float32Array(2*rate), f=(group?245:124)+take*.6;
  for(let i=0;i<samples.length;i++) samples[i]=.24*Math.sin(2*Math.PI*f*i/rate)+.05*Math.sin(6*Math.PI*f*i/rate);
  return {rate,samples};
}

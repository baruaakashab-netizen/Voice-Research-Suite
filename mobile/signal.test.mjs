import test from 'node:test';
import assert from 'node:assert/strict';
import {readWave,describe,compare,example} from './signal.mjs';
const f=(g,t)=>describe(example(g,t)).feature;
const groups=[0,1].map(g=>[0,1,2].map(t=>f(g,t)));
test('held-out generated clips resolve to the corresponding reference',()=>{
  for(let g=0;g<2;g++) assert.equal(compare(groups,f(g,4)).match,g);
});
test('overlapping references abstain',()=>assert.equal(compare([groups[0],groups[0]],f(0,4)).match,null));
test('rejects out-of-reference and equidistant input',()=>{
  assert.equal(compare(groups,Array(11).fill(99)).match,null);
  const mid=groups[0][0].map((x,i)=>(x+groups[1][0][i])/2);
  assert.equal(compare(groups,mid).match,null);
});
test('minimum enrollment and signal quality are enforced',()=>{
  assert.throws(()=>compare([[],[]],f(0,0)),/three/);
  for(const v of [0,1,NaN]) assert.throws(()=>describe({samples:new Float32Array(16000).fill(v),rate:16000}));
});
test('WAV decoding validates boundaries and normalizes signed PCM',()=>{
  const b=Buffer.alloc(44+16000*2);b.write('RIFF');b.writeUInt32LE(b.length-8,4);
  b.write('WAVEfmt ',8);b.writeUInt32LE(16,16);b.writeUInt16LE(1,20);b.writeUInt16LE(1,22);
  b.writeUInt32LE(16000,24);b.writeUInt32LE(32000,28);b.writeUInt16LE(2,32);b.writeUInt16LE(16,34);
  b.write('data',36);b.writeUInt32LE(32000,40);b.writeInt16LE(-32768,44);
  const arr=Uint8Array.from(b).buffer;assert.equal(readWave(arr).samples[0],-1);
  assert.throws(()=>readWave(arr.slice(0,100)),/incomplete/);
  assert.throws(()=>readWave(new ArrayBuffer(5)),/PCM WAV/);
});

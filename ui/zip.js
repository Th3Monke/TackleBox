// Zip (stored) writer, zip reader, tar reader
const CRC=(()=>{const t=new Uint32Array(256);for(let i=0;i<256;i++){let c=i;for(let k=0;k<8;k++)c=c&1?c>>>1^0xEDB88320:c>>>1;t[i]=c>>>0}return b=>{let c=~0;for(let i=0;i<b.length;i++)c=t[(c^b[i])&255]^c>>>8;return~c>>>0}})();
function zipMake(files){const parts=[],cd=[];let off=0;const d=new Date(),dt=(d.getFullYear()-1980)<<9|(d.getMonth()+1)<<5|d.getDate(),tm=d.getHours()<<11|d.getMinutes()<<5|d.getSeconds()>>1;
 for(const f of files){const n=new TextEncoder().encode(f.path),c=CRC(f.data),h=new DataView(new ArrayBuffer(46));
  h.setUint32(0,0x02014b50,true);h.setUint16(4,20,true);h.setUint16(6,20,true);h.setUint16(8,0x800,true);h.setUint16(12,tm,true);h.setUint16(14,dt,true);h.setUint32(16,c,true);h.setUint32(20,f.data.length,true);h.setUint32(24,f.data.length,true);h.setUint16(28,n.length,true);h.setUint32(42,off,true);
  const l=new Uint8Array(30);l.set([0x50,0x4b,3,4]);l.set(new Uint8Array(h.buffer,6,24),4);l[28]=l[29]=0;
  parts.push(l,n,f.data);cd.push(new Uint8Array(h.buffer),n);off+=30+n.length+f.data.length}
 let cs=0;for(const x of cd)cs+=x.length;const e=new DataView(new ArrayBuffer(22));e.setUint32(0,0x06054b50,true);e.setUint16(8,files.length,true);e.setUint16(10,files.length,true);e.setUint32(12,cs,true);e.setUint32(16,off,true);
 return new Blob([...parts,...cd,new Uint8Array(e.buffer)],{type:'application/zip'})}
const inflate=async(b,k)=>new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream(k))).arrayBuffer());
async function zipRead(b){const v=new DataView(b.buffer,b.byteOffset,b.length);let e=b.length-22;while(e>=0&&v.getUint32(e,true)!==0x06054b50)e--;if(e<0)throw Error('That is not a .zip file.');
 const out=[];let p=v.getUint32(e+16,true);for(let i=v.getUint16(e+10,true);i--;){if(v.getUint32(p,true)!==0x02014b50)throw Error('That .zip file is damaged.');const m=v.getUint16(p+10,true),cs=v.getUint32(p+20,true),nl=v.getUint16(p+28,true),lo=v.getUint32(p+42,true);const path=str(b.subarray(p+46,p+46+nl));
  const s=lo+30+v.getUint16(lo+26,true)+v.getUint16(lo+28,true),raw=b.subarray(s,s+cs);if(!path.endsWith('/'))out.push({path,data:async()=>{const d=m===8?await inflate(raw,'deflate-raw'):raw;return d}});
  p+=46+nl+v.getUint16(p+30,true)+v.getUint16(p+32,true)}return out}
function tarRead(b){const out=[];let p=0,long=null;const s=(o,n)=>str(b.subarray(o,o+n)).split('\0')[0];while(p+512<=b.length&&b[p]){const size=parseInt(s(p+124,12).trim()||'0',8),type=String.fromCharCode(b[p+156]||48);const data=b.subarray(p+512,p+512+size);if(data.length<size)throw Error('The firmware file is incomplete.');
  if(type==='L')long=str(data).split('\0')[0];else if(type==='x'){const m=/\d+ path=(.*)\n/.exec(str(data));if(m)long=m[1]}
  else{const pre=s(p+257,6).startsWith('ustar')&&s(p+345,155);const name=long||(pre?pre+'/':'')+s(p,100);long=null;if(type==='0')out.push({path:name.replace(/^\.\//,''),data})}
  p+=512+Math.ceil(size/512)*512}return out}

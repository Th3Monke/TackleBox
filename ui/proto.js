// Flipper RPC: small protobuf codec + session
const Pb={
 varint(n,o){n=Number(n);while(n>127){o.push(n%128|128);n=Math.floor(n/128)}o.push(n)},
 enc(f){ // [[field, value]] value: number|bool|string|Uint8Array|nested array
  const o=[];for(const [id,v] of f){if(v===undefined||v===null)continue;
   if(typeof v==='number'||typeof v==='boolean'){Pb.varint(id*8,o);Pb.varint(+v,o);continue}
   const b=typeof v==='string'?new TextEncoder().encode(v):v instanceof Uint8Array?v:Pb.enc(v);
   Pb.varint(id*8+2,o);Pb.varint(b.length,o);for(let i=0;i<b.length;i++)o.push(b[i])}
  return Uint8Array.from(o)},
 rv(b,p){let r=0,m=1;for(;;){if(p>=b.length)return null;const c=b[p++];r+=(c&127)*m;m*=128;if(c<128)return[r,p];if(m>2**70)throw Error('Bad data from Flipper')}},
 dec(b){const r={};let p=0;while(p<b.length){const t=Pb.rv(b,p);if(!t)throw Error('Bad data from Flipper');p=t[1];const id=Math.floor(t[0]/8),w=t[0]%8;let v;
   if(w===0){const x=Pb.rv(b,p);if(!x)throw Error('Bad data from Flipper');v=x[0];p=x[1]}
   else if(w===2){const x=Pb.rv(b,p);if(!x||x[1]+x[0]>b.length)throw Error('Bad data from Flipper');v=b.subarray(x[1],x[1]+x[0]);p=x[1]+x[0]}
   else if(w===5){v=0;p+=4}else if(w===1){v=0;p+=8}else throw Error('Bad data from Flipper');
   (r[id]=r[id]||[]).push(v)}return r}};
const str=b=>b?new TextDecoder().decode(b):'';
const ERR={1:'The Flipper hit an unknown problem',3:'This firmware is too old for that. Update it first',4:'The Flipper is busy. Close the app running on it',5:'The SD card is not ready. Check that it is inserted',6:'Something with that name already exists',7:'That file or folder is not there',8:'The Flipper refused that path',9:'The Flipper will not allow that',10:'That name has characters the Flipper cannot use',11:'SD card error. It may be full or damaged',13:'That file is open on the Flipper',17:'The Flipper is busy. Close the app running on it',18:'That folder is not empty'};
class RpcError extends Error{constructor(c){super((ERR[c]||'The Flipper reported error '+c)+'.');this.code=c}}
const concat=a=>{let n=0;for(const x of a)n+=x.length;const r=new Uint8Array(n);n=0;for(const x of a){r.set(x,n);n+=x.length}return r};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
class Flipper{
 constructor(link){this.link=link;this.id=0;this.wait=new Map();this.buf=new Uint8Array(0);this.mode='text';this.text='';this.chain=Promise.resolve();link.ondata=d=>this.data(d);this.dead=false}
 data(d){
  if(this.mode==='text'){this.text+=String.fromCharCode(...d);return}
  if(this.mode==='skip')return;if(this.mode==='cli'){this.oncli(new TextDecoder().decode(d));return}
  this.buf=this.buf.length?concat([this.buf,d]):d;
  for(;;){let h;try{h=Pb.rv(this.buf,0)}catch(e){return this.fail(e)}if(!h||this.buf.length<h[1]+h[0])return;
   const body=this.buf.slice(h[1],h[1]+h[0]);this.buf=this.buf.slice(h[1]+h[0]);
   let m;try{m=Pb.dec(body)}catch(e){return this.fail(e)}this.msg(m)}}
 msg(m){if(m[22]&&this.onframe){const f=Pb.dec(m[22][0]);if(f[1])this.onframe(f[1][0],f[2]?f[2][0]:0);return}
  const w=this.wait.get(m[1]?m[1][0]:0);if(!w)return;w.t=Date.now();
  const st=m[2]?m[2][0]:0;if(st){w.no(new RpcError(st));return}
  w.got.push(m);if(!(m[3]&&m[3][0]))w.ok(w.got)}
 fail(e){this.dead=true;for(const w of this.wait.values())w.no(e);this.wait.clear()}
 async start(){
  const until=async(t,ms)=>{const end=Date.now()+ms;while(Date.now()<end){if(this.text.includes(t))return true;if(this.dead)throw Error('Unplugged');await sleep(15)}return false};
  await until('>: ',2000);this.text='';
  await this.link.write(new TextEncoder().encode('start_rpc_session\r'));
  await until('\n',2000);this.mode='skip';await sleep(120);this.mode='rpc';
  await this.call(5,[[1,Uint8Array.of(7,7)]],4000)}
 frame(id,field,body,next){const m=Pb.enc([[1,id],[3,next?1:undefined],[field,body]]);const h=[];Pb.varint(m.length,h);return concat([Uint8Array.from(h),m])}
 lock(fn){const p=this.chain.then(fn);this.chain=p.catch(()=>{});return p}
 begin(ms){const id=this.id=this.id%60000+1;const w={got:[],t:Date.now(),done:false};
  w.p=new Promise((ok,no)=>{const iv=setInterval(()=>{if(Date.now()-w.t>ms)w.no(Error('The Flipper stopped answering. Unplug it and plug it back in.'))},250);
   const end=f=>v=>{if(w.done)return;w.done=true;clearInterval(iv);this.wait.delete(id);f(v)};w.ok=end(ok);w.no=end(no)});
  w.p.catch(()=>{});this.wait.set(id,w);if(this.dead)w.no(Error('The Flipper was unplugged.'));return[id,w]}
 call(field,body,ms=15000){return this.lock(async()=>{const[id,w]=this.begin(ms);await this.link.write(this.frame(id,field,body));return w.p})}
 async pairs(req,res){const o={};for(const m of await this.call(req,[]))if(m[res]){const p=Pb.dec(m[res][0]);o[str(p[1]&&p[1][0])]=str(p[2]&&p[2][0])}return o}
 info(){return this.pairs(32,33)} power(){return this.pairs(44,45)}
 async storage(){const r=Pb.dec((await this.call(28,[[1,'/ext']]))[0][29][0]);return{total:r[1]?r[1][0]:0,free:r[2]?r[2][0]:0}}
 async list(path){const out=[];for(const m of await this.call(7,[[1,path]],30000))if(m[8]){const l=Pb.dec(m[8][0]);for(const f of l[1]||[]){const x=Pb.dec(f);out.push({dir:!!(x[1]&&x[1][0]),name:str(x[2]&&x[2][0]),size:x[3]?x[3][0]:0})}}return out}
 async exists(path){try{await this.call(24,[[1,path]]);return true}catch(e){if(e.code===7)return false;throw e}}
 async read(path){const parts=[];for(const m of await this.call(9,[[1,path]]))if(m[10]){const r=Pb.dec(m[10][0]);if(r[1]){const f=Pb.dec(r[1][0]);if(f[4])parts.push(f[4][0])}}return concat(parts)}
 write(path,data,onp){return this.lock(async()=>{const[id,w]=this.begin(30000);let p=0;
   do{const c=data.subarray(p,p+512);p+=c.length;w.t=Date.now();
    await this.link.write(this.frame(id,11,[[1,path],[2,[[4,c]]]],p<data.length));if(onp)onp(p)}while(p<data.length&&!w.done&&!this.dead);
   return w.p})}
 async mkdir(path){try{await this.call(13,[[1,path]])}catch(e){if(e.code!==6)throw e}}
 md5(path){return this.call(14,[[1,path]],60000).then(r=>str(Pb.dec(r[0][15][0])[1][0]))}
 rename(a,b){return this.call(30,[[1,a],[2,b]])} remove(p,rec){return this.call(12,[[1,p],[2,rec?1:0]],60000)}
 screen(){return this.call(20,[])} key(k,t){return this.call(23,[[1,k],[2,t]])}
 alert(){return this.call(38,[])}
 launch(name,args){return this.call(16,[[1,name],[2,args||'']])} exitApp(){return this.call(47,[])}
 loadFile(p){return this.call(48,[[1,p]])} press(b){return this.call(49,[[1,b]])} release(){return this.call(50,[])}
 untar(tar,out){return this.call(71,[[1,tar],[2,out]],180000)}
 show(b){return this.call(26,[[1,[[1,b]]]])} unshow(){return this.call(27,[])}
 async cli(on){await this.lock(()=>this.link.write(this.frame(0,19,[])));this.mode='cli';this.oncli=on;this.buf=new Uint8Array(0);await sleep(250);await this.type('\r')}
 type(t){return this.link.write(new TextEncoder().encode(t))}
 clock(d){return this.call(37,[[1,[[1,d.getHours()],[2,d.getMinutes()],[3,d.getSeconds()],[4,d.getDate()],[5,d.getMonth()+1],[6,d.getFullYear()],[7,d.getDay()||7]]]])}
 reboot(mode){return this.lock(async()=>{const[id]=this.begin(3000);await this.link.write(this.frame(id,31,[[1,mode]]))})}
 async prepareUpdate(manifest){const r=await this.call(41,[[1,manifest]],60000);const c=r[0][46]?(Pb.dec(r[0][46][0])[1]||[0])[0]:0;
  if(c)throw Error(['','Bad install path','Install folder missing','Install file is damaged','Install files are incomplete','Install files are damaged','Could not save install details','This firmware is for a different device','This firmware package is too old','The Flipper has no internal space left. Restart it and try again','The Flipper refused the update'][c]||'The Flipper refused the update')}
}
// Links: local helper (exe) or the browser's own USB serial access
class HelperLink{constructor(ws){this.ws=ws;this.acks=[]}
 write(b){return new Promise((ok,no)=>{if(this.ws.readyState!==1)return no(Error('The Flipper was unplugged.'));this.acks.push([ok,no]);this.ws.send(b)})}
 ack(){const a=this.acks.shift();if(a)a[0]()}
 close(){for(const a of this.acks)a[1](Error('The Flipper was unplugged.'));this.acks=[]}}
class SerialLink{constructor(port){this.port=port}
 async open(){await this.port.open({baudRate:230400,bufferSize:65536});await this.port.setSignals({dataTerminalReady:true}).catch(()=>{});this.w=this.port.writable.getWriter();
  (async()=>{try{const r=this.r=this.port.readable.getReader();for(;;){const{value,done}=await r.read();if(done)break;this.ondata&&this.ondata(value)}}catch(e){}this.onclose&&this.onclose()})()}
 write(b){return this.w.write(b)}
 async close(){try{await this.r.cancel();this.r.releaseLock();this.w.releaseLock();await this.port.close()}catch(e){}}}
// Pretend Flipper for looking around
class Demo{
 constructor(){this.fs=new Map();const d=p=>this.fs.set(p,null),f=(p,t)=>this.fs.set(p,new TextEncoder().encode(t));d('/ext');d('/ext/apps_data');d('/int');
  for(const c of CATS)d('/ext/'+c.dir);d('/ext/subghz/assets');d('/ext/apps/Tools');f('/ext/infrared/Living_room_TV.ir','Filetype: IR signals file\nVersion: 1\n#\nname: Power\ntype: parsed\nprotocol: NEC\naddress: 04 00 00 00\ncommand: 08 00 00 00\n#\nname: Vol_up\ntype: parsed\nprotocol: NEC\naddress: 04 00 00 00\ncommand: 02 00 00 00\n#\nname: Vol_dn\ntype: parsed\nprotocol: NEC\naddress: 04 00 00 00\ncommand: 03 00 00 00\n#\nname: Mute\ntype: parsed\nprotocol: NEC\naddress: 04 00 00 00\ncommand: 09 00 00 00\n');f('/ext/infrared/Bedroom_fan.ir','Filetype: IR signals file\nVersion: 1\n#\nname: Power\ntype: parsed\nprotocol: NEC\naddress: 01 00 00 00\ncommand: 02 00 00 00\n');f('/ext/nfc/Test_tag.nfc','Filetype: Flipper NFC device\n');f('/ext/badusb/demo_windows.txt','REM Example script\n');this.fw='1.5.1';this.mntm=false;this.sel=0}
 async info(){return{firmware_api_major:'88',firmware_api_minor:'2',hardware_name:'Demo',hardware_model:'Flipper Zero',hardware_target:'7',firmware_version:this.fw,firmware_origin_fork:this.mntm?'Momentum':'Official'}}
 async power(){return{charge_level:'84'}} async storage(){return{total:31e9,free:27.4e9}}
 async list(p){if(!this.fs.has(p))throw new RpcError(7);const o=[];for(const[k,v]of this.fs)if(k.startsWith(p+'/')&&!k.slice(p.length+1).includes('/'))o.push({dir:v===null,name:k.slice(p.length+1),size:v?v.length:0});return o}
 async exists(p){return this.fs.has(p)} async read(p){if(!this.fs.get(p))throw new RpcError(7);return this.fs.get(p)}
 async write(p,d,on){await sleep(120);if(on)on(d.length);this.fs.set(p,d)} async mkdir(p){if(!this.fs.has(p))this.fs.set(p,null)}
 async rename(a,b){for(const[k,v]of[...this.fs])if(k===a||k.startsWith(a+'/')){this.fs.delete(k);this.fs.set(b+k.slice(a.length),v)}}
 async remove(p){for(const k of[...this.fs.keys()])if(k===p||k.startsWith(p+'/'))this.fs.delete(k)}
 async screen(){this.draw()} async key(k,t){if(t===2){if(k===0)this.sel=(this.sel+4)%5;if(k===1)this.sel=(this.sel+1)%5;this.draw()}}
 draw(){if(!this.onframe)return;const c=document.createElement('canvas');c.width=128;c.height=64;const x=c.getContext('2d',{willReadFrequently:true});x.fillStyle='#fff';x.fillRect(0,0,128,64);x.font='20px Pixel';x.textBaseline='middle';
  const it=['Sub-GHz','NFC','Infrared','Bad USB','Apps'];for(let i=-1;i<2;i++){const y=32+i*21;x.fillStyle='#000';if(!i)x.fillRect(2,y-10,118,20);x.fillStyle=i?'#000':'#fff';x.fillText(it[(this.sel+i+5)%5],10,y+1)}x.fillStyle='#000';x.fillRect(124,2,1,60);x.fillRect(123,2+this.sel*12,3,12);
  const p=x.getImageData(0,0,128,64).data,b=new Uint8Array(1024);for(let i=0;i<8192;i++)if(p[i*4]<128)b[(i>>10)*128+i%128]|=1<<((i>>7)&7);this.onframe(b,0)}
 async md5(p){return md5(await this.read(p))} async launch(){} async exitApp(){} async loadFile(){} async press(){} async release(){}
 async untar(t,out){for(const f of tarRead(await inflate(await this.read(t),'gzip'))){const q=(out+'/'+f.path).split('/');for(let i=3;i<q.length;i++)await this.mkdir(q.slice(0,i).join('/'));this.fs.set(q.join('/'),f.data)}}
 async show(b){const f=new Uint8Array(1024);for(let i=0;i<8192;i++)if(b[i>>3]>>(i&7)&1)f[(i>>10)*128+i%128]|=1<<((i>>7)&7);this.onframe&&this.onframe(f,0)} async unshow(){this.draw()}
 async cli(on){this.oncli=on;on('Demo Flipper command line\r\nType help\r\n\r\n>: ')} async type(t){const c=t.trim();this.oncli(c+'\r\n'+(c==='help'?'help  date  uptime\r\n':c==='date'?new Date().toLocaleString()+'\r\n':c==='uptime'?'Uptime: 0h12m\r\n':c?'This is only a demo\r\n':'')+'\r\n>: ')}
 async alert(){} async clock(){} async reboot(){} async prepareUpdate(){} }

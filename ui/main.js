const CATS=[
 {dir:'subghz',name:'Sub-GHz',what:'Saved radio signals, like your own garage or gate remote',ext:['sub']},
 {dir:'infrared',name:'Infrared',what:'TV, air con and other remotes',ext:['ir']},
 {dir:'nfc',name:'NFC',what:'Tap cards and tags',ext:['nfc','shd','mfc']},
 {dir:'lfrfid',name:'125 kHz RFID',what:'Older key fobs and badges',ext:['rfid']},
 {dir:'ibutton',name:'iButton',what:'Round metal touch keys',ext:['ibtn']},
 {dir:'badusb',name:'Bad USB',what:'Scripts the Flipper types into a computer. Read one before you run it',ext:[]},
 {dir:'apps',name:'Apps',what:'Games and tools that run on the Flipper',ext:['fap'],put:'apps/Tools'},
 {dir:'apps_data/music_player',name:'Music',what:'Tunes for the music player app',ext:['fmf']}];
const HELP=!!window.TB_TOKEN,SITE=!HELP;
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const el=(t,a={},...k)=>{const e=document.createElement(t);for(const x in a)x.startsWith('on')?e.addEventListener(x.slice(2),a[x]):x==='class'?e.className=a[x]:x.startsWith('aria-')?a[x]!=null&&e.setAttribute(x,String(a[x])):a[x]===true?e.setAttribute(x,''):a[x]!==false&&a[x]!=null&&e.setAttribute(x,a[x]);e.append(...k.filter(x=>x!=null));return e};
const S={dev:null,demo:false,info:{},power:{},store:null,busy:false,path:null,queue:[],fw:{},updating:null};
const size=n=>n<1000?n+' B':n<1e6?(n/1e3).toFixed(n<1e4?1:0)+' KB':n<1e9?(n/1e6).toFixed(1)+' MB':(n/1e9).toFixed(1)+' GB';
const net=(u,o={})=>HELP?fetch(`/net?t=${TB_TOKEN}&u=${encodeURIComponent(u)}`,o):fetch(u,o);
async function getJSON(u,o){const r=await net(u,o);if(!r.ok)throw Error('The server answered with an error ('+r.status+').');return r.json()}
async function download(u,p,label,sha){p.set(label,0);const q=await net(u);if(!q.ok)throw Error('The download did not start. Check your internet and try again.');const len=+q.headers.get('content-length')||0,rd=q.body.getReader(),parts=[];let n=0;for(;;){const{value,done}=await rd.read();if(done)break;parts.push(value);n+=value.length;p.set(label,len?n/len:null)}const b=concat(parts);if(sha&&hex(await crypto.subtle.digest('SHA-256',b))!==sha)throw Error('The download was damaged, so nothing was installed. Try again.');return b}
const pref=(k,v)=>{try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(e){return null}};
function log(t){const l=$('#log'),at=l.scrollTop+l.clientHeight>l.scrollHeight-20;l.append('['+new Date().toLocaleTimeString()+'] '+t+'\n');while(l.childNodes.length>600)l.firstChild.remove();if(at)l.scrollTop=l.scrollHeight}
function say(t){$('#status').textContent=t;log(t)}
const join=(a,b)=>a.replace(/\/$/,'')+'/'+b;
const cleanName=n=>{n=n.normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/[^\x20-\x7e]|["*\/:<>?\\|]/g,'_').trim().slice(-120);return /^\.*$/.test(n)?'file':n};
function save(blob,name){const a=el('a',{href:URL.createObjectURL(blob),download:name});document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),60000)}
const stamp=()=>{const d=new Date(),p=n=>String(n).padStart(2,'0');return`${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())} ${p(d.getHours())}${p(d.getMinutes())}`};

/* dialogs */
const dlg=$('#dlg');let lockDlg=false;dlg.addEventListener('cancel',e=>{if(lockDlg)e.preventDefault()});
function ask({title,body,yes='OK',no='Cancel',input,check}){return new Promise(ok=>{lockDlg=false;const i=input!==undefined&&el('input',{type:'text',value:input,'aria-label':title}),c=check&&el('input',{type:'checkbox',checked:true});let res=null;
 const go=()=>{res=i?i.value.trim():{check:c?c.checked:false};if(i&&!res)return;dlg.close()};
 dlg.replaceChildren(el('h2',{},title),...(body||[]).map(b=>typeof b==='string'?el('p',{},b):b),...(i?[i]:[]),...(c?[el('label',{class:'check'},c,check)]:[]),el('div',{class:'row'},no&&el('button',{onclick:()=>dlg.close()},no),el('button',{class:'main',onclick:go},yes)));
 if(i)i.addEventListener('keydown',e=>{if(e.key==='Enter')go()});dlg.onclose=()=>ok(res);if(!dlg.open)dlg.showModal();if(i){i.focus();const d=input.lastIndexOf('.');i.setSelectionRange(0,d>0?d:input.length)}})}
function progress(title){lockDlg=true;const t=el('p',{role:'status'},'Starting…'),b=el('progress',{max:1}),n=el('p',{class:'sub',style:'margin-top:12px'},'Keep the Flipper plugged in.');dlg.onclose=null;dlg.replaceChildren(el('h2',{},title),t,b,n);if(!dlg.open)dlg.showModal();let last='';
 return{set(x,f){if(x!==last){last=x;t.textContent=x;log(x)}if(f==null)b.removeAttribute('value');else b.value=f},note(x){n.textContent=x},end(){lockDlg=false;dlg.onclose=null;dlg.close()}}}
const tell=(title,...body)=>ask({title,body,yes:'Got it',no:null});
async function job(title,fn){if(S.busy)return;if(!S.dev){tell('Plug in your Flipper first','Connect it with a USB cable, then try again.');return}
 S.busy=true;const p=progress(title);let r;try{r=await fn(p);p.end()}catch(e){p.end();say(title+' failed: '+e.message);tell('That did not work',e.message)}finally{S.busy=false;S.updating=null;paint()}return r}

/* navigation */
function go(id){for(const s of $$('main>section'))s.hidden=s.id!==id;for(const b of $$('nav [data-go]'))b.dataset.go===id?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current');$('main').scrollTop=0;if(id==='files')showFiles(S.path);if(id==='firmware')loadFw();if(PAGES[id])PAGES[id]()}
const PAGES={};
$$('[data-go]').forEach(b=>b.onclick=()=>go(b.dataset.go));
$('#adv').checked=pref('adv')==='1';const adv=()=>{pref('adv',$('#adv').checked?'1':'0');$$('.advOnly').forEach(e=>e.hidden=!$('#adv').checked);if(!$('#files').hidden)showFiles(S.path)};$('#adv').onchange=adv;
$('#logB').onclick=()=>{const l=$('#log');l.hidden=!l.hidden;$('#logB').setAttribute('aria-expanded',!l.hidden);l.scrollTop=l.scrollHeight};

/* screen */
let LC=[255,139,41];const lcd=$('#lcd'),cx=lcd.getContext('2d');let lure=true;
let lastFrame=null;function frame(b,o){lastFrame=b;const v=o>1;lcd.classList.toggle('tall',v);const W=v?64:128,H=v?128:64;if(lcd.width!==W){lcd.width=W;lcd.height=H}const im=cx.createImageData(W,H);
 for(let y=0;y<64;y++)for(let x=0;x<128;x++){const on=b[(y>>3)*128+x]>>(y&7)&1;let X=x,Y=y;if(o===1){X=127-x;Y=63-y}else if(o===2){X=y;Y=127-x}else if(o===3){X=63-y;Y=x}
  const i=(Y*W+X)*4;im.data[i]=on?0:LC[0];im.data[i+1]=on?0:LC[1];im.data[i+2]=on?0:LC[2];im.data[i+3]=255}cx.putImageData(im,0,0)}
// The mascot: an anglerfish whose lure lights up
function fish(x,ox,oy,s,fg,bg,lit){const p=(a,b,w=1,h=1,c=fg)=>{x.fillStyle=c;x.fillRect(ox+a*s,oy+b*s,w*s,h*s)};
 [[8,8,9],[6,9,13],[5,10,15],[4,11,16],[4,12,17],[3,13,18],[3,14,18],[3,15,18],[4,16,17],[4,17,16],[5,18,14],[7,19,10]].forEach(r=>p(r[0],r[1],r[2]));
 p(21,12,2,1);p(21,11,3,1);p(22,10,2,1);p(21,15,2,1);p(21,16,3,1);p(22,17,2,1);p(10,7,5,1);p(12,6,3,1);p(12,20,4,1);
 p(6,10,4,4,bg);p(7,11,2,2);p(3,16,9,2,bg);for(const a of[4,6,8,10])p(a,16);for(const a of[5,7,9])p(a,17);p(14,14,3,1,bg);p(15,15,2,1,bg);
 p(9,5);p(9,6);p(9,7);p(8,4);p(6,3,2,1);p(4,4,2,1);p(3,5);
 if(lit){p(2,6,3,3);p(3,7,1,1,bg);p(0,7);p(6,7);p(1,10);p(3,10)}else{p(2,6,3,1);p(2,8,3,1);p(2,7);p(4,7)}}
function idle(){if(S.dev)return;lcd.width=128;lcd.height=64;lcd.classList.remove('tall');const C=`rgb(${LC})`;cx.fillStyle=C;cx.fillRect(0,0,128,64);fish(cx,6,8,2,'#000',C,lure);cx.fillStyle='#000';cx.font='20px Pixel';cx.textBaseline='alphabetic';cx.fillText('Plug me',64,31);cx.fillText('in!',64,48);const m=cx.getImageData(62,0,66,64);for(let i=0;i<m.data.length;i+=4){const k=m.data[i+1]<LC[1]/2;m.data[i]=k?0:LC[0];m.data[i+1]=k?0:LC[1];m.data[i+2]=k?0:LC[2]}cx.putImageData(m,62,0)}
setInterval(()=>{if(!S.dev&&!matchMedia('(prefers-reduced-motion:reduce)').matches){lure=!lure;idle()}},900);

/* buttons: tap or hold */
const send=(k,t)=>S.dev&&!S.busy&&!S.cli&&S.dev.key(k,t).catch(e=>log(e.message));
function tap(k){send(k,0);send(k,2);send(k,1)}
$$('#pad button').forEach(b=>{const k=+b.dataset.k;let tm=0,rep=0,held=false,down=false;
 b.onpointerdown=e=>{if(e.button||!S.dev||S.busy)return;b.setPointerCapture(e.pointerId);down=true;held=false;b.classList.add('down');send(k,0);tm=setTimeout(()=>{held=true;send(k,3);rep=setInterval(()=>send(k,4),200)},450)};
 const up=()=>{if(!down)return;down=false;clearTimeout(tm);clearInterval(rep);b.classList.remove('down');if(!held)send(k,2);send(k,1)};b.onpointerup=up;b.onpointercancel=up;b.onclick=e=>{if(e.detail===0)tap(k)}});
addEventListener('keydown',e=>{if($('#home').hidden||dlg.open||!S.dev||e.ctrlKey||e.metaKey||e.altKey)return;const k={ArrowUp:0,ArrowDown:1,ArrowRight:2,ArrowLeft:3,Enter:4,Backspace:5,Escape:5}[e.key];if(k===undefined||k===4&&e.target.closest('button,a,input,#log'))return;e.preventDefault();if(!e.repeat||k<4)tap(k)});

/* connection */
const isMom=i=>/momentum/i.test(i.firmware_origin_fork||'')||/^mntm/i.test(i.firmware_version||'')||/momentum/i.test(i.firmware_origin_git||'');
const fwName=i=>{const f=i.firmware_origin_fork;return(isMom(i)?'Momentum':!f||/^official$/i.test(f)?'Official':f)+' '+(i.firmware_version&&i.firmware_version!=='unknown'?i.firmware_version:i.firmware_commit||'')};
async function refresh(){const d=S.dev;if(!d)return;S.info=await d.info();S.power=await d.power().catch(()=>({}));S.store=await d.storage().catch(()=>null)}
async function attach(d,demo){S.dev=d;S.demo=demo;d.onframe=(b,o)=>{if(S.dev===d)frame(b,o)};await refresh();if(S.dev!==d)return;await d.screen().catch(e=>log('Screen: '+e.message));paint();if(!demo)say((S.info.hardware_name||'Flipper')+' is connected');else say('This is a pretend Flipper. Nothing here is real.');if(!$('#files').hidden)showFiles(S.path)}
function detach(why){const was=S.dev;S.dev=null;S.demo=false;S.cli=false;S.apps=null;S.packs=null;if(was&&was.fail)was.fail(Error('The Flipper was unplugged.'));S.path=null;idle();paint();if(!$('#files').hidden)showFiles(null);if(why)say(why)}
const PAINT=[];
function paint(){const on=!!S.dev,i=S.info;$('#stage').classList.toggle('off',!on);$('#homeOn').hidden=!on;$('#homeOff').hidden=on;
 $('#heroT').textContent=on?(S.demo?'Demo Flipper':i.hardware_name||'Your Flipper'):'Plug in your Flipper';
 $('#heroP').textContent=on?'Click the buttons or use your arrow keys, Enter and Backspace. Hold a button for a long press.':HELP?'Use a USB cable that can carry data. Tacklebox finds it by itself.':'Use a USB cable that can carry data, then press Connect.';
 $('#connect').hidden=on||HELP;$('#demo').hidden=on&&!S.demo;$('#demo').textContent=S.demo?'Leave the demo':'Look around without one';
 const facts=(q,o)=>$(q).replaceChildren(...o.map(([a,b])=>el('div',{},el('dt',{},a),el('dd',{},b))));
 if(on){const c=S.power.charge_level??S.power['charge.level'];facts('#facts',[['Battery',c?c+'%':'Unknown'],['SD card',S.store&&S.store.total?size(S.store.free)+' free':'Not found'],['Firmware',fwName(i)]]);facts('#allInfo',Object.entries({...i,...S.power}))}
 else $('#allInfo').replaceChildren();
 $$('#send,#bk,#rs,#tAlert,#tClock,#tBoot,#tDfu,#fwFile,#shot').forEach(b=>b.disabled=!on);paintFw();paintQ();PAINT.forEach(f=>f())}
$('#demo').onclick=()=>{if(S.demo){detach('Left the demo');if(HELP)ws&&ws.readyState===1&&ws.send('{"t":"scan"}');else autoSerial()}else attach(new Demo,true)};
let ws,link=null,tries=0;
async function handshake(l,retry){const d=new Flipper(l);l.flipper=d;say('Found your Flipper. Connecting…');try{await d.start();tries=0;await attach(d,false)}catch(e){d.fail(e);if(S.dev===d)detach();if(link!==l)return;log('Connect: '+e.message);say(++tries>2?'Your Flipper is not answering. Restart it: hold Left and Back for a few seconds.':'Trying again…');retry()}}
function helper(){ws=new WebSocket(`ws://${location.host}/ws?t=${TB_TOKEN}`);ws.binaryType='arraybuffer';
 ws.onopen=()=>say('Waiting for your Flipper…');
 ws.onmessage=e=>{if(typeof e.data!=='string'){link&&!link.ble&&link.ondata&&link.ondata(new Uint8Array(e.data));return}const m=JSON.parse(e.data);
  if(m.t==='ack')link&&link.ack&&link.ack();
  else if(m.t==='open'){if(S.demo)detach();if(link&&link.ble)link.close();const l=link=new HelperLink(ws);log('USB port '+m.port);handshake(l,()=>setTimeout(()=>ws.readyState===1&&ws.send('{"t":"reset"}'),800))}
  else if(m.t==='phone')phoneMsg(m.m);
  else if(m.t==='closed'){if(link&&!link.ble){link.close();const d=link.flipper;link=null;if(d)d.fail(Error('The Flipper was unplugged.'));if(S.dev&&S.dev===d)detach(S.updating?null:'Flipper unplugged. Waiting for it to come back…')}}
  else if(m.t==='busy')say('Another app is using your Flipper. Close qFlipper or its web page.')
  else if(m.t==='denied')say('This computer blocked access to the Flipper: '+m.why)};
 ws.onclose=()=>{if(link){link.close();link=null}detach();say('Tacklebox stopped. Close this window and open it again.')}}
const FILTER=[{usbVendorId:0x0483,usbProductId:0x5740}];
async function useSerial(port){const l=new SerialLink(port);l.onclose=()=>{if(link!==l)return;link=null;l.close();if(S.dev&&S.dev===l.flipper)detach(S.updating?null:'Flipper unplugged');else l.flipper&&l.flipper.fail(Error('Unplugged'))};
 try{await l.open()}catch(e){say('Another app is using your Flipper. Close qFlipper, then press Connect.');return}link=l;await handshake(l,async()=>{link=null;await l.close();if(tries<3)setTimeout(()=>useSerial(port),800)})}
async function autoSerial(){if(link||!navigator.serial)return;const p=(await navigator.serial.getPorts()).find(p=>{const i=p.getInfo();return i.usbVendorId===0x0483});if(p)useSerial(p)}
$('#connect').onclick=async()=>{if(!navigator.serial)return tell('Open this in Chrome or Edge','This browser cannot talk to USB devices.');tries=0;try{useSerial(await navigator.serial.requestPort({filters:FILTER}))}catch(e){say('No Flipper picked')}};

/* import */
const extOf=n=>n.includes('.')?n.split('.').pop().toLowerCase():'';
const guess=n=>{const c=CATS.find(c=>c.ext.includes(extOf(n)));return c?c.put||c.dir:''};
function addFiles(list){for(const{file,rel}of list){if(/^(\.DS_Store|Thumbs\.db|desktop\.ini)$/i.test(file.name))continue;S.queue.push({file,rel:rel||'',dest:guess(file.name),state:''})}go('import');paintQ()}
function paintQ(){const q=S.queue;$('#sendBox').hidden=!q.length;$('#queue').replaceChildren(...q.slice(0,300).map((f,i)=>{const s=el('select',{'aria-label':'Folder for '+f.file.name,class:f.dest?'':'need',onchange:e=>{const d=e.target.value;f.dest=d;f.state='';paintQ()}},el('option',{value:''},'Choose a folder'),...CATS.map(c=>el('option',{value:c.put||c.dir},c.name)),el('option',{value:'.'},'SD card (main folder)'));s.value=f.dest;
  return el('li',{},el('div',{class:'grow'},(f.rel?f.rel+'/':'')+f.file.name,el('span',{class:'sub'},f.state||size(f.file.size)+(f.dest?'':', where should this go?'))),f.state==='Sent'?null:s,el('button',{class:'quiet','aria-label':'Remove '+f.file.name+' from the list',onclick:()=>{q.splice(i,1);paintQ()}},'Remove'))}),...(q.length>300?[el('li',{},`And ${q.length-300} more`)]:[]));
 const n=q.filter(f=>f.state!=='Sent').length;$('#send').textContent=n?`Send ${n} file${n>1?'s':''} to Flipper`:'All sent';$('#send').disabled=!n||!S.dev}
async function mkdirs(path,made=new Set){let p='/ext';for(const s of path.split('/').filter(Boolean).slice(1)){p+='/'+s;if(!made.has(p)){await S.dev.mkdir(p);made.add(p)}}}
async function freeName(path){if(!await S.dev.exists(path))return path;const d=path.lastIndexOf('.'),s=path.lastIndexOf('/'),a=d>s+1?path.slice(0,d):path,b=d>s+1?path.slice(d):'';for(let i=2;;i++)if(!await S.dev.exists(`${a}_${i}${b}`))return`${a}_${i}${b}`}
$('#pick').onclick=()=>$('#pickF').click();$('#pickF').onchange=e=>{addFiles([...e.target.files].map(file=>({file})));e.target.value=''};
$('#clearQ').onclick=()=>{S.queue=[];paintQ()};
$('#send').onclick=async()=>{const todo=S.queue.filter(f=>f.state!=='Sent');if(todo.some(f=>!f.dest)){const n=$('.need');n&&n.focus();say('Choose a folder for the files marked “Choose a folder”');return}
 const rep=$('#replace').checked;let ok=0,bad=0;await job('Sending files',async p=>{const total=todo.reduce((a,f)=>a+f.file.size,0)||1;let done=0;const made=new Set;
  const st=await S.dev.storage();if(st.total&&total>st.free)throw Error(`Not enough room. These need ${size(total)} and the SD card has ${size(st.free)} free.`);
  for(const f of todo){p.set('Sending '+f.file.name,done/total);try{const dir=[ '/ext',...(f.dest==='.'?[]:[f.dest]),...f.rel.split('/').filter(Boolean).map(cleanName)].join('/');await mkdirs(dir,made);let path=join(dir,cleanName(f.file.name));if(!rep)path=await freeName(path);
    await S.dev.write(path,new Uint8Array(await f.file.arrayBuffer()),n=>p.set('Sending '+f.file.name,(done+n)/total));f.state='Sent';ok++}catch(e){f.state='Not sent. '+e.message;bad++;if(!S.dev)throw e}done+=f.file.size}});
 if(ok||bad)say(`${ok} file${ok===1?'':'s'} sent`+(bad?`, ${bad} not sent`:''))};
async function walkDrop(items){const out=[];const w=async(e,rel)=>{if(e.isFile)out.push({file:await new Promise((a,b)=>e.file(a,b)),rel});else{const r=e.createReader();for(;;){const b=await new Promise((a,c)=>r.readEntries(a,c));if(!b.length)break;for(const x of b)await w(x,(rel?rel+'/':'')+e.name)}}};for(const e of items)if(e)await w(e,'');return out}
let dragN=0;const hot=v=>$('#drop').classList.toggle('over',v);
addEventListener('dragenter',e=>{if(S.busy||dlg.open||![...e.dataTransfer.types].includes('Files'))return;dragN++;go('import');hot(true)});addEventListener('dragleave',()=>{if(--dragN<=0){dragN=0;hot(false)}});addEventListener('dragover',e=>e.preventDefault());
addEventListener('drop',async e=>{e.preventDefault();dragN=0;hot(false);if(S.busy||dlg.open)return;const en=[...e.dataTransfer.items].map(i=>i.webkitGetAsEntry&&i.webkitGetAsEntry());addFiles(await walkDrop(en))});

/* files */
let filesRun=0;
const picked=new Set;
async function showFiles(path){if(path!==S.path)picked.clear();const run=++filesRun,box=$('#filesBody');S.path=path;if(!S.dev){box.replaceChildren(el('p',{},'Plug in your Flipper to see what is on it.'));return}
 if(!path){box.replaceChildren(el('p',{class:'lead'},'Pick what you want to look at.'),el('div',{class:'cats'},...CATS.map(c=>el('button',{onclick:()=>showFiles('/ext/'+c.dir)},c.name,el('span',{class:'sub',style:'display:block'},c.what))),...($('#adv').checked?[el('button',{onclick:()=>showFiles('/ext')},'Everything',el('span',{class:'sub',style:'display:block'},'The whole SD card'))]:[])));return}
 const parts=path.split('/').filter(Boolean),cat=CATS.find(c=>c.dir===parts[1]||c.dir===parts.slice(1,3).join('/'));
 const crumbs=el('div',{class:'row crumbs',style:'margin-bottom:12px'},el('button',{class:'quiet',onclick:()=>showFiles(null)},'All files'));parts.forEach((p,i)=>{if(i===0&&parts.length>1&&!$('#adv').checked)return;crumbs.append('/',el('button',{class:'quiet',onclick:()=>showFiles('/'+parts.slice(0,i+1).join('/'))},i===0?'SD card':i===1&&cat?cat.name:p))});
 const list=el('ul',{class:'list'},el('li',{},'Loading…')),bulk=el('div',{class:'bulk',hidden:true}),paintBulk=()=>{bulk.hidden=!picked.size;bulk.replaceChildren(el('span',{class:'grow'},picked.size+' selected'),el('button',{onclick:()=>saveMany([...picked])},'Save as .zip'),el('button',{onclick:()=>delMany([...picked])},'Delete'),el('button',{onclick:()=>{picked.clear();list.querySelectorAll('input').forEach(i=>i.checked=false);paintBulk()}},'Clear'))};box.replaceChildren(crumbs,el('div',{class:'row',style:'margin-bottom:8px'},el('button',{onclick:()=>go('import')},'Import files'),el('button',{onclick:()=>newFolder(path)},'New folder'),el('button',{onclick:()=>newText(path)},'New text file'),el('input',{type:'search',placeholder:'Find in this folder','aria-label':'Find in this folder',oninput:e=>{const q=e.target.value.toLowerCase();for(const l of list.children)l.hidden=!l.textContent.toLowerCase().includes(q)}})),bulk,list);paintBulk();
 let items;try{items=await S.dev.list(path)}catch(e){if(e.code===7)items=[];else{if(run===filesRun)list.replaceChildren(el('li',{},e.message));return}}
 if(run!==filesRun)return;items=items.filter(i=>$('#adv').checked||!i.name.startsWith('.')).sort((a,b)=>b.dir-a.dir||a.name.localeCompare(b.name,undefined,{numeric:true}));
 list.replaceChildren(...(items.length?items.map(i=>{const full=join(path,i.name);const T=!i.dir&&i.size<2e5&&TEXT.test(i.name);return el('li',{},el('input',{type:'checkbox','aria-label':'Select '+i.name,checked:picked.has(full),onchange:e=>{e.target.checked?picked.add(full):picked.delete(full);paintBulk()}}),el('div',{class:'grow'},i.dir?el('button',{class:'open',onclick:()=>showFiles(full)},i.name+'/'):T?el('button',{class:'open',onclick:()=>edit(full)},i.name):i.name,el('span',{class:'sub'},i.dir?'Folder':size(i.size))),
   /\.ir$/i.test(i.name)?el('button',{class:'quiet','aria-label':'Use remote '+i.name,onclick:()=>useRemote(full)},'Use'):null,/\.fap$/i.test(i.name)?el('button',{class:'quiet','aria-label':'Open '+i.name,onclick:()=>openApp(full,i.name)},'Open'):null,
   i.dir?null:el('button',{class:'quiet','aria-label':'Save '+i.name+' to this computer',onclick:()=>job('Saving '+i.name,async p=>{p.set('Copying from the Flipper');save(new Blob([await S.dev.read(full)]),i.name);say('Saved '+i.name+' to your Downloads')})},'Save'),
   el('button',{class:'quiet','aria-label':'Rename '+i.name,onclick:()=>rename(path,i)},'Rename'),el('button',{class:'quiet','aria-label':'Delete '+i.name,onclick:()=>del(path,i)},'Delete'))}):[el('li',{},'Nothing here yet. Import files to add some.')]))}
const quick=async(fn,done)=>{if(S.busy)return;try{await fn();say(done)}catch(e){say(e.message);tell('That did not work',e.message)}if(!$('#files').hidden)showFiles(S.path)};
async function newFolder(path){const n=await ask({title:'New folder',input:'New folder',yes:'Create folder'});if(n)quick(async()=>{await mkdirs(path);const p=join(path,cleanName(n));if(await S.dev.exists(p))throw new RpcError(6);await S.dev.mkdir(p)},'Folder created')}
async function rename(path,i){const n=await ask({title:'Rename',input:i.name,yes:'Rename'});if(n&&n!==i.name)quick(async()=>{const to=join(path,cleanName(n));if(await S.dev.exists(to))throw new RpcError(6);await S.dev.rename(join(path,i.name),to)},'Renamed to '+n)}
async function del(path,i){const r=await ask({title:`Delete ${i.name}?`,body:[(i.dir?'This deletes the folder and everything in it':'This deletes the file')+' from your Flipper. You cannot undo it.'],yes:'Delete',no:'Keep it'});if(r)quick(()=>S.dev.remove(join(path,i.name),i.dir),'Deleted '+i.name)}

/* backup */
async function makeBackup(p,apps){const files=[];const walk=async d=>{let l;try{l=await S.dev.list(d)}catch(e){if(e.code===7)return;throw e}for(const i of l){const f=join(d,i.name);if(i.dir)await walk(f);else files.push({path:f.slice(5),size:i.size})}};
 for(const c of CATS)if(apps||c.dir!=='apps'){p.set('Looking for files in '+c.name);await walk('/ext/'+c.dir)}
 const total=files.reduce((a,f)=>a+f.size,0)||1;let done=0;for(const f of files){p.set('Copying '+f.path,done/total);f.data=await S.dev.read('/ext/'+f.path);done+=f.size}
 if(!files.length)return 0;save(zipMake(files),`Flipper backup ${cleanName(S.info.hardware_name||'')} ${stamp()}.zip`);say(`Backed up ${files.length} files to your Downloads`);return files.length}
$('#bk').onclick=async()=>{const n=await job('Backing up',p=>makeBackup(p,$('#bkApps').checked));if(n===0)tell('Nothing to back up','There are no saved files on this Flipper yet.');else if(n)tell('Backup saved',`${n} files are in your Downloads folder.`)};
$('#rs').onclick=()=>$('#rsF').click();
$('#rsF').onchange=async e=>{const file=e.target.files[0];e.target.value='';if(!file)return;let add=0,skip=0;const r=await job('Restoring',async p=>{p.set('Reading the backup');let fs=await zipRead(new Uint8Array(await file.arrayBuffer()));
  fs=fs.filter(f=>{const s=f.path.split('/');return CATS.some(c=>f.path.startsWith(c.dir+'/'))&&s.every(x=>x&&x!=='.'&&x!=='..'&&x===cleanName(x))});if(!fs.length)throw Error('There are no Flipper files in that .zip.');
  const made=new Set;for(let i=0;i<fs.length;i++){const f=fs[i],to='/ext/'+f.path;p.set('Restoring '+f.path,i/fs.length);if(await S.dev.exists(to)){skip++;continue}await mkdirs(to.slice(0,to.lastIndexOf('/')),made);await S.dev.write(to,await f.data());add++}return true});
 if(r){say(`Restored ${add} files`);tell('Restore finished',`${add} files added. ${skip} were already there, so they were left alone.`)}};

/* firmware */
const FW={momentum:{name:'Momentum',index:'https://up.momentum-fw.dev/firmware/directory.json',host:'up.momentum-fw.dev'},official:{name:'Official',index:'https://update.flipperzero.one/firmware/directory.json',host:'update.flipperzero.one'}};
const CH={release:'Stable','release-candidate':'Release candidate',development:'Test build'};
let fwLoading=false;
async function loadFw(){if(fwLoading)return;fwLoading=true;await Promise.all(Object.keys(FW).map(async k=>{if(S.fw[k]&&!S.fw[k].err)return;try{const j=await getJSON(FW[k].index),o={};for(const c of j.channels)if(CH[c.id]&&c.versions[0]){const v=c.versions[0],f=v.files.find(f=>f.type==='update_tgz'&&f.target==='f7');if(f&&new URL(f.url).host===FW[k].host&&/^[0-9a-f]{64}$/.test(f.sha256))o[c.id]={version:v.version,date:new Date(v.timestamp*1000),url:f.url,sha:f.sha256}}S.fw[k]=o}catch(e){S.fw[k]={err:true};log(FW[k].name+' version check failed: '+e.message)}}));fwLoading=false;paintFw()}
const day=d=>d.toLocaleDateString(undefined,{year:'numeric',month:'short',day:'numeric'});
function paintFw(){const same=(k,v)=>S.dev&&v&&S.info.firmware_version===v.version&&isMom(S.info)===(k==='momentum');
 $('#fwNow').textContent=S.dev?`Your Flipper runs ${fwName(S.info)}.`:'Plug in your Flipper to see what it runs now.';
 for(const[k,id]of[['momentum','#vM'],['official','#vO']]){const f=S.fw[k],v=f&&f.release,b=$(`[data-fw="${k}:release"]`);$(id).textContent=v?`Version ${v.version}, ${day(v.date)}`:f?'Could not check for the latest version. Check your internet.':'Checking latest version…';b.disabled=!v||!S.dev;b.textContent=same(k,v)?`Reinstall ${FW[k].name}`:`Install ${FW[k].name}`;b.onclick=()=>install(k,'release')}
 const more=[];for(const k in FW)for(const c of['release-candidate','development']){const v=S.fw[k]&&S.fw[k][c];if(v)more.push(el('li',{},el('div',{class:'grow'},`${FW[k].name}: ${CH[c].toLowerCase()} ${v.version}`,el('span',{class:'sub'},day(v.date))),el('button',{disabled:!S.dev,onclick:()=>install(k,c)},'Install')))}$('#fwMore').replaceChildren(...(more.length?more:[el('li',{},'Test builds show here when you are online.')]))}
const hex=b=>[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,'0')).join('');
$('#fwFile').onclick=()=>$('#fwFileF').click();$('#fwFileF').onchange=e=>{const f=e.target.files[0];e.target.value='';if(f)install(null,null,f)};
async function install(src,ch,file,quiet){if(!S.dev||S.busy)return;const v=src&&S.fw[src][ch],label=file?file.name:`${FW[src].name} ${v.version}`;
 const bat=+(S.power.charge_level??100);if(bat<10)return tell('Charge your Flipper first',`The battery is at ${bat}%. Leave it plugged in until it reaches at least 25%, then install.`);
 if(!S.store||!S.store.total)return tell('Put in an SD card','Firmware installs from the SD card, and your Flipper does not see one.');
 if(!S.demo&&S.info.hardware_target&&S.info.hardware_target!=='7')return tell('This is not a Flipper Zero','These firmware files only work on the Flipper Zero.');
 const r=quiet?{check:true}:await ask({title:`Install ${label}?`,body:['It takes about 5 to 10 minutes. Your saved files stay on the SD card.',bat<25?`Battery is at ${bat}%. Keep the cable in the whole time.`:'Keep the cable in the whole time.',...(src==='momentum'?['Momentum is a community project. It can do things the official firmware blocks, so only use it on things you own and follow your local radio rules.']:[]),...(file?['Only install files from a source you trust.']:[])],yes:'Install',check:'Back up my files first'});if(!r)return;
 const ok=await job('Installing '+label,async p=>{const dev=S.dev,name=S.info.hardware_name;if(r.check)await makeBackup(p,false);let tgz;
  if(S.demo){for(const s of['Downloading','Checking the download','Copying to your Flipper','Your Flipper is installing it now'])for(let i=0;i<=10;i++){p.set(s,i/10);await sleep(60)}S.dev.mntm=src==='momentum';S.dev.fw=v?v.version:'custom';await refresh();return'done'}
  if(file)tgz=new Uint8Array(await file.arrayBuffer());else{tgz=await download(v.url,p,'Downloading '+label,v.sha)}
  p.set('Unpacking');let files;try{files=tarRead(await inflate(tgz,'gzip'))}catch(e){throw Error('That firmware file could not be opened.')}
  const man=files.find(f=>/^[^\/]+\/update\.fuf$/.test(f.path));if(!man)throw Error('That is not a Flipper firmware file.');const root=man.path.split('/')[0];if(root!==cleanName(root)||root.startsWith('.'))throw Error('That firmware file has a strange name inside.');
  files=files.filter(f=>f.path.startsWith(root+'/')&&f.path.split('/').length===2&&f.path.split('/')[1]===cleanName(f.path.split('/')[1]));const total=files.reduce((a,f)=>a+f.data.length,0);if(total>S.store.free)throw Error(`The SD card needs ${size(total)} free.`);
  await mkdirs('/ext/update/'+root);let done=0;const put=async f=>{const to='/ext/update/'+f.path,n=f.path.split('/')[1],want=md5(f.data);const has=async()=>{try{return await dev.md5(to)}catch(e){if(e.code===7)return'';throw e}};if(await has()!==want){for(let t=0;;t++){await dev.write(to,f.data,x=>p.set('Copying '+n,(done+x)/total));p.set('Checking '+n,(done+f.data.length)/total);if(await has()===want)break;if(t)throw Error(n+' did not copy correctly. Try again, or try another cable.')}}done+=f.data.length};
  for(const f of files)if(f!==man)await put(f);await put(man); // manifest last, so a half copy can never start
  p.set('Starting the installer');await dev.prepareUpdate('/ext/update/'+root+'/update.fuf');S.updating=true;await dev.reboot(2);
  p.set('Your Flipper is installing it now');p.note('Watch its screen. It restarts by itself, then reconnects here. Do not unplug it.');
  const end=Date.now()+15*60e3;let gone=false;const t0=Date.now();while(Date.now()<end){await sleep(400);if(S.dev!==dev)gone=true;if(!gone&&Date.now()-t0>30000)throw Error('The Flipper did not restart. Open Settings on it, restart it, then try again.');if(gone&&S.dev&&S.info.firmware_version)return'done';if(gone&&!HELP&&!link)await autoSerial()}
  throw Error('Tacklebox lost sight of the Flipper. If its screen looks normal, unplug it and plug it back in.')});
 if(ok){say('Your Flipper now runs '+fwName(S.info));if(!quiet)tell('Firmware installed',`Your Flipper now runs ${fwName(S.info)}.`)}return ok}

/* tools */
$('#shot').onclick=()=>{const c=el('canvas');c.width=lcd.width*8;c.height=lcd.height*8;const x=c.getContext('2d');x.imageSmoothingEnabled=false;x.drawImage(lcd,0,0,c.width,c.height);c.toBlob(b=>{save(b,`Flipper screen ${stamp()}.png`);say('Screenshot saved to your Downloads')})};
$('#tAlert').onclick=()=>quick(()=>S.dev.alert(),'Listen for the beep');
$('#tClock').onclick=()=>quick(()=>S.dev.clock(new Date),'Clock set to '+new Date().toLocaleTimeString());
$('#tBoot').onclick=()=>quick(()=>S.dev.reboot(0),'Restarting your Flipper…');
$('#tDfu').onclick=async()=>{if(await ask({title:'Restart in recovery mode?',body:['The Flipper disconnects from Tacklebox and waits for a repair tool like qFlipper. To leave recovery mode, hold Left and Back until it restarts.'],yes:'Restart in recovery mode'}))quick(()=>S.dev.reboot(1),'In recovery mode')};


import subprocess,os,io,tarfile,hashlib,json,threading,http.server,functools,zipfile,time,random,pathlib
from mock import Mock
from playwright.sync_api import sync_playwright
os.chdir(os.path.dirname(os.path.abspath(__file__)));os.makedirs('srv',exist_ok=True);os.makedirs('out',exist_ok=True)
files={'update.fuf':b'Filetype: Flipper firmware upgrade configuration\n','firmware.dfu':random.randbytes(300_000),'resources.ths':random.randbytes(150_000),'updater.bin':random.randbytes(40_001)}
bio=io.BytesIO();t=tarfile.open(fileobj=bio,mode='w:gz')
d=tarfile.TarInfo('f7-update-mntm-012');d.type=tarfile.DIRTYPE;t.addfile(d)
for n,b in files.items():
  i=tarfile.TarInfo('f7-update-mntm-012/'+n);i.size=len(b);t.addfile(i,io.BytesIO(b))
t.close();tgz=bio.getvalue();open('srv/fw.tgz','wb').write(tgz)
H='http://127.0.0.1:9911';U='https://up.momentum-fw.dev';O='https://update.flipperzero.one';C='https://catalog.flipperzero.one/api/v0'
good=hashlib.sha256(tgz).hexdigest()
def idx(h,ver,ts,sha):return {'channels':[{'id':'release','versions':[{'version':ver,'timestamp':ts,'files':[{'url':h+'/fw.tgz','target':'f7','type':'update_tgz','sha256':sha}]}]}]}
from PIL import Image,ImageDraw
def png(seed,w=10,h=10):
  random.seed(seed);im=Image.new('RGBA',(w,h),(0,0,0,0));d=ImageDraw.Draw(im)
  for _ in range(5 if w<20 else 14):
    x,y=random.randrange(w-3),random.randrange(h-3);d.rectangle([x,y,x+random.randrange(1,w//3+1),y+random.randrange(1,h//3+1)],outline=(0,0,0,255))
  b=io.BytesIO();im.save(b,'PNG');return b.getvalue()
pb=io.BytesIO();t=tarfile.open(fileobj=pb,mode='w:gz')
for n in ['Deep/Anims/a/frame_0.bm','Deep/Icons/x.bmx']:
  i=tarfile.TarInfo(n);i.size=5;t.addfile(i,io.BytesIO(b'12345'))
t.close();pack=pb.getvalue();IR='Filetype: IR signals file\nVersion: 1\n#\nname: Power\ntype: parsed\nname: Vol_up\ntype: parsed\n'
apps=[('Snake','c1','Classic snake with a high score'),('Metronome','c2','Keep time with clicks and buzzes'),('Dice','c1','Roll any dice'),('Stopwatch','c3','Laps and splits'),('QR Codes','c3','Show QR codes on screen'),('Compass','c4','Reads an I2C magnetometer')]
apps=[{'_id':'a%d'%n,'alias':a.lower().replace(' ','_'),'author':'tester','category_id':c,'current_version':{'_id':'v%d'%n,'name':a,'version':'1.%d'%n,'short_description':d,'icon_uri':C+'/application/version/assets/i%d'%n,'screenshots':[C+'/application/version/assets/s%d'%n]*3,'current_build':{'sdk':{'api':'88.2'}}}} for n,(a,c,d) in enumerate(apps)]
FAP=b'\x7fELF'+random.randbytes(9000);seen=[]
class Q(http.server.BaseHTTPRequestHandler):
  def log_message(*a):0
  def do_POST(s):
    b=json.loads(s.rfile.read(int(s.headers['content-length'])));seen.append(('POST',s.path,b));o=[json.loads(json.dumps(a)) for a in apps if a['_id'] in b['applications']]
    for a in o:
      if a['_id']=='a1' and bump:a['current_version']['_id']='v1b'
    s.out(json.dumps(o).encode())
  def out(s,b,c=200):s.send_response(c);s.send_header('content-length',str(len(b)));s.end_headers();s.wfile.write(b)
  def do_GET(s):
    p='https:/'+s.path;seen.append(('GET',p));import urllib.parse as up;q=dict(up.parse_qsl(p.partition('?')[2]));p=p.partition('?')[0]
    J=lambda x:s.out(json.dumps(x).encode())
    if p==U+'/firmware/directory.json':J(idx(U,'mntm-012',1767224159,good))
    elif p==O+'/firmware/directory.json':J(idx(O,'1.5.1',1792055435,'0'*64))
    elif p.endswith('/fw.tgz'):s.out(tgz)
    elif p==C+'/category':J([{'_id':'c%d'%(n+1),'name':x} for n,x in enumerate(['Games','Media','Tools','GPIO'])])
    elif p==C+'/0/application':J([a for a in apps if q.get('category_id') in (None,a['category_id']) and q.get('query','').lower() in a['current_version']['name'].lower()])
    elif p.startswith(C+'/application/version/assets/'):n=p[-2:];s.out(png(n) if n[0]=='i' else png(n,128,64))
    elif '/build/compatible' in p:s.out(FAP) if q=={'target':'f7','api':'88.2'} else s.out(b'{}',404)
    elif p.startswith(C+'/application/'):a=json.loads(json.dumps([a for a in apps if a['_id']==p.split('/')[-1]][0]));a['current_version'].update(description='**Hi** <img src=x onerror=alert(1)> a game',changelog='v1',links={'source_code':{'uri':'https://github.com/x/y'}});J(a)
    elif p==U+'/asset-packs/directory.json':J({'packs':[{'id':'deep','name':'Deep','author':'tester','description':'Ocean','files':[{'url':U+'/p.tar.gz','type':'pack_targz','sha256':hashlib.sha256(pack).hexdigest()}],'preview_urls':[],'stats':{'folders':['Deep']}}]})
    elif p==U+'/p.tar.gz':s.out(pack)
    elif p.endswith('/releases/latest'):J(rel)
    elif p.startswith('https://api.github.com/'):J({'tree':[{'type':'blob','path':x} for x in ['TVs/Samsung/Samsung_QLED.ir','TVs/LG/LG_C1.ir','Fans/Dyson/Dyson_AM07.ir','README.md']]})
    elif p.startswith('https://raw.githubusercontent.com/'):s.out(IR.encode())
    else:s.out(b'no',404)
bump=False;rel={'tag_name':'v3.0.0','html_url':''}
threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1',9911),Q).serve_forever,daemon=True).start()
open('port','w').write('');mk=None
app=subprocess.Popen(['./tb'],env={**os.environ,'TB_PORT':'port','TB_FW':H,'NO_PROXY':'127.0.0.1'},stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True);url=app.stdout.readline().strip()
ok=lambda c,m:print(('PASS ' if c else 'FAIL ')+m)
import urllib.request,urllib.error
def code(u,h={}):
  try:return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(u,headers=h)).status
  except urllib.error.HTTPError as e:return e.code
b=url.split('?')[0];ok(code(b)==403,'no token refused');ok(code(url,{'Host':'evil.test'})==403,'wrong host refused')
ok(code(b+'net?u=https://evil.test/x&t='+url.split('t=')[1])==400,'other internet hosts refused')
with sync_playwright() as p:
  br=p.chromium.launch();pg=br.new_page(viewport={'width':1220,'height':820},accept_downloads=True);errs=[];pg.on('pageerror',lambda e:(errs.append(str(e)),print('PAGEERR',(e.stack or str(e))[:300])))
  import atexit;pg.set_default_timeout(20000)
  _w=pg.wait_for_function
  def wf(*a,**k):
    try:return _w(*a,**k)
    except Exception:print('STATE',pg.evaluate("JSON.stringify({dev:!!S.dev,busy:S.busy,cli:S.cli,link:!!link,ws:ws.readyState,dlg:dlg.open,btn:$('#cliB').disabled+$('#cliB').textContent,st:$('#status').textContent,mode:link&&link.flipper&&link.flipper.mode})"),'mock',mk.stop,open('port').read());print('LOG',pg.evaluate("document.querySelector('#log').textContent.slice(-700)"));raise
  pg.wait_for_function=wf
  pg.goto(url);st=pg.locator('#status');pg.wait_for_function("status=>document.querySelector('#status').textContent.includes('Waiting')");pg.wait_for_timeout(300);pg.screenshot(path='out/1off.png')
  mk=Mock('port');pg.wait_for_function("()=>document.querySelector('#heroT').textContent==='Bloop'",timeout=15000);pg.wait_for_timeout(300);pg.screenshot(path='out/2home.png');ok('77%' in pg.inner_text('#facts'),'info shown')
  px=pg.evaluate("[...document.querySelector('#lcd').getContext('2d').getImageData(30,18,1,1).data]");ok(px[0]==0,'live screen drawn')
  pg.click('[aria-label=Up]');pg.keyboard.press('Backspace');pg.wait_for_timeout(300);ok(mk.keys==[(0,0),(0,2),(0,1),(5,0),(5,2),(5,1)],'keys '+str(mk.keys))
  pg.click('nav [data-go=import]');big=random.randbytes(70_003)
  pg.set_input_files('#pickF',[dict(name='gate.sub',mimeType='x',buffer=b'hello'),dict(name='tv.ir',mimeType='x',buffer=b'new'),dict(name='run me é.txt',mimeType='x',buffer=b''),dict(name='game.fap',mimeType='x',buffer=big)])
  pg.click('#send');ok('Choose a folder' in st.inner_text(),'asks for unknown type');pg.screenshot(path='out/3import.png');pg.select_option('.need','badusb');pg.click('#send');pg.wait_for_function("()=>document.querySelector('#status').textContent.includes('files sent')",timeout=20000)
  f=mk.fs;ok(f.get('/ext/subghz/gate.sub')==b'hello' and f.get('/ext/apps/Tools/game.fap')==big and f.get('/ext/infrared/tv_2.ir')==b'new' and f['/ext/infrared/tv.ir']==b'TV'*3000 and f.get('/ext/badusb/run me e.txt')==b'','imports land right, originals kept')
  pg.click('nav [data-go=files]');pg.screenshot(path='out/4files.png');pg.click('#filesBody .cats button:nth-child(2)');pg.wait_for_selector('text=tv_2.ir')
  with pg.expect_download() as dl:pg.click('[aria-label="Save tv.ir to this computer"]')
  ok(open(dl.value.path(),'rb').read()==b'TV'*3000,'save to computer');pg.wait_for_timeout(200);pg.screenshot(path='out/5list.png')
  pg.click('[aria-label="Rename tv_2.ir"]');pg.fill('dialog input','fan.ir');pg.click('dialog .main');pg.wait_for_selector('text=fan.ir');pg.click('[aria-label="Delete fan.ir"]');pg.click('text=Keep it');ok('/ext/infrared/fan.ir' in f,'delete can be cancelled');pg.click('[aria-label="Delete fan.ir"]');pg.click('dialog .main');pg.wait_for_timeout(500);ok('/ext/infrared/fan.ir' not in f,'rename+delete')
  pg.click('nav [data-go=backup]')
  with pg.expect_download() as dl:pg.click('#bk')
  z=zipfile.ZipFile(dl.value.path());ok(z.testzip() is None and z.read('infrared/tv.ir')==b'TV'*3000 and 'subghz/gate.sub' in z.namelist(),'backup zip valid '+str(z.namelist()));pg.click('text=Got it')
  del f['/ext/subghz/gate.sub'];f['/ext/infrared/tv.ir']=b'edited'
  zo=io.BytesIO();y=zipfile.ZipFile(zo,'w',zipfile.ZIP_DEFLATED);[y.writestr(n,z.read(n)) for n in z.namelist()];y.writestr('subghz/../../x','bad');y.close()
  pg.set_input_files('#rsF',dict(name='b.zip',mimeType='application/zip',buffer=zo.getvalue()));pg.wait_for_selector('text=Restore finished');ok(f['/ext/subghz/gate.sub']==b'hello' and f['/ext/infrared/tv.ir']==b'edited' and not any('..' in k for k in f),'restore adds missing only');pg.click('text=Got it')
  pg.click('nav [data-go=tools]');pg.click('#tAlert');pg.click('#tClock');pg.wait_for_timeout(300);ok(mk.alerts==1 and mk.clock.year>=2026,'ring+clock');pg.screenshot(path='out/6tools.png')
  pg.click('nav [data-go=firmware]');pg.wait_for_selector('text=Version mntm-012');pg.screenshot(path='out/7fw.png')
  pg.click('[data-fw="official:release"]');pg.uncheck('dialog input');pg.click('dialog .main');pg.wait_for_selector('text=download was damaged');ok(mk.updated is None,'bad checksum blocked');pg.click('text=Got it')
  mk.corrupt=1;pg.click('[data-fw="momentum:release"]');pg.wait_for_timeout(200);pg.screenshot(path='out/8ask.png');pg.click('dialog .main');pg.wait_for_timeout(1500);pg.screenshot(path='out/9prog.png')
  pg.wait_for_selector('text=Firmware installed',timeout=60000);ok(mk.updated=='/ext/update/f7-update-mntm-012/update.fuf' and all(f['/ext/update/f7-update-mntm-012/'+n]==v for n,v in files.items()) and mk.corrupt==0,'momentum installed, bad copy re-sent');pg.wait_for_timeout(200);ok('mntm-012' in pg.inner_text('dialog'),pg.inner_text('dialog').replace('\n',' | '));pg.click('text=Got it')
  # ---- 2.0 ----
  route=lambda r:r.fulfill(body=(png(r.request.url[-2:]) if r.request.url[-2]=='i' else png(r.request.url[-2:],128,64)),content_type='image/png')
  pg.route('https://catalog.flipperzero.one/**',route)
  dl0=len(errs);pg.click('nav [data-go=apps]');pg.wait_for_selector('.card >> text=Snake');pg.wait_for_timeout(400);pg.screenshot(path='out/apps.png')
  ok(any('api=88.2' in x[1] for x in seen if 'application' in x[1]),'catalog asks for matching firmware version')
  pg.fill('#aQ','metro');pg.wait_for_function("()=>document.querySelectorAll('.card').length===1&&document.querySelector('.card').textContent.includes('Metronome')");pg.click('.card .main');pg.wait_for_selector('.card >> text=Open')
  ok(f['/ext/apps/Media/metronome.fap']==FAP and 'UID: a1\nVersion UID: v1\nPath: /ext/apps/Media/metronome.fap' in f['/ext/apps_manifests/metronome.fim'].decode() and 'Icon: iVBOR' in f['/ext/apps_manifests/metronome.fim'].decode(),'app installed the official way')
  pg.click('.card .name');pg.wait_for_selector('.long');pg.wait_for_timeout(300);pg.screenshot(path='out/appinfo.png');ok('<img' in pg.inner_text('.long') and pg.locator('.long img').count()==0,'app text cannot run code');pg.click('dialog >> text=Close')
  bump=True;pg.evaluate("S.apps=null;loadMine()");pg.wait_for_selector('#aUp:visible',timeout=3000);pg.click('#aMine');pg.wait_for_selector('text=Update ready');pg.click('#aUp');pg.wait_for_timeout(1200);ok('Version UID: v1b' in f['/ext/apps_manifests/metronome.fim'].decode(),'app update');
  pg.click('[aria-label="Open Metronome"]');pg.wait_for_timeout(400);ok(mk.launched==('/ext/apps/Media/metronome.fap',''),'opens app on Flipper');mk.launched=None
  pg.click('nav [data-go=apps]');pg.click('[aria-label="Remove Metronome"]');pg.click('dialog .main');pg.wait_for_timeout(500);ok('/ext/apps/Media/metronome.fap' not in f and '/ext/apps_manifests/metronome.fim' not in f and '/ext/apps/Tools/game.fap' in f,'app removed, others kept')
  pg.click('nav [data-go=themes]');pg.wait_for_selector('.card >> text=Ocean');ok(not pg.is_visible('#tNote'),'no theme warning on Momentum');pg.click('#tGrid .main');pg.wait_for_selector('text=To turn it on');ok(f['/ext/asset_packs/Deep/Anims/a/frame_0.bm']==b'12345' and '/ext/.tmp/tacklebox/deep.tar.gz' not in f,'theme installed');pg.click('text=Got it');pg.wait_for_selector('#tGrid >> text=Remove')
  pg.click('nav [data-go=remotes]');pg.wait_for_selector('text=Samsung QLED');pg.fill('#rQ','lg');pg.wait_for_timeout(100);ok(pg.locator('#rList li').count()==1,'remote search');pg.screenshot(path='out/remotes.png');pg.click('#rList >> text=Add');pg.wait_for_timeout(500);ok(f.get('/ext/infrared/LG_C1.ir')==IR.encode(),'remote added')
  pg.click('nav [data-go=files]');pg.evaluate('showFiles(null)');pg.click('#filesBody .cats button:nth-child(2)');pg.click('[aria-label="Use remote LG_C1.ir"]');pg.click('dialog >> text=Vol up');pg.wait_for_timeout(500);ok(mk.launched==('Infrared','RPC') and mk.loaded=='/ext/infrared/LG_C1.ir' and mk.pressed==['Vol_up','^'],'remote control from computer');pg.click('text=Done');pg.wait_for_timeout(300);ok(mk.launched is None,'remote closes')
  pg.click('.open >> text=LG_C1.ir');pg.wait_for_selector('dialog textarea');pg.fill('dialog textarea',IR+'name: Mute\n');pg.screenshot(path='out/edit.png');pg.click('dialog >> text=Save to Flipper');pg.wait_for_timeout(400);ok(f['/ext/infrared/LG_C1.ir'].endswith(b'Mute\n'),'edit text file')
  pg.check('[aria-label="Select LG_C1.ir"]');pg.check('[aria-label="Select tv.ir"]')
  with pg.expect_download() as dl:pg.click('text=Save as .zip')
  ok(sorted(zipfile.ZipFile(dl.value.path()).namelist())==['LG_C1.ir','tv.ir'],'save many');pg.wait_for_timeout(200);pg.screenshot(path='out/files2.png');pg.uncheck('[aria-label="Select tv.ir"]');pg.click('.bulk >> text=Delete');pg.click('dialog .main');pg.wait_for_timeout(500);ok('/ext/infrared/LG_C1.ir' not in f and '/ext/infrared/tv.ir' in f,'delete only the selected')
  pg.click('nav [data-go=studio]');pg.click('#pText');pg.fill('dialog input','GG');pg.click('dialog .main');pg.click('#pLive');pg.wait_for_timeout(400);v=bytes(mk.vd);ok(any(v),'drawing shown on Flipper');ok([mk.vd[i>>3]>>(i&7)&1 for i in range(8192)]==pg.evaluate('[...P.bits]'),'first picture matches pixel for pixel');r=pg.locator('#paint').bounding_box();pg.mouse.move(r['x']+20,r['y']+20);pg.mouse.down();pg.mouse.move(r['x']+200,r['y']+30,steps=5);pg.mouse.up();pg.wait_for_timeout(500);ok(mk.vd!=v,'live drawing follows');ok([mk.vd[i>>3]>>(i&7)&1 for i in range(8192)]==pg.evaluate('[...P.bits]'),'live drawing matches pixel for pixel');pg.set_input_files('#pImgF',dict(name='a.png',mimeType='image/png',buffer=png('zz',300,200)));pg.wait_for_timeout(300);pg.click('#pUndo');pg.screenshot(path='out/studio.png');pg.click('#pLive');pg.wait_for_timeout(300);ok(mk.vd is None,'screen returns to normal')
  pg.click('#studio .tabs >> text=Tunes');pg.click('#nSend');pg.click('dialog .main');pg.wait_for_timeout(500);ok(b'Filetype: Flipper Music Format\nVersion: 0\nBPM: 120\nDuration: 8\nOctave: 5\nNotes: C, E, G' in f.get('/ext/apps_data/music_player/Tide song.fmf',b''),'tune sent')
  pg.fill('#nNotes','C, H');pg.click('#nPlay');ok('not a note' in pg.inner_text('dialog'),'bad notes explained');pg.click('text=Got it')
  pg.click('nav [data-go=home]');pg.click('#rec');pg.wait_for_timeout(900)
  with pg.expect_download() as dl:pg.click('#rec')
  ok(os.path.getsize(dl.value.path())>500,'screen recording')
  pg.check('#adv');pg.click('nav [data-go=tools]');pg.click('#duB');pg.wait_for_selector('.du');pg.click('#cliB');pg.wait_for_timeout(600);pg.fill('#cliI','help');pg.press('#cliI','Enter');pg.wait_for_function("()=>document.querySelector('#term').textContent.includes('pong help')");pg.screenshot(path='out/tools2.png',full_page=False);ok('help' in mk.typed,'command line');mk.down=1;pg.click('#cliB');mk.stop=True;pg.wait_for_function("()=>S.dev&&!S.cli",timeout=15000);ok(True,'back from command line')
  pg.click('#looks >> text=Violet');pg.keyboard.press('Control+k');pg.keyboard.type('firm');pg.wait_for_timeout(100);pg.keyboard.press('Enter');pg.wait_for_timeout(300);ok(pg.is_visible('#firmware'),'quick search');pg.screenshot(path='out/violet.png');pg.evaluate("look('Orange')")
  # ---- 2.1 ----
  import sys;sys.path.insert(0,'../theme')
  mk.fw='1.5.1';mk.fork='Official';mk.updated=None;mk.down=1;mk.stop=True;pg.click('nav [data-go=home]');pg.wait_for_function("()=>!S.dev");pg.wait_for_function("()=>S.dev&&!isMom(S.info)",timeout=15000);f['/ext/asset_packs/OldPack']=None
  pg.wait_for_timeout(300);ok(pg.is_visible('#tbHome'),'theme banner on the home page');pg.screenshot(path='out/21home.png')
  mk.boots.clear();pg.click('#tbHome .tbGo');pg.wait_for_timeout(200);pg.screenshot(path='out/21ask.png');ok('Installs Momentum' in pg.inner_text('dialog'),'explains the steps');pg.click('dialog .main');pg.wait_for_selector('text=Welcome to the deep',timeout=60000)
  import build_theme as BT
  same=all(f.get('/ext/asset_packs/'+k)==v for k,v in BT.PACK.items());ok(mk.updated and mk.boots==[2,0] and same,'one button: Momentum, theme, restart '+str(mk.boots)+' '+str(len(BT.PACK))+' files')
  st0=f['/int/.momentum_settings.txt'].decode();ok('asset_pack: Tacklebox\n' in st0 and 'anim_speed: 100' in st0 and st0.count('asset_pack')==1,'theme turned on, other settings kept');ok('/ext/apps/Media/metronome.fap' in f,'starter apps added');pg.click('text=Got it');pg.wait_for_timeout(300);ok(not pg.is_visible('#tbHome'),'banner goes away when on')
  pg.click('nav [data-go=themes]');pg.wait_for_selector('#tbOff:visible');pg.wait_for_timeout(1500);pg.screenshot(path='out/21themes.png')
  pg.click('[aria-label="Turn on Deep"]');pg.wait_for_function("()=>S.pack==='Deep'&&!S.busy",timeout=20000);ok('asset_pack: Deep' in f['/int/.momentum_settings.txt'].decode(),'turn on other themes');pg.wait_for_selector('text=On now')
  pg.click('nav [data-go=studio]');pg.click('#studio .tabs >> text=GIF');ims=[]
  for z in range(12):
    im=Image.new('RGB',(160,120),'white');ImageDraw.Draw(im).ellipse([10+z*8,30,60+z*8,80],fill='black');ims.append(im)
  gb=io.BytesIO();ims[0].save(gb,'GIF',save_all=True,append_images=ims[1:],duration=100,loop=0)
  pg.set_input_files('#gFile',dict(name='ball.gif',mimeType='image/gif',buffer=gb.getvalue()));pg.wait_for_selector('#gTools:visible');pg.wait_for_timeout(400);n=pg.evaluate('G.frames.length');ok(n==12 and pg.evaluate('G.fps')==10,'GIF read: %d frames'%n);pg.screenshot(path='out/21gif.png')
  pg.click('#gPlay');pg.wait_for_timeout(700);a=bytes(mk.vd);pg.wait_for_timeout(350);ok(a!=bytes(mk.vd),'GIF plays on the Flipper');pg.click('#gPlay');pg.wait_for_timeout(500);ok(mk.vd is None,'GIF stops')
  pg.click('#gHome');pg.click('dialog .main');pg.wait_for_selector('text=It is on your home screen',timeout=20000);D='/ext/asset_packs/My Animations/Anims';ok('Name: ball\n' in f[D+'/manifest.txt'].decode() and len(f[D+'/ball/frame_11.bm'])==1025 and 'Frames order: 0 1 2 3 4 5 6 7 8 9 10 11\n' in f[D+'/ball/meta.txt'].decode() and 'asset_pack: My Animations' in f['/int/.momentum_settings.txt'].decode(),'GIF becomes home screen');pg.click('text=Got it')
  pg.click('nav [data-go=themes]');pg.click('#tGrid >> text=Turn on');pg.wait_for_function("()=>S.pack==='Deep'&&!S.busy",timeout=20000)
  f['/ext/nfc/a']=None;f['/ext/nfc/a/one.nfc']=b'111';f['/ext/nfc/two.nfc']=b'22';pg.evaluate("S.path=null");pg.click('nav [data-go=files]');pg.click('#filesBody .cats button:nth-child(3)');pg.click('[aria-label="Delete a"]');pg.click('dialog .main');pg.wait_for_selector('#undo:visible');ok('/ext/nfc/a/one.nfc' not in f,'folder deleted');pg.click('#undo');pg.wait_for_timeout(700);ok(f.get('/ext/nfc/a/one.nfc')==b'111','undo puts it back')
  pg.click('[aria-label="Delete two.nfc"]');pg.click('dialog .main');pg.wait_for_selector('#undo:visible');pg.evaluate('showFiles(null)');pg.click('text=Recently deleted');pg.wait_for_selector('dialog >> text=two.nfc');pg.click('dialog >> text=Put back >> nth=0');pg.wait_for_timeout(600);ok(f.get('/ext/nfc/two.nfc')==b'22','recently deleted list')
  pg.click('nav [data-go=apps]');pg.click('#aAll');pg.fill('#aQ','');pg.wait_for_selector('#packs:visible');pg.wait_for_timeout(500);pg.screenshot(path='out/21apps.png')
  # ---- 3.0 ----
  import ndef,base64
  B=lambda a,c:f'type: parsed\nprotocol: NEC\naddress: {a} 00 00 00\ncommand: {c} 00 00 00\n'
  rem=lambda l:('Filetype: IR signals file\nVersion: 1\n'+''.join(f'#\nname: {n}\n{b}' for n,b in l)).encode()
  f['/ext/infrared/Bed_TV.ir']=rem([('Power',B('01','10')),('Vol_up',B('01','11'))]);f['/ext/infrared/Bar.ir']=rem([('Power',B('02','20')),('Vol_up',B('02','21'))]);f['/ext/infrared/assets']=None
  f['/ext/infrared/assets/tv.ir']=rem([('Power',B('%02d'%k,'01')) if z==0 else ('Mute',B('%02d'%k,'02')) for k in range(10,70) for z in (0,1)]).replace(b'IR signals',b'IR library')
  pg.evaluate("S.irs=null");pg.click('nav [data-go=control]');pg.click('#control .tabs >> text=Remote builder');pg.select_option('#bSrc select','/ext/infrared/Bed_TV.ir');pg.click('#bSrc >> text=+ Power');pg.select_option('#bSrc select','/ext/infrared/Bar.ir');pg.click('#bSrc >> text=+ Vol up');pg.fill('#bName','Movie');pg.press('#bName','Enter');pg.click('#bKeys >> text=Power');pg.wait_for_timeout(1500);ok(mk.sent[-1]==B('01','10').strip(),'builder button sends the right code');pg.wait_for_timeout(200);pg.screenshot(path='out/3build.png');pg.click('#bSave');pg.wait_for_timeout(600);ok(f.get('/ext/infrared/Movie.ir')==rem([('Power',B('01','10')),('Vol_up',B('02','21'))]),'mixed remote saved')
  pg.click('#control .tabs >> text=Macros');pg.click('#mNew');pg.select_option('dialog select','/ext/infrared/Bed_TV.ir');pg.click('dialog >> text=+ Power');pg.click('dialog >> text=+ Wait');pg.fill('dialog input[type=number]','0.3');pg.select_option('dialog select','/ext/infrared/Bar.ir');pg.click('dialog >> text=+ Power');pg.click('dialog >> text=+ Vol up');pg.screenshot(path='out/3macro.png');pg.click('text=Save macro');mk.sent.clear();pg.click('[aria-label="Run Movie night"]');pg.wait_for_function("()=>document.querySelector('#status').textContent.includes('is done')",timeout=9000);ok(mk.sent==[B('01','10').strip(),B('02','20').strip(),B('02','21').strip()],'macro mixes remotes in order')
  pg.click('#control .tabs >> text=Remote finder');mk.sent.clear();pg.click('#fGo');pg.wait_for_timeout(4200);pg.click('#fHit');n=len(mk.sent);pg.wait_for_timeout(1500);ok(3<=n<=5 and len(mk.sent)<=n+1,'finder steps through codes and stops (%d)'%n);pg.screenshot(path='out/3find.png');pg.click('#fPick >> text=Keep this one >> nth=0');pg.click('dialog .main');pg.wait_for_timeout(600);t=f['/ext/infrared/TV.ir'].decode();ok(t.count('name:')==2 and 'Mute' in t,'finder saves the matching remote')
  pg.click('#control .tabs >> text=Phone');pg.click('#phGo');pg.wait_for_selector('#phBox:visible, dialog[open]');pu=pg.inner_text('#phUrl');print('phone link',pu.split('?')[0])
  if pu:
    ok(code(pu.replace('k=','k=0'))==403 and code(pu,{'Host':'evil.test'})==403,'phone link needs its key');ph=br.new_page(viewport={'width':390,'height':800});ph.on('pageerror',lambda e:errs.append('phone '+str(e)));ph.goto(pu);ph.wait_for_selector('text=Bloop is connected');mk.keys.clear();ph.dispatch_event('[data-k="1"]','pointerdown');ph.dispatch_event('[data-k="1"]','pointerup');mk.sent.clear();ph.click('#m >> text=Movie night');ph.wait_for_timeout(3500);ok((1,2) in mk.keys and len(mk.sent)==3,'phone presses buttons and runs macros '+str(mk.keys[:6])+str(len(mk.sent))+pg.inner_text('#status'));ok(ph.evaluate("[...x.getImageData(0,0,128,64).data].some((v,i)=>i%4===0&&v===0)"),'phone shows the screen');ph.screenshot(path='out/3phone.png');pg.screenshot(path='out/3ph.png');pg.click('#phGo');ph.wait_for_timeout(600);ok('Not connected' in ph.inner_text('#s'),'phone access ends when turned off');ph.close()
  pg.click('nav [data-go=studio]')
  def tag(kind,vals,chip='NTAG215'):
    pg.click('#studio .tabs >> text=NFC tags');pg.select_option('#tagKind',kind);pg.select_option('#tagChip',chip)
    for k,v in vals.items():pg.fill(f'#tagF [data-f={k}]',v)
    had=set(f);pg.click('#tagSave');pg.click('dialog .main');pg.wait_for_selector('text=is ready');pg.click('text=Got it');t=f[[k for k in f if k not in had][0]].decode();pages=[bytes.fromhex(l.split(': ')[1]) for l in t.split('\n') if l.startswith('Page ')];u=bytes.fromhex(t.split('UID: ')[1].split('\n')[0]);assert pages[0][3]==0x88^u[0]^u[1]^u[2] and pages[2][0]==u[3]^u[4]^u[5]^u[6] and len(pages)=={'NTAG213':45,'NTAG215':135,'NTAG216':231}[chip]
    d=b''.join(pages[4:]);assert d[0]==3;L=d[1];o=2
    if L==255:L=d[2]<<8|d[3];o=4
    assert d[o+L]==0xfe;return list(ndef.message_decoder(d[o:o+L]))[0]
  r=tag('link',{'url':'www.example.com/hi'});ok(r.iri=='https://www.example.com/hi','link tag reads back')
  r=tag('text',{'text':'Hé '*100},'NTAG216');ok(r.text=='Hé '*100,'long text tag reads back')
  r=tag('contact',{'first':'Ada','last':'L','tel':'555'});ok(r.type=='text/vcard' and b'FN:Ada L' in r.data,'contact tag reads back')
  r=tag('wifi',{'ssid':'Home','pass':'secret pass'});w=bytes(r.data) if hasattr(r,'data') else r._encode_payload();ok('wsc' in r.type and b'Home' in w and b'secret pass' in w,'Wi-Fi tag reads back');pg.screenshot(path='out/3tag.png')
  ok('secret pass' not in pg.evaluate("document.querySelector('#log').textContent+JSON.stringify(localStorage)"),'Wi-Fi password is not logged or stored')
  pg.click('#studio .tabs >> text=Scripts');pg.click('#sAdd >> text=+ Press keys');pg.screenshot(path='out/3script.png');pg.click('#sSave');pg.click('dialog .main');pg.wait_for_timeout(500);t=f['/ext/badusb/My script.txt'].decode();ok('GUI r\nDELAY 600\nSTRING notepad\nDELAY 300\nENTER' in t and 'STRING Hello from my Flipper!' in t and t.endswith('ENTER\n'),'script written')
  pg.click('#studio .tabs >> text=PC stats');pg.wait_for_timeout(1200);pg.click('#pcGo');pg.wait_for_timeout(1500);ok(mk.vd and any(mk.vd),'PC stats on the Flipper');pg.screenshot(path='out/3pc.png');pg.click('#pcGo');pg.wait_for_timeout(700);ok(mk.vd is None,'PC stats stop');s=json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(b+'stats?t='+url.split('t=')[1]).read());ok(0<=s['cpu']<=100 and 0<s['ram']<100,'stats '+str(s))
  pg.click('#studio .tabs >> text=Theme maker');pg.click('#tmFish');pg.wait_for_selector('#tmStrip button');pg.wait_for_timeout(500);ok(pg.evaluate("TM.p.scenes.length===6&&Object.keys(TM.p.icons).length===11&&TM.p.scenes[0].frames.every((q,i)=>true)"),'anglerfish theme opens for editing');same=pg.evaluate("(async()=>{const s=await scene('TB_Kraken'),q=TM.p.scenes.find(s=>s.name==='TB_Kraken');return q.frames.every((fr,i)=>b2x(fr).every((v,j)=>v===s.f[i][j]))})()");ok(same,'compressed frames decode exactly')
  pg.click('#tmDup');r=pg.locator('#paint').bounding_box();pg.mouse.click(r['x']+4,r['y']+4);pg.wait_for_timeout(300);pg.screenshot(path='out/3theme.png');nf=pg.evaluate("TM.p.scenes[0].frames.length");pg.fill('#tmName','Mine');pg.press('#tmName','Enter')
  with pg.expect_download() as dl:pg.click('#tmShare')
  tt=tarfile.open(dl.value.path());N=tt.getnames();ok('Mine/Anims/TB_Cruise/frame_%d.bm'%(nf-1) in N and 'Mine/Icons/MainMenu/BadUsb_14/meta' in N and 'Mine/Anims' in N,'theme file is valid');pg.click('#tmPut');pg.wait_for_selector('text=Your theme is on!',timeout=30000);ok('/ext/asset_packs/Mine/Anims/manifest.txt' in f and 'asset_pack: Mine' in f['/int/.momentum_settings.txt'].decode(),'own theme on the Flipper');pg.click('text=Got it')
  pg.set_input_files('#tmFileF',dl.value.path());pg.wait_for_timeout(900);ok(pg.evaluate("TM.p.name==='Mine'&&TM.p.scenes[0].frames.length===%d"%nf),'shared theme opens again')
  rel={'tag_name':'v3.1.0','html_url':'https://github.com/Th3Monke/TackleBox/releases/tag/v3.1.0'};pg.evaluate("checkUpdate()");pg.wait_for_selector('#upd:visible');ok('3.1.0' in pg.inner_text('#upd'),'new version notice');pg.click('#updX')
  pg.click('nav [data-go=gear]');pg.wait_for_timeout(200);pg.screenshot(path='out/3gear.png');ok(pg.locator('#gList .card').count()==10 and pg.evaluate("[...document.querySelectorAll('#gList a')].every(a=>a.href.startsWith('https://'))"),'gear page')
  pg.evaluate("keep(bKey(),demoBat().map(q=>q));paintBat()");pg.click('nav [data-go=tools]');pg.wait_for_selector('.chart');c=pg.locator('.chart svg').bounding_box();pg.mouse.move(c['x']+c['width']/2,c['y']+60);pg.wait_for_timeout(200);pg.screenshot(path='out/3bat.png');ok(pg.is_visible('.tipb'),'battery chart')
  # ---- Bluetooth ----
  bp=br.new_page(viewport={'width':1220,'height':820});bp.on('pageerror',lambda e:errs.append('ble '+str(e)));b2=Mock.__new__(Mock);b2.pf='port2';b2.fs=dict(f);b2.fw='mntm-012';b2.fork='Momentum';b2.keys=[];b2.clock=None;b2.alerts=0;b2.updated=None;b2.corrupt=0;b2.sessions=0;b2.vd=None;b2.pressed=[];b2.launched=None;b2.loaded=None;b2.typed=[];b2.boots=[];b2.sent=[]
  sk=b2.ble();sk.setblocking(False)
  def bio2(x):
    if x:sk.setblocking(True);sk.sendall(base64.b64decode(x));sk.setblocking(False);time.sleep(.004)
    try:return base64.b64encode(sk.recv(486)).decode()
    except BlockingIOError:return ''
  bp.expose_function('bleIO',bio2)
  bp.add_init_script("""(()=>{const BUF=1024;let ready=BUF,over=false;const T=()=>new EventTarget();const mk=()=>Object.assign(T(),{async startNotifications(){return this}});const tx=mk(),rx=mk(),fl=mk();const fire=(c,b)=>{c.value=new DataView(b.buffer,b.byteOffset,b.byteLength);c.dispatchEvent(new Event('characteristicvaluechanged'))};const cr=()=>{const b=new Uint8Array(4);new DataView(b.buffer).setUint32(0,BUF);return b};fl.readValue=async()=>new DataView(cr().buffer);
   const e64=b=>btoa(String.fromCharCode(...b)),d64=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));const got=async s=>{if(s)fire(tx,d64(s))};rx.writeValueWithResponse=async b=>{if(b.length>ready||b.length>244)over=true;ready-=b.length;await got(await bleIO(e64(b)));if(ready===0)setTimeout(()=>{ready=BUF;fire(fl,cr())},3)};setInterval(async()=>{for(let i=0;i<12;i++){const s=await bleIO('');if(!s)break;await got(s)}},25);window.__over=()=>over;
   const dev=Object.assign(T(),{name:'Flipper Bloop',gatt:{async connect(){return{async getPrimaryService(){return{async getCharacteristic(u){return u.includes('61fe')?tx:u.includes('62fe')?rx:fl}}}}},disconnect(){dev.dispatchEvent(new Event('gattserverdisconnected'))}}});Object.defineProperty(navigator,'bluetooth',{value:{requestDevice:async()=>dev}})})()""")
  bp.goto('file://'+str(pathlib.Path('../go/index.html').resolve()));bp.click('#btGo');bp.wait_for_function("()=>S.dev&&document.querySelector('#heroT').textContent==='Bloop'",timeout=20000);ok('over Bluetooth' in bp.inner_text('#status'),'connects over Bluetooth')
  bp.set_input_files('#pickF',[dict(name='wire.sub',mimeType='x',buffer=big[:9001])]);bp.click('#send');bp.wait_for_function("()=>document.querySelector('#status').textContent.includes('1 file sent')",timeout=20000);ok(b2.fs.get('/ext/subghz/wire.sub')==big[:9001] and not bp.evaluate('__over()'),'sends files wirelessly without overflowing the Flipper');bp.evaluate("tackleMode()");bp.wait_for_selector('text=Use the cable');ok(True,'risky steps ask for the cable');bp.click('text=Got it');bp.click('nav [data-go=home]');bp.screenshot(path='out/3ble.png');bp.click('#btOff');bp.wait_for_function("()=>!S.dev");ok(True,'Bluetooth disconnects');bp.close()
  mk.down=1;mk.stop=True;pg.click('nav [data-go=home]');pg.wait_for_selector('text=Plug in your Flipper');pg.wait_for_function("()=>document.querySelector('#heroT').textContent==='Bloop'",timeout=15000);ok(True,'unplug + replug')
  pg.reload();pg.wait_for_timeout(1500);print('after reload:',pg.inner_text('#heroT'),'|',st.inner_text())
  ok(not errs,'no script errors '+str(errs))
  pg.set_viewport_size({'width':420,'height':800});pg.screenshot(path='out/m.png');pg.close()
  # standalone demo
  g=br.new_page(viewport={'width':1120,'height':820});g.on('pageerror',lambda e:errs.append(str(e)));g.goto('file://'+str(pathlib.Path('../go/index.html').resolve()));g.click('#demo');g.wait_for_timeout(500);g.click('[aria-label=Down]');g.wait_for_timeout(200);g.screenshot(path='out/demo.png');ok(not errs,'demo ok '+str(errs));br.close()
time.sleep(7);ok(app.poll() is not None,'helper quits after window closes');app.kill()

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
    elif p.startswith('https://api.github.com/'):J({'tree':[{'type':'blob','path':x} for x in ['TVs/Samsung/Samsung_QLED.ir','TVs/LG/LG_C1.ir','Fans/Dyson/Dyson_AM07.ir','README.md']]})
    elif p.startswith('https://raw.githubusercontent.com/'):s.out(IR.encode())
    else:s.out(b'no',404)
bump=False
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
  br=p.chromium.launch();pg=br.new_page(viewport={'width':1220,'height':820},accept_downloads=True);errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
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
  pg.click('.open >> text=LG_C1.ir');pg.wait_for_selector('dialog textarea');pg.fill('dialog textarea',IR+'name: Mute\n');pg.screenshot(path='out/edit.png');pg.click('text=Save to Flipper');pg.wait_for_timeout(400);ok(f['/ext/infrared/LG_C1.ir'].endswith(b'Mute\n'),'edit text file')
  pg.check('[aria-label="Select LG_C1.ir"]');pg.check('[aria-label="Select tv.ir"]')
  with pg.expect_download() as dl:pg.click('text=Save as .zip')
  ok(sorted(zipfile.ZipFile(dl.value.path()).namelist())==['LG_C1.ir','tv.ir'],'save many');pg.wait_for_timeout(200);pg.screenshot(path='out/files2.png');pg.uncheck('[aria-label="Select tv.ir"]');pg.click('.bulk >> text=Delete');pg.click('dialog .main');pg.wait_for_timeout(500);ok('/ext/infrared/LG_C1.ir' not in f and '/ext/infrared/tv.ir' in f,'delete only the selected')
  pg.click('nav [data-go=studio]');pg.click('#pText');pg.fill('dialog input','GG');pg.click('dialog .main');pg.click('#pLive');pg.wait_for_timeout(400);v=bytes(mk.vd);ok(any(v),'drawing shown on Flipper');ok([mk.vd[i>>3]>>(i&7)&1 for i in range(8192)]==pg.evaluate('[...P.bits]'),'first picture matches pixel for pixel');r=pg.locator('#paint').bounding_box();pg.mouse.move(r['x']+20,r['y']+20);pg.mouse.down();pg.mouse.move(r['x']+200,r['y']+30,steps=5);pg.mouse.up();pg.wait_for_timeout(500);ok(mk.vd!=v,'live drawing follows');ok([mk.vd[i>>3]>>(i&7)&1 for i in range(8192)]==pg.evaluate('[...P.bits]'),'live drawing matches pixel for pixel');pg.set_input_files('#pImgF',dict(name='a.png',mimeType='image/png',buffer=png('zz',300,200)));pg.wait_for_timeout(300);pg.click('#pUndo');pg.screenshot(path='out/studio.png');pg.click('#pLive');pg.wait_for_timeout(300);ok(mk.vd is None,'screen returns to normal')
  pg.click('#nSend');pg.click('dialog .main');pg.wait_for_timeout(500);ok(b'Filetype: Flipper Music Format\nVersion: 0\nBPM: 120\nDuration: 8\nOctave: 5\nNotes: C, E, G' in f.get('/ext/apps_data/music_player/Tide song.fmf',b''),'tune sent')
  pg.fill('#nNotes','C, H');pg.click('#nPlay');ok('not a note' in pg.inner_text('dialog'),'bad notes explained');pg.click('text=Got it')
  pg.click('nav [data-go=home]');pg.click('#rec');pg.wait_for_timeout(900)
  with pg.expect_download() as dl:pg.click('#rec')
  ok(os.path.getsize(dl.value.path())>500,'screen recording')
  pg.check('#adv');pg.click('nav [data-go=tools]');pg.click('#duB');pg.wait_for_selector('.du');pg.click('#cliB');pg.wait_for_timeout(600);pg.fill('#cliI','help');pg.press('#cliI','Enter');pg.wait_for_function("()=>document.querySelector('#term').textContent.includes('pong help')");pg.screenshot(path='out/tools2.png',full_page=False);ok('help' in mk.typed,'command line');mk.stop=True;mk.down=1;pg.click('#cliB');pg.wait_for_function("()=>S.dev&&!S.cli",timeout=15000);ok(True,'back from command line')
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
  pg.click('nav [data-go=studio]');ims=[]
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
  mk.down=1;mk.stop=True;pg.click('nav [data-go=home]');pg.wait_for_selector('text=Plug in your Flipper');pg.wait_for_function("()=>document.querySelector('#heroT').textContent==='Bloop'",timeout=15000);ok(True,'unplug + replug')
  pg.reload();pg.wait_for_timeout(1500);print('after reload:',pg.inner_text('#heroT'),'|',st.inner_text())
  ok(not errs,'no script errors '+str(errs))
  pg.set_viewport_size({'width':420,'height':800});pg.screenshot(path='out/m.png');pg.close()
  # standalone demo
  g=br.new_page(viewport={'width':1120,'height':820});g.on('pageerror',lambda e:errs.append(str(e)));g.goto('file://'+str(pathlib.Path('../go/index.html').resolve()));g.click('#demo');g.wait_for_timeout(500);g.click('[aria-label=Down]');g.wait_for_timeout(200);g.screenshot(path='out/demo.png');ok(not errs,'demo ok '+str(errs));br.close()
time.sleep(7);ok(app.poll() is not None,'helper quits after window closes');app.kill()

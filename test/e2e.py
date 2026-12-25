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
H='http://127.0.0.1:9911'
def idx(sha):return json.dumps({'channels':[{'id':'release','versions':[{'version':'mntm-012','timestamp':1767224159,'files':[{'url':H+'/fw.tgz','target':'f7','type':'update_tgz','sha256':sha}]}]}]})
good=hashlib.sha256(tgz).hexdigest();open('srv/momentum.json','w').write(idx(good));open('srv/official.json','w').write(idx('0'*64).replace('mntm-012','1.5.1'))
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(*a):0
threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1',9911),functools.partial(Q,directory='srv')).serve_forever,daemon=True).start()
open('port','w').write('');mk=None
app=subprocess.Popen(['./tb'],env={**os.environ,'TB_PORT':'port','TB_FW':H,'NO_PROXY':'127.0.0.1'},stdout=subprocess.PIPE,text=True);url=app.stdout.readline().strip()
ok=lambda c,m:print(('PASS ' if c else 'FAIL ')+m)
import urllib.request,urllib.error
def code(u,h={}):
  try:return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(u,headers=h)).status
  except urllib.error.HTTPError as e:return e.code
b=url.split('?')[0];ok(code(b)==403,'no token refused');ok(code(url,{'Host':'evil.test'})==403,'wrong host refused')
ok(code(b+'fw/get?src=momentum&u=http://evil.test/x&t='+url.split('t=')[1])==400,'foreign firmware host refused')
with sync_playwright() as p:
  br=p.chromium.launch();pg=br.new_page(viewport={'width':1120,'height':820},accept_downloads=True);errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  pg.goto(url);st=pg.locator('#status');pg.wait_for_function("status=>document.querySelector('#status').textContent.includes('Waiting')");pg.wait_for_timeout(300);pg.screenshot(path='out/1off.png')
  mk=Mock('port');pg.wait_for_function("()=>document.querySelector('#heroT').textContent==='Bloop'",timeout=15000);pg.wait_for_timeout(300);pg.screenshot(path='out/2home.png');ok('77%' in pg.inner_text('#facts'),'info shown')
  px=pg.evaluate("[...document.querySelector('#lcd').getContext('2d').getImageData(30,18,1,1).data]");ok(px[0]==0,'live screen drawn')
  pg.click('[aria-label=Up]');pg.keyboard.press('Backspace');pg.wait_for_timeout(300);ok(mk.keys==[(0,0),(0,2),(0,1),(5,0),(5,2),(5,1)],'keys '+str(mk.keys))
  pg.click('nav [data-go=import]');big=random.randbytes(70_003)
  pg.set_input_files('#pickF',[dict(name='gate.sub',mimeType='x',buffer=b'hello'),dict(name='tv.ir',mimeType='x',buffer=b'new'),dict(name='run me é.txt',mimeType='x',buffer=b''),dict(name='game.fap',mimeType='x',buffer=big)])
  pg.click('#send');ok('Choose a folder' in st.inner_text(),'asks for unknown type');pg.screenshot(path='out/3import.png');pg.select_option('.need','badusb');pg.click('#send');pg.wait_for_function("()=>document.querySelector('#status').textContent.includes('files sent')",timeout=20000)
  f=mk.fs;ok(f.get('/ext/subghz/gate.sub')==b'hello' and f.get('/ext/apps/Tools/game.fap')==big and f.get('/ext/infrared/tv_2.ir')==b'new' and f['/ext/infrared/tv.ir']==b'TV'*3000 and f.get('/ext/badusb/run me e.txt')==b'','imports land right, originals kept')
  pg.click('nav [data-go=files]');pg.screenshot(path='out/4files.png');pg.click('.cats button:nth-child(2)');pg.wait_for_selector('text=tv_2.ir')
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
  pg.evaluate("FW.momentum.host=FW.official.host='127.0.0.1:9911'");pg.click('nav [data-go=firmware]');pg.wait_for_selector('text=Version mntm-012');pg.screenshot(path='out/7fw.png')
  pg.click('[data-fw="official:release"]');pg.uncheck('dialog input');pg.click('dialog .main');pg.wait_for_selector('text=download was damaged');ok(mk.updated is None,'bad checksum blocked');pg.click('text=Got it')
  mk.corrupt=1;pg.click('[data-fw="momentum:release"]');pg.wait_for_timeout(200);pg.screenshot(path='out/8ask.png');pg.click('dialog .main');pg.wait_for_timeout(1500);pg.screenshot(path='out/9prog.png')
  pg.wait_for_selector('text=Firmware installed',timeout=60000);ok(mk.updated=='/ext/update/f7-update-mntm-012/update.fuf' and all(f['/ext/update/f7-update-mntm-012/'+n]==v for n,v in files.items()) and mk.corrupt==0,'momentum installed, bad copy re-sent');pg.wait_for_timeout(200);ok('mntm-012' in pg.inner_text('dialog'),pg.inner_text('dialog').replace('\n',' | '));pg.click('text=Got it')
  mk.down=1;mk.stop=True;pg.click('nav [data-go=home]');pg.wait_for_selector('text=Plug in your Flipper');pg.wait_for_function("()=>document.querySelector('#heroT').textContent==='Bloop'",timeout=15000);ok(True,'unplug + replug')
  pg.reload();pg.wait_for_timeout(1500);print('after reload:',pg.inner_text('#heroT'),'|',st.inner_text())
  ok(not errs,'no script errors '+str(errs))
  pg.set_viewport_size({'width':420,'height':800});pg.screenshot(path='out/m.png');pg.close()
  # standalone demo
  g=br.new_page(viewport={'width':1120,'height':820});g.on('pageerror',lambda e:errs.append(str(e)));g.goto('file://'+str(pathlib.Path('../go/index.html').resolve()));g.click('#demo');g.wait_for_timeout(500);g.click('[aria-label=Down]');g.wait_for_timeout(200);g.screenshot(path='out/demo.png');ok(not errs,'demo ok '+str(errs));br.close()
time.sleep(7);ok(app.poll() is not None,'helper quits after window closes');app.kill()

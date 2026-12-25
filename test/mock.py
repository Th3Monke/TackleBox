import io,tarfile,os,pty,sys,tty,hashlib,threading,time,select
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'pb'))
import flipper_pb2 as F, storage_pb2 as S
from google.protobuf.internal.decoder import _DecodeVarint32
from google.protobuf.internal.encoder import _VarintBytes
class Mock:
  def __init__(s,portfile):
    s.pf=portfile;s.fs={'/int':None,'/int/.momentum_settings.txt':b'asset_pack: OldPack\nanim_speed: 100\n','/ext':None,'/ext/subghz':None,'/ext/infrared':None,'/ext/infrared/tv.ir':b'TV'*3000,'/ext/nfc':None};s.fw='1.5.1';s.fork='Official';s.keys=[];s.clock=None;s.alerts=0;s.updated=None;s.corrupt=0;s.sessions=0;s.vd=None;s.pressed=[];s.launched=None;s.loaded=None;s.typed=[];s.boots=[];s.sent=[]
    s.m=None;threading.Thread(target=s.run,daemon=True).start()
  def run(s):
    while True:
      m,sl=pty.openpty();tty.setraw(sl);s.m=m;s.slave=sl;s.stop=False;open(s.pf,'w').write(os.ttyname(sl))
      try:s.serve()
      except OSError as e:print('mock',e)
      open(s.pf,'w').write('');os.close(sl);os.close(m);time.sleep(s.down);
  down=2
  def ir(s,n):
    assert s.launched and s.launched[0]=='Infrared' and s.loaded
    t=s.fs[s.loaded].decode();assert t.startswith('Filetype: IR signals file\nVersion: 1\n');p=t.split('name: '+n+'\n');assert len(p)==2,(n,len(p));return p[1].split('#')[0].strip()
  def rd(s):
    while not s.stop:
      if select.select([s.m],[],[],.1)[0]:return os.read(s.m,4096)
    raise OSError('unplug')
  def send(s,id,st=0,nxt=False,**k):
    m=F.Main(command_id=id,command_status=st,has_next=nxt)
    if k:
      for a,v in k.items():getattr(m,a).CopyFrom(v)
    else:m.empty.SetInParent()
    b=m.SerializeToString();b=_VarintBytes(len(b))+b
    while b:b=b[os.write(s.m,b):]
  def ble(s):
    import socket
    a,b=socket.socketpair();s.m=a.fileno();s.stop=False;s._k=(a,b)
    def r():
      try:s.serve(True)
      except OSError as e:print('mock ble',e)
    threading.Thread(target=r,daemon=True).start();return b
  def serve(s,ble=False):
    if not ble:s.hand()
    s.sessions+=1;s.loop()
  def hand(s):
    time.sleep(.3);os.write(s.m,b'\r\nWelcome to Flipper Zero CLI!\r\n\r\n>: ');b=b''
    while b'\r' not in b:b+=s.rd()
    assert b==b'start_rpc_session\r',b
    os.write(s.m,b'start_rpc_session\r\n')
  def loop(s):
    b=b'';w=None
    while True:
      b+=s.rd()
      while b:
        try:n,p=_DecodeVarint32(b,0)
        except IndexError:break
        if len(b)<p+n:break
        m=F.Main();m.ParseFromString(b[p:p+n]);b=b[p+n:];k=m.WhichOneof('content');r=getattr(m,k);i=m.command_id;fs=s.fs
        def par(x):return x.rsplit('/',1)[0]
        if k=='system_ping_request':s.send(i,system_ping_response=type(F.Main().system_ping_response)(data=r.data))
        elif k=='system_device_info_request':
          kv=dict(hardware_name='Bloop',hardware_target='7',firmware_version=s.fw,firmware_origin_fork=s.fork);kv.update(firmware_api_major='88',firmware_api_minor='2');l=list(kv.items())
          for j,(a,v) in enumerate(l):s.send(i,nxt=j<len(l)-1,system_device_info_response=type(F.Main().system_device_info_response)(key=a,value=v))
        elif k=='system_power_info_request':s.send(i,system_power_info_response=type(F.Main().system_power_info_response)(key='charge_level',value='77'))
        elif k=='storage_info_request':s.send(i,storage_info_response=S.InfoResponse(total_space=31*10**9,free_space=20*10**9))
        elif k=='storage_list_request':
          if r.path not in fs:s.send(i,7);continue
          L=[S.File(type=1 if v is None else 0,name=q.rsplit('/',1)[1],size=len(v or b'')) for q,v in fs.items() if par(q)==r.path and q not in('/ext','/int')]
          if not L:s.send(i);continue
          for j in range(0,len(L),2):s.send(i,nxt=j+2<len(L),storage_list_response=S.ListResponse(file=L[j:j+2]))
        elif k=='storage_stat_request':s.send(i,storage_stat_response=S.StatResponse(file=S.File(size=1))) if r.path in fs else s.send(i,7)
        elif k=='storage_read_request':
          if not fs.get(r.path) and fs.get(r.path)!=b'':s.send(i,7);continue
          d=fs[r.path]
          for j in range(0,max(len(d),1),512):s.send(i,nxt=j+512<len(d),storage_read_response=S.ReadResponse(file=S.File(data=d[j:j+512])))
        elif k=='storage_write_request':
          if w is None or w[0]!=i:
            if par(r.path) not in fs:s.send(i,7);continue
            w=[i,bytearray()]
          assert len(r.file.data)<=512;w[1]+=r.file.data
          if not m.has_next:
            d=bytes(w[1])
            if s.corrupt and r.path.endswith('.dfu'):s.corrupt-=1;d=d[:-1]+b'?'
            fs[r.path]=d;w=None;s.send(i)
        elif k=='storage_mkdir_request':
          if r.path in fs:s.send(i,6)
          elif par(r.path) not in fs:s.send(i,7)
          else:fs[r.path]=None;s.send(i)
        elif k=='storage_md5sum_request':s.send(i,storage_md5sum_response=S.Md5sumResponse(md5sum=hashlib.md5(fs[r.path]).hexdigest())) if r.path in fs else s.send(i,7)
        elif k=='storage_rename_request':fs[r.new_path]=fs.pop(r.old_path);s.send(i)
        elif k=='storage_delete_request':[fs.pop(q) for q in list(fs) if q==r.path or q.startswith(r.path+'/')];s.send(i)
        elif k=='gui_start_screen_stream_request':
          s.send(i);f=bytearray(1024)
          for x in range(20,60):f[128*2+x]=255
          z=F.Main();z.gui_screen_frame.data=bytes(f);q=z.SerializeToString();os.write(s.m,_VarintBytes(len(q))+q)
        elif k=='gui_send_input_event_request':s.keys.append((r.key,r.type));s.send(i)
        elif k=='system_play_audiovisual_alert_request':s.alerts+=1;s.send(i)
        elif k=='system_set_datetime_request':s.clock=r.datetime;s.send(i)
        elif k=='system_update_request':s.updated=r.update_manifest;assert r.update_manifest in fs;s.send(i,system_update_response=type(F.Main().system_update_response)(code=0))
        elif k=='system_reboot_request':
          if r.mode==2:s.fw='mntm-012';s.fork='Momentum'
          s.boots.append(r.mode);raise OSError('reboot %d'%r.mode)
        elif k=='app_start_request':s.launched=(r.name,r.args);s.loaded=None;s.send(i)
        elif k=='app_exit_request':s.launched=None;s.send(i)
        elif k=='app_load_file_request':s.loaded=r.path;s.send(i)
        elif k=='app_button_press_request':s.pressed.append(r.args);s.sent.append(s.ir(r.args));s.send(i)
        elif k=='app_button_release_request':s.pressed.append('^');s.send(i)
        elif k=='gui_start_virtual_display_request':
          if s.vd is not None:s.send(i,19)
          else:s.vd=r.first_frame.data;assert len(s.vd)==1024;s.send(i)
        elif k=='gui_screen_frame':assert s.vd is not None;s.vd=r.data
        elif k=='gui_stop_virtual_display_request':s.vd=None;s.send(i)
        elif k=='storage_tar_extract_request':
          for t in tarfile.open(fileobj=io.BytesIO(fs[r.tar_path])):
            q=r.out_path+'/'+t.name.strip('/');[fs.setdefault('/'.join(q.split('/')[:z]),None) for z in range(3,len(q.split('/')))];fs[q]=None if t.isdir() else tarfile.open(fileobj=io.BytesIO(fs[r.tar_path])).extractfile(t).read()
          s.send(i)
        elif k=='stop_session':
          os.write(s.m,b'\r\n>: ');l=b''
          while True:
            for c in s.rd():
              c=bytes([c])
              if c==b'\r':os.write(s.m,b'\r\n'+(b'pong '+l+b'\r\n' if l else b'')+b'\r\n>: ');s.typed.append(l.decode());l=b''
              else:l+=c;os.write(s.m,c)
        else:raise Exception(k)

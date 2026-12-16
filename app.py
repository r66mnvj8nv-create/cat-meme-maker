import streamlit as st
import subprocess, tempfile, pathlib, urllib.request, urllib.parse, re, json, html, textwrap
HOST='pub-d81332ee385741718118505c735e2f46.r2.dev'
SITE='https://www.memesstyle.com/material/'
def direct(name): return 'https://'+HOST+'/downloads%2F'+urllib.parse.quote(name)+'?response-content-disposition=attachment'
CAT=' 猫ミーム素材 '
ASSETS=[('チピチャパ','喜び',direct('Chipi Chipi Chapa Chapa Cat green screen'+CAT+'.mp4')),('会話猫','会話',direct('Green Screen Talking Cats Meme _'+CAT+'cat meme I.mp4')),('ダンス猫','喜び',direct('Cat Dances to Girlfriend'+CAT+'.mp4').replace('downloads%2F','downloads/')),('ポップキャット','驚き',direct('Pop Cat Green screen'+CAT+'cat meme .mp4')),('子供猫','会話',direct('ホド゙モエシティ猫mp4.mp4')),('手振り猫','挨拶',direct('Waving Cat.mp4'))]
# Preserve exact filename from supplied URL.
ASSETS[4]=('子供猫','会話','https://'+HOST+'/downloads%2F%E3%83%9B%E3%83%88%E3%82%99%E3%83%A2%E3%82%A8%E3%82%B7%E3%83%86%E3%82%A3%E7%8C%ABmp4.mp4?response-content-disposition=attachment')
PENDING = [(n,e,SITE+s) for n,e,s in [('モグモグ猫','食事','cat-chewing-things'),('おしゃべり猫','会話','talking-cat'),('トレンド猫','驚き','Cat-and-trending'),('泣き猫','悲しみ','crying-kitten'),('ドン引き猫','驚き','cat-making-a-disguster-face'),('真顔猫','疲労','wet-cat-staring-at-the-camera'),('爆笑犬','喜び','dog-laughing-out-loud'),('いびき猫','疲労','snoring-cat'),('爪やすり猫','余裕','cat-files-nails'),('EDM猫','喜び','cat-dancing-EDM'),('喧嘩寸前猫','怒り','two-cats-ready-to-fight'),('茶トラ喧嘩猫','怒り','two-orange-cats-fighting'),('ジャンプ猫','驚き','jumping-cat')]]
class SafeRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  u=urllib.parse.urlsplit(newurl)
  if u.scheme!='https' or u.netloc not in (HOST,'www.memesstyle.com','memesstyle.com'): raise ValueError('未対応の転送先')
  return super().redirect_request(req,fp,code,msg,headers,newurl)
opener=urllib.request.build_opener(SafeRedirect())
def get(url,limit):
 u=urllib.parse.urlsplit(url)
 if u.scheme!='https' or u.netloc not in (HOST,'www.memesstyle.com'): raise ValueError('未対応URL')
 with opener.open(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=20) as r:
  b=r.read(limit+1)
  if len(b)>limit: raise ValueError('素材サイズ超過')
  return b
def resolve(url):
 if not url.startswith(SITE): return [url]
 page=get(url,6000000).decode('utf-8','replace')
 for _ in range(3):
  page=html.unescape(page).replace('\\/','/').replace('\\u0026','&').replace('\\u002F','/').replace('\\u003A',':').replace('\\u003D','=')
  page=page.replace('\\"','"')
 matches=re.findall(r'https://'+re.escape(HOST)+r'/[^\s"<>\\]+?\.mp4(?:\?[^\s"<>\\]*)?',page,re.I)
 if not matches:
  matches=re.findall(r'https%3A%2F%2F'+re.escape(HOST)+r'%2F[^\s"<>]+?\.mp4',page,re.I)
  matches=[urllib.parse.unquote(x) for x in matches]
 if not matches: raise ValueError('紹介ページ内に直接MP4リンクなし')
 return list(dict.fromkeys(matches))[:8]
def fetch_asset(url,path):
 errors=[]
 for link in resolve(url):
  for candidate in dict.fromkeys([link,link.replace('downloads%2F','downloads/'),link.replace('downloads/','downloads%2F')]):
   try:
    path.write_bytes(get(candidate,40*1024*1024))
    probe=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width','-of','csv=p=0',str(path)],capture_output=True,timeout=15)
    if probe.returncode or not probe.stdout.strip(): raise ValueError('動画として読み込めません')
    return
   except Exception as e: errors.append(str(e))
 raise ValueError(' / '.join(errors[-3:]))
def run(args):
 r=subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-filter_complex_threads','1']+args,capture_output=True,timeout=150)
 if r.returncode: raise RuntimeError(r.stderr.decode('utf-8','replace')[-500:])
def plan(theme):
 if '夜勤' in theme: return [('出勤前：今日は平和な夜勤でありますように','挨拶','職場'),('申し送り：えっ、緊急入院？','驚き','職場'),('深夜３時：時計を見たらまだ３時','疲労','職場'),('休憩：やっとご飯にありつけた','食事','休憩室'),('朝６時：記録、まだ半分しか終わってない','悲しみ','職場'),('退勤した瞬間、急に元気になる','喜び','屋外')]
 if '曜日' in theme or '一週間' in theme: return list(zip(['月曜：もう帰りたい','火曜：まだ火曜日？','水曜：無','木曜：あと少し','金曜：自由だ！','土曜：最高の休日','日曜：明日仕事か…'],['疲労','驚き','疲労','余裕','喜び','喜び','悲しみ'],['職場']*5+['自宅']*2))
 return [(theme+'：いざ開始！','挨拶','屋外'),('最初は余裕だった','余裕','自宅'),('えっ、聞いてない！','驚き','職場'),('もう無理かもしれない','疲労','職場'),('なんとか乗り切った！','喜び','屋外')]
def subject_crop(src):
 # Sample the moving subject across the clip; keep a margin around the union.
 r=subprocess.run(['ffmpeg','-v','error','-i',str(src),'-t','12','-vf','fps=3,scale=160:160:force_original_aspect_ratio=decrease,pad=160:160:(ow-iw)/2:(oh-ih)/2:color=0x00ff00','-pix_fmt','rgb24','-f','rawvideo','-'],capture_output=True,timeout=25)
 # Use a second pass without padding to map the detected box to source coordinates.
 q=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',str(src)],capture_output=True,timeout=15)
 sw,sh=map(int,q.stdout.decode().strip().split(',')[:2]); factor=min(160/sw,160/sh); aw=round(sw*factor); ah=round(sh*factor); ox=(160-aw)//2; oy=(160-ah)//2
 data=r.stdout; xs=[]; ys=[]; green=total=0
 for k in range(0,len(data)-76799,76800):
  for y in range(oy+1,min(160,oy+ah-1)):
   for x in range(ox+1,min(160,ox+aw-1)):
    i=k+3*(y*160+x); a,b,c=data[i:i+3]; total+=1
    if b>70 and b>1.25*max(a,c)+15: green+=1
    else: xs.append(x); ys.append(y)
 if not xs or not total or green/total<.18: return ''
 x0=max(0,int((min(xs)-ox-5)/factor)//2*2); y0=max(0,int((min(ys)-oy-5)/factor)//2*2)
 x1=min(sw,int((max(xs)-ox+6)/factor)); y1=min(sh,int((max(ys)-oy+6)/factor)); cw=(x1-x0)//2*2; ch=(y1-y0)//2*2
 return f'crop={cw}:{ch}:{x0}:{y0},' if cw>20 and ch>20 else ''
def scene(src,txt,out,duration,bg,key,original,hd=False,background=None):
 w,h=(1080,1920) if hd else (720,1280)
 colors={'職場':'0x536779','自宅':'0x9b8069','休憩室':'0x697e69','屋外':'0x487d9c'}
 base='color=c='+colors.get(bg,'0x536779')+f':s={w}x{h}:r=24'
 crop=subject_crop(src) if key else ''
 filt=f'[0:v]{crop}scale={int(w*.86)}:{int(h*.59)}:force_original_aspect_ratio=decrease,setsar=1,format=rgba'
 if key: filt+=',colorkey=0x00FF00:0.28:0.10'
 # Original schematic interiors, no external image dependency.
 def rect(x,y,ww,hh,c): return f'drawbox=x={x}:y={y}:w={ww}:h={hh}:color=0x{c}:t=fill'
 def boxes(items): return ','.join(rect(*item) for item in items)
 wall=[(0,0,720,820,'DDE6E8'),(0,820,720,460,'A6B3B7'),(0,800,720,20,'71858D')]
 office=wall+[(55,285,610,310,'8FA7B4'),(65,295,590,290,'BFDDE9'),(350,295,12,290,'E8F0F2'),(0,670,720,135,'657E89'),(0,650,720,25,'F4F5EF'),(100,500,160,125,'354A55'),(112,512,136,95,'A9C7D5'),(166,625,28,25,'354A55'),(490,430,140,210,'F3F4F0'),(505,450,110,12,'8499A0')]
 rest=wall+[(60,260,280,330,'F4F1DF'),(75,275,250,300,'B9D9E7'),(420,320,230,340,'D0C7B5'),(435,340,200,130,'F1EEE6'),(435,490,200,150,'F1EEE6'),(120,710,480,60,'997B60'),(150,770,25,220,'78634F'),(550,770,25,220,'78634F')]
 home=wall+[(80,280,260,330,'C1DDE7'),(200,280,12,330,'F8F5E9'),(80,440,260,12,'F8F5E9'),(380,560,300,230,'B6A08C'),(360,710,340,110,'9D8673'),(70,860,580,160,'D8C6B1')]
 outside=[(0,0,720,1280,'A9D5ED'),(0,680,720,600,'8CA77B'),(60,290,600,480,'E5E5DF'),(100,340,130,150,'8DAFBD'),(290,340,130,150,'8DAFBD'),(480,340,130,150,'8DAFBD'),(260,550,200,220,'587985'),(0,950,720,330,'AAB3B6')]
 decor={'職場':boxes(office),'休憩室':boxes(rest),'自宅':boxes(home),'屋外':boxes(outside)}
 decor_filter=decor.get(bg,decor['職場'])
 if background:
  decor_filter=f'scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1'
 else:
  decor_filter=f'scale=720:1280,{decor_filter},scale={w}:{h}'
 filt+=f'[cat];[1:v]{decor_filter}[bg];[bg][cat]overlay=(W-w)/2:{int(h*.29)}+(H*0.59-h)/2'
 for j,line in enumerate(txt.read_text(encoding='utf-8').splitlines()):
  lp=txt.with_name(txt.stem+'_'+str(j)+'.txt'); lp.write_text(line,encoding='utf-8')
  filt+=f',drawtext=fontfile=/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc:textfile={lp}:expansion=none:fontsize={int(w*.064)}:fontcolor=white:borderw={int(w*.008)}:x=(w-tw)/2:y={int(h*.13+j*w*.085)}'
 filt+=',format=yuv420p[v]' 

 probe=subprocess.run(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=index','-of','csv=p=0',str(src)],capture_output=True,timeout=15)
 sound=original and bool(probe.stdout.strip())
 inputs=['-stream_loop','-1','-i',str(src),'-f','lavfi','-i',base]
 if background: inputs=['-stream_loop','-1','-i',str(src),'-loop','1','-framerate','24','-i',str(background)]
 if not sound: inputs+=['-f','lavfi','-i','anullsrc=r=44100:cl=stereo']
 run(inputs+['-filter_complex',filt,'-map','[v]','-map','0:a:0' if sound else '2:a:0','-af','aresample=44100,apad','-ac','2','-c:a','aac','-t',str(duration),'-r','24','-c:v','libx264','-threads','2','-preset','ultrafast',str(out)])
def main():
 st.set_page_config(page_title='猫ミームメーカー V8',page_icon='🐱'); st.title('🐱 猫ミームメーカー V8'); st.caption('無料・テンプレート台本方式／余白自動検出／標準イラスト背景／フルHD選択可能')
 theme=st.text_input('テーマ','精神科看護師の夜勤あるある',max_chars=60)
 if st.button('台本を作成') or 'script' not in st.session_state: st.session_state.script='\n'.join('|'.join(x) for x in plan(theme))
 script=st.text_area('台本（字幕|感情|背景）',key='script',height=230)
 st.caption('感情：喜び・会話・驚き・挨拶・食事・悲しみ・疲労・余裕・怒り')
 hd=st.checkbox('フルHD（1080×1920・処理時間が長くなります）',False)
 with st.expander('背景写真（任意・利用許諾済み画像）'):
  backgrounds={b:st.file_uploader(b,type=['jpg','jpeg','png'],key='bg'+b) for b in ['職場','休憩室','自宅','屋外']}
 seconds=st.selectbox('長さ（秒）',[15,30,60],index=1)
 key=st.checkbox('緑背景を除去',True)
 original=st.checkbox('素材の元音声を使用（音声も利用許諾済みの場合）',False)
 audio=st.file_uploader('BGM（任意・利用許諾済み音源）',type=['mp3','wav','m4a'])
 with st.expander('素材設定（URLの修正・追加）'):
  raw=st.text_area('名称|感情|URL','\n'.join('|'.join(x) for x in ASSETS),height=240)
 st.caption('追加素材は直接MP4リンクを登録してください。未取得の13素材は保留しています。BGMを選ぶと元音声に代わります。')
 rights=st.checkbox('使用する素材・音源の利用許諾を確認しました')
 if st.button('素材の取得テスト',disabled=not rights):
  with tempfile.TemporaryDirectory() as td:
   for line in raw.splitlines():
    if not line.strip(): continue
    try:
     name,tag,url=line.split('|',2); fetch_asset(url,pathlib.Path(td)/'test.mp4'); st.success(name+'：取得成功')
    except Exception as e: st.error(line.split('|')[0]+'：'+str(e))
 if st.button('動画を生成',type='primary',disabled=not rights):
  st.session_state.pop('video',None)
  try:
   rows=[x.split('|',2) for x in script.splitlines() if x.strip()]; assets=[x.split('|',2) for x in raw.splitlines() if x.strip()]
   if not 1<=len(rows)<=12 or any(len(x)!=3 or len(x[0])>100 for x in rows) or not assets or any(len(x)!=3 for x in assets): raise ValueError('台本・素材の書式を確認してください')
   with tempfile.TemporaryDirectory() as d:
    p=pathlib.Path(d); bgfiles={}
    for b,upload in backgrounds.items():
     if upload:
      path=p/('bg'+str(len(bgfiles))+'.'+upload.name.rsplit('.',1)[-1]); path.write_bytes(upload.getvalue()); bgfiles[b]=path
    cache={}; failed={}; parts=[]; previous=None; used=set(); progress=st.progress(0)
    for i,(caption,emotion,bg) in enumerate(rows):
     preferred=[a for a in assets if a[1]==emotion]; other=[a for a in assets if a[1]!=emotion]; preferred=preferred[i%len(preferred):]+preferred[:i%len(preferred)] if preferred else []
     src=None
     ordered=preferred+other
     ordered=sorted(ordered,key=lambda a:(a[2]==previous,a[2] in used,a[1]!=emotion))
     for name,tag,url in ordered:
      if url in failed: continue
      try:
       if url not in cache:
        path=p/f'src{len(cache)}.mp4'; fetch_asset(url,path); cache[url]=path
       src=cache[url]; txt=p/f't{i}.txt'; txt.write_text('\n'.join(textwrap.wrap(caption,13)),encoding='utf-8'); out=p/f'part{i}.mp4'; scene(src,txt,out,seconds/len(rows),bg,key,original,hd,bgfiles.get(bg)); parts.append(out); previous=url; used.add(url); st.write(f'{i+1}. {name}'+('（代替素材）' if tag!=emotion else '')); break
      except Exception as e: failed[url]=(name,str(e)); src=None
     if src is None: raise ValueError('再生可能な素材がありません。直接MP4リンクを確認してください。')
     progress.progress((i+1)/len(rows))
    manifest=p/'list.txt'; manifest.write_text('\n'.join(f"file '{x}'" for x in parts)); joined=p/'joined.mp4'; run(['-f','concat','-safe','0','-i',str(manifest),'-c','copy',str(joined)])
    final=p/'final.mp4'
    if audio:
     a=p/'audio'; a.write_bytes(audio.getvalue()); run(['-i',str(joined),'-stream_loop','-1','-i',str(a),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-shortest','-movflags','+faststart',str(final)])
    else:
     run(['-i',str(joined),'-c','copy','-movflags','+faststart',str(final)])
    st.session_state.video=final.read_bytes()
    if failed:
     st.warning(f'{len(failed)}件の素材を取得・処理できませんでした。')
     with st.expander('素材エラーの詳細',expanded=True):
      for name,error in failed.values(): st.write(name+': '+error)
  except Exception as e: st.error(str(e))
 if 'video' in st.session_state:
  st.video(st.session_state.video); st.download_button('MP4を保存',st.session_state.video,'cat_meme_v8.mp4','video/mp4')
if __name__=='__main__': main()

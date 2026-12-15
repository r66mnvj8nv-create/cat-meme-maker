import streamlit as st
import subprocess, tempfile, pathlib, urllib.request, urllib.parse
HOST='pub-d81332ee385741718118505c735e2f46.r2.dev'
DEFAULT='https://'+HOST+'/downloads%2FChipi%20Chipi%20Chapa%20Chapa%20Cat%20green%20screen%20%E7%8C%AB%E3%83%9F%E3%83%BC%E3%83%A0%E7%B4%A0%E6%9D%90%20.mp4?response-content-disposition=attachment'
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs): return None

def fetch(url,path):
 u=urllib.parse.urlsplit(url)
 if u.scheme!='https' or u.netloc!=HOST or not urllib.parse.unquote(u.path).startswith('/downloads/'): raise ValueError('対応する素材サイトの動画URLを入力してください。')
 with urllib.request.build_opener(NoRedirect()).open(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as r, path.open('wb') as f:
  total=0
  while True:
   b=r.read(65536)
   if not b: break
   total+=len(b)
   if total>40*1024*1024: raise ValueError('素材は40MB以下にしてください。')
   f.write(b)

def run(args):
 subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-filter_complex_threads','1']+args,check=True,capture_output=True,timeout=120)

def scene(src,txt,out,duration,key):
 base='color=c=0x26354a:s=720x1280:r=24'
 filt='[0:v]scale=680:760:force_original_aspect_ratio=decrease,setsar=1,format=rgba'
 if key: filt+=',colorkey=0x00FF00:0.32:0.12'
 filt+='[cat];[1:v][cat]overlay=(W-w)/2:(H-h)/2,drawtext=fontfile=/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc:textfile='+str(txt)+':expansion=none:fontsize=36:fontcolor=white:borderw=2:x=(w-tw)/2:y=180,format=yuv420p[v]'
 run(['-stream_loop','-1','-i',str(src),'-f','lavfi','-i',base,'-filter_complex',filt,'-map','[v]','-an','-t',str(duration),'-r','24','-c:v','libx264','-threads','2','-preset','ultrafast',str(out)])

def main():
 st.set_page_config(page_title='猫ミームメーカー V2',page_icon='🐱')
 st.title('🐱 猫ミームメーカー V2')
 st.caption('URLから素材を取得・字幕・背景合成。試作版')
 labels=st.text_area('字幕（1行1場面）','月曜日：もう帰りたい\n火曜日：まだ火曜日？\n水曜日：無\n木曜日：あと1日！\n金曜日：人生最高！\n土曜日：幸せ\n日曜日：明日仕事か…')
 urls=st.text_area('猫動画URL（1行1本・場面順）',DEFAULT)
 clips=st.file_uploader('または動画を選択',type=['mp4','mov'],accept_multiple_files=True)
 key=st.checkbox('緑色の背景を除去',True)
 seconds=st.selectbox('長さ（秒）',[15,30,60])
 audio=st.file_uploader('BGM（任意）',type=['mp3','wav','m4a'])
 rights=st.checkbox('素材・音源の利用許諾を確認しました')
 if st.button('動画を生成',type='primary',disabled=not rights):
  st.session_state.pop('video',None)
  try:
   lines=[x.strip() for x in labels.splitlines() if x.strip()]; links=[x.strip() for x in urls.splitlines() if x.strip()]
   if not 1<=len(lines)<=12 or any(len(x)>60 for x in lines): raise ValueError('字幕は1〜12行、各60文字以内にしてください。')
   with st.spinner('動画を生成中…'), tempfile.TemporaryDirectory() as d:
    p=pathlib.Path(d); sources=[]; parts=[]
    for i,item in enumerate(clips or links):
     src=p/f'src{i}.mp4'
     if clips: src.write_bytes(item.getvalue())
     else: fetch(item,src)
     sources.append(src)
    if not sources: raise ValueError('動画素材を指定してください。')
    for i,line in enumerate(lines):
     txt=p/f't{i}.txt'; txt.write_text(line,encoding='utf-8'); out=p/f'part{i}.mp4'; scene(sources[i%len(sources)],txt,out,seconds/len(lines),key); parts.append(out)
    manifest=p/'list.txt'; manifest.write_text('\n'.join(f"file '{x}'" for x in parts)); joined=p/'joined.mp4'
    run(['-f','concat','-safe','0','-i',str(manifest),'-c','copy','-movflags','+faststart',str(joined)])
    if audio:
     a=p/'audio'; a.write_bytes(audio.getvalue()); final=p/'final.mp4'; run(['-i',str(joined),'-stream_loop','-1','-i',str(a),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-shortest','-movflags','+faststart',str(final)])
    else: final=joined
    st.session_state['video']=final.read_bytes()
  except Exception as e: st.error('生成失敗：'+str(e));
 if 'video' in st.session_state:
  st.video(st.session_state['video']); st.download_button('MP4を保存',st.session_state['video'],'cat_meme.mp4','video/mp4')
if __name__=='__main__': main()

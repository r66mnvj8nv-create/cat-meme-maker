import streamlit as st
import subprocess, tempfile, pathlib, shutil
st.set_page_config(page_title='猫ミームメーカー',page_icon='🐱')
st.title('🐱 猫ミームメーカー')
st.caption('試作版：猫の動画素材を登録して自動編集')
labels=['月曜日：もう帰りたい','火曜日：まだ火曜日？','水曜日：無','木曜日：あと1日！','金曜日：人生最高！','土曜日：幸せ','日曜日：明日仕事か…']
text=st.text_area('テロップ（1行につき1場面）','\n'.join(labels),height=220)
clips=st.file_uploader('利用許諾のある猫動画（場面順）',type=['mp4','mov'],accept_multiple_files=True)
audio=st.file_uploader('BGM（任意・利用許諾のある音源）',type=['mp3','wav','m4a'])
seconds=st.selectbox('動画の長さ',[15,30,60],index=1)
if st.button('動画を生成',type='primary'):
 lines=[x.strip() for x in text.splitlines() if x.strip()]
 if not lines or not clips: st.error('テロップと猫動画を登録してください。')
 else:
  try:
   with tempfile.TemporaryDirectory() as d:
    p=pathlib.Path(d); parts=[]; duration=seconds/len(lines)
    font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    for i,line in enumerate(lines):
     src=p/f'in{i}.mp4'; src.write_bytes(clips[i%len(clips)].getvalue()); txt=p/f't{i}.txt'; txt.write_text(line,encoding='utf-8'); out=p/f'part{i}.mp4'
     vf=f"scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2:black,setsar=1,drawtext=fontfile={font}:textfile={txt}:expansion=none:fontsize=38:fontcolor=white:borderw=3:x=(w-tw)/2:y=h*0.13"
     subprocess.run(['ffmpeg','-y','-stream_loop','-1','-i',str(src),'-t',str(duration),'-vf',vf,'-an','-r','30','-c:v','libx264','-pix_fmt','yuv420p','-preset','ultrafast',str(out)],check=True,capture_output=True); parts.append(out)
    manifest=p/'list.txt'; manifest.write_text('\n'.join(f"file '{x}'" for x in parts)); joined=p/'joined.mp4'
    subprocess.run(['ffmpeg','-y','-f','concat','-safe','0','-i',str(manifest),'-c','copy','-movflags','+faststart',str(joined)],check=True,capture_output=True)
    if audio:
     a=p/'audio'; a.write_bytes(audio.getvalue()); final=p/'final.mp4'; subprocess.run(['ffmpeg','-y','-i',str(joined),'-stream_loop','-1','-i',str(a),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-shortest','-movflags','+faststart',str(final)],check=True,capture_output=True)
    else: final=joined
    st.session_state['video']=final.read_bytes()
  except subprocess.CalledProcessError as e: st.error('動画生成に失敗しました。'); st.code(e.stderr.decode(errors='replace')[-1500:])
if 'video' in st.session_state:
 st.video(st.session_state['video']); st.download_button('MP4を保存',st.session_state['video'],'cat_meme.mp4','video/mp4')

import subprocess
def native(raw,fmt,w,h,filters):
 cmd=["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-threads","1",
      "-f","rawvideo","-pixel_format",fmt,"-video_size",f"{w}x{h}","-i","pipe:0","-filter_threads","1",
      "-vf",filters,"-frames:v","1","-threads:v","1","-f","rawvideo","-pix_fmt","gray","pipe:1"]
 r=subprocess.run(cmd,input=raw,capture_output=True,timeout=8)
 return r.returncode,r.stdout,"format-negotiation" if b"could not choose their formats" in r.stderr else "native-error" if r.returncode else None

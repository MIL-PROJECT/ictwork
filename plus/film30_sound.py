from pathlib import Path
import numpy as np,subprocess as sp,wave,sys,json,imageio_ffmpeg,re
ff=imageio_ffmpeg.get_ffmpeg_exe()
def call(line):
    return sp.run([ff,'-y','-nostdin','-hide_banner',*map(str,line)],capture_output=True,check=True,encoding='utf8',errors='replace').stderr
def measure(path):
    txt=call(['-i',path,'-af','loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json','-f','null','-'])
    return json.loads(txt[txt.rindex('{'):txt.rindex('}')+1])

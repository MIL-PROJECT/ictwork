from pathlib import Path
import os,sys,time,json
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',OMP_NUM_THREADS='3',HF_HUB_DISABLE_SYMLINKS_WARNING='1')
import torch,numpy as np,soundfile as sf
from qwen_tts import Qwen3TTSModel
base=Path(os.environ['OMNIS_FILM_DIR']).resolve()
script=json.loads(Path(__file__).with_name('film30.json').read_bytes())
torch.set_num_threads(3)
model=Qwen3TTSModel.from_pretrained(str(base/'voice'/'CustomVoice'),device_map='cuda:0',dtype=torch.bfloat16,attn_implementation='sdpa')
g=script['speaker']
lines=script['spoken']
b=base/'take';b.mkdir(exist_ok=True)
def generate(ids):
    t=time.time()
    torch.manual_seed(42);np.random.seed(42)
    q=dict(g,text=[lines[i] for i in ids],max_new_tokens=440)
    print('start',ids,flush=True)
    with torch.inference_mode():wavs,fs=model.generate_custom_voice(**q)
    for i,arr in zip(ids,wavs):
        sf.write(b/f'{i:02}.wav',arr,fs)
        print(i,len(arr)/fs,'s',round(time.time()-t,2),flush=True)
    torch.cuda.empty_cache()
if len(sys.argv)>1:
    batches=[list(map(int,s.split(','))) for s in sys.argv[1:]]
else:batches=[[2,3,7,12,17],[5,10,16,18,9],[1,4,8,11,19],[6,13,15],[20,21,22,23,24,25,26],[28,29,30]]
for ids in batches:
    try:generate(ids)
    except torch.OutOfMemoryError:
        torch.cuda.empty_cache()
        for k in range(0,len(ids),2):generate(ids[k:k+2])

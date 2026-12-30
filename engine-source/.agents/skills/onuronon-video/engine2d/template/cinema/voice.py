"""voice.py PIPER_VOICE_FOLDER   the narration, spoken by a free Piper voice on this computer (pip install "sherpa-onnx==1.12.40"; voices: github.com/k2-fsa/sherpa-onnx, release tts-models).
Licence: for a film that earns money use vits-piper-en_US-ljspeech-medium (public domain). NOT alan, joe, lessac or ryan. More: sound/SOUND_LICENCES.md."""
import sherpa_onnx,numpy as np,json,sys,glob,os
H=os.path.dirname(os.path.abspath(__file__)); D=sys.argv[1].rstrip('/')+'/'; M=glob.glob(D+'*.onnx')[0]
t=sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(vits=sherpa_onnx.OfflineTtsVitsModelConfig(model=M,tokens=D+'tokens.txt',data_dir=D+'espeak-ng-data',noise_scale=.6,noise_scale_w=.7),num_threads=3)))
L=[(1.0,"Look closely at the world, and you will find that nothing in it stands still.",.9),
(6.7,"On every street, a thousand small journeys cross.",.92),
(17.9,"Push something, and it pushes back.",.88),
(21.7,"Every fall obeys the same quiet laws.",.9),
(28.5,"And sometimes, a small thing starts a very big question.",.92),
(38.4,"What if the apple, the rain, and the ground beneath us,",.92),
(42.6,"are all moving together?",.88),
(46.7,"The Earth is falling around the Sun, and the Moon around the Earth.",.92),
(51.1,"Planets race through the dark.",.9),
(55.0,"And a hundred billion stars turn with them. Everything moves.",.86)]
out=[]
for i,(at,x,sp) in enumerate(L):
    a=t.generate(x,sid=0,speed=sp);w=np.array(a.samples,dtype=np.float32);np.save(f'{H}/v{i}.npy',w);out.append((at,round(len(w)/a.sample_rate,2),a.sample_rate));print(at,round(at+len(w)/a.sample_rate,2),x)
json.dump(out,open(H+'/voice.json','w'))

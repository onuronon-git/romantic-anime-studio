language = "Bengali" #@param ["Bengali", "English"]
mood = "calm" #@param ["calm", "lively", "sad", "whisper"]
this_is_my_voice_or_i_have_written_permission = False #@param {type:"boolean"}
import os, shutil, subprocess, wave
import numpy as np
from IPython.display import Audio, display
from google.colab import files
READ = {
 "bn_calm": "আমাদের পৃথিবী সূর্যের চারদিকে ঘুরছে। প্রতিটি সকাল আসলে মহাকাশে আমাদের এক নতুন যাত্রা।",
 "bn_lively": "কী আশ্চর্য! এত ছোট্ট একটা বীজ থেকে এই বিশাল গাছ! ভাবতেই অবাক লাগে!",
 "bn_sad": "সেদিন সবাই চলে গিয়েছিল। শূন্য ঘরে শুধু তাঁর পুরোনো চশমাটা পড়ে ছিল।",
 "bn_whisper": "আস্তে কথা বলো। দরজার ওপাশে মনে হয় কেউ দাঁড়িয়ে আছে।",
 "en_calm": "Our planet travels around the Sun. Every morning is really a new journey through space.",
 "en_lively": "How amazing! This giant tree grew from one tiny seed! I can hardly believe it!",
 "en_sad": "Everyone had left that day. In the empty room, only his old glasses remained.",
 "en_whisper": "Speak softly. I think someone is standing on the other side of the door.",
}
if not this_is_my_voice_or_i_have_written_permission:
    raise SystemExit("Please tick the permission box first.")
name = ("bn_" if language == "Bengali" else "en_") + mood
text = READ[name]
print("Read exactly this text in your file:\n" + text)
up = files.upload()
if not up:
    raise SystemExit("No file was chosen.")
data = next(iter(up.values()))
for n in up: os.path.exists(n) and os.remove(n)
open("/content/raw", "wb").write(data)
wav = f"/content/work/voice/{name}.wav"
p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "/content/raw", "-ac", "1", "-ar", "24000", "-af", "highpass=f=60", wav], capture_output=True, text=True)
if p.returncode:
    raise SystemExit("The recording could not be read: " + p.stderr[-500:])
open(f"/content/work/voice/{name}.txt", "w", encoding="utf-8").write(text)
shutil.rmtree("/content/work/result", ignore_errors=True)   # an older test does not fit the new sample
with wave.open(wav) as w: x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
if len(x) < 24000: raise SystemExit("The recording is shorter than one second. Please record it again.")
part = np.sqrt((x[:len(x) // 480 * 480].reshape(-1, 480) ** 2).mean(1)) + 1e-6
speech = np.sqrt((part[part > part.max() * .15] ** 2).mean()); quiet = np.percentile(part, 5)
# Silence before and after is cut in relation to the voice, so a quiet recording loses no words.
on = np.flatnonzero(part > max(part.max() * .05, min(quiet * 2, part.max() * .3)))
x = x[max(0, on[0] * 480 - 3600):on[-1] * 480 + 6000]; sec = len(x) / 24000
# The clone copies the level of its sample, so every sample gets the same good level.
x = np.clip(x * min(.1 / speech, .9 / max(1e-6, np.abs(x).max())), -1, 1)
with wave.open(wav, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes((x * 32767).astype("<i2").tobytes())
if 20 * np.log10(speech) < -38: print("The recording was very quiet. Go closer to the microphone or raise its level in Windows, then record again.")
elif 20 * np.log10(speech / quiet) < 25: print("There is noise or echo in the background. A quieter room gives a cleaner voice.")
print(f"Saved: {language} {mood}, {sec:.1f} seconds.", "" if 3 <= sec <= 15 else "This should be 3 to 15 seconds. Please record it again.")
display(Audio(wav))

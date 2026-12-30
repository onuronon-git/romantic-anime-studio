# The narrator: your own cloned voice

`python .agents/skills/onuronon-video/sound/speak.py` (called `speak.py`). A script becomes speech in the owner's voice, in Bengali and English, with feelings. Tool: Maya 2 Native (Apache 2.0). It needs a graphics card, so the owner runs one page in Google Colab (their Google AI Pro plan has 200 units a month; the L4 card uses about 2.7 an hour). Claude cannot press the buttons there.

A real recording by a person stays better for the strongest scenes. Both can be mixed in one film.

## Once: the voice, trained on real recordings
The owner wants to upload files and never to record live in the page. Goal of the delivery (their words): like the channel Veritasium, in their own voice. So the main voice (lines without a feeling) is a person who tells a friend something surprising.
1. The owner reads `Voices/READING_SCRIPT.pdf` (184 lines, Bengali and English, with directions), or `READING_SCRIPT_SHORT.pdf` (27 lines a language). **Any part and one language is enough** (owner, 2026-12-24: the long one is too long): 60 lines and 6 minutes for the full training, 25 lines and 2 minutes for a gentle one, less is used as samples without training. A language that was not read gets an accent. Text: `sound/speak/reading_script.txt`; after a change run `node sound/speak/reading_guide.js`, also with `--short`.
2. `speak.py train Voices/train_page.ipynb`. The owner opens it in Colab (L4), uploads the files, reads the report (unclear or too loud lines, melody, speed), trains, compares, saves `voice.zip`.
3. `speak.py keep NAME voice.zip --proof "my own voice"` stores it as `Voices/NAME`. For another person: the place of the written permission for commercial AI use. An older voice goes to `older`.

Real readings hold stops, repeats and half sentences (owner's first recording, 2026-12-24: almost every line). The check deals with that by itself: never ask for a new recording because of it. If the recordings are on this computer, `speak.py check FOLDER` gives the same report before Colab and writes `check/training.zip` with the clean clips; the owner then uploads only that file in Step 2 of the page. `polish.py IN OUT.wav` only cleans the sound of a voice file.

How it works: `hear.py` and `takes.py` write down every phrase and find it in the script; phrases that really go on are joined, broken off ones dropped, and each clip gets only the words that are heard. `polish.py` cleans the sound (rumble, tone, sharp s, loudness; no feeling can be added). `check.py` reports. `train.py` trains small layers (LoRA) and stops when lines it never heard get no better, `compare.py` speaks those lines before, half and full, and takes the trained voice only when its words stay clear and it is measurably better. `trained.safetensors` is put into the model again for every film; no new training.

Quick way without training: `speak.py record PAGE.ipynb`, one short file for each of `bn_calm`, `en_calm`, `_lively`, `_sad`, `_whisper`. **The clone copies mood, level and room of its samples**, trained or not.

## For every film
1. Write `Projects/FILM/narration.txt`, one or two sentences in a line:
```
# a comment
[calm] রাতের আকাশে যে তারাগুলো আমরা দেখি, তাদের আলো অনেক পুরোনো।
[amazed] Just imagine! Eighty six billion nerve cells!

[whispers] চুপ করে শোনো।
[pause 2]
Plain words without a feeling.
```
   An empty line is a longer breath. The language is found from the letters. Feelings: calm serious amazed excited happy cheerful surprised curious sad worried tired crying nervous scared fearful angry shouting whispers whispering softly loudly laughs sighs. `[laughs]` and `[sighs]` may also stand inside a line.
2. `speak.py page Projects/FILM/narration.txt --voice NAME` checks the script and writes `narration_page.ipynb`. The owner opens it in Colab, chooses the L4 card, runs it (with a trained voice it asks for `Voices/NAME/trained.safetensors`), listens and puts `narration.zip` into the film folder. Every line has five tries (`--takes 8` at most). `judge.py` listens to each one (words, melody, speed) and proposes the liveliest clear one; `finish.py` gives them all the finishing step. The untouched sound is `KEY_TRY.raw.flac`.
3. `speak.py back Projects/FILM narration.zip` chooses the best try of each line and writes `narration.wav`, `narration.srt`, `narration_times.json` and the voice with its rights into `sound.json`. The owner prefers another try: `speak.py back Projects/FILM --take 12=2 15=1`.
4. Changed lines: run `page` again. Only new or changed lines are made. `--lines 4,12` makes more tries of these.
5. Then pictures and sound as always. Exact word times: `scripts/srt_sync.py`.

## Finishing step
Owner, 2026-12-25, about the first trained voice: too calm, distorted, not energetic, not clear. Measured: words right, but the clone is 6 dB weaker above 1.5 kHz than the recording, 12 % slower, melody flatter; no overload. So `finish.py` brightens (at most 7 dB), widens the melody (x 1.25), speeds up (8 %), evens the loudness. Settings of a voice: `finish` in `Voices/NAME/voice.json` (`on`, `lively` 0 to 1.5, `tone` = fixed gains, so later lines fit). Sad and whispered lines are left calm. Alone, for one file: `finish.py IN OUT.wav --lively 1`. It cannot act a feeling.

## What helps
- For the delivery of the goal write like speech: the common wrong idea first, a real question, a short line, then the answer. `[curious]`, `[amazed]` only at the turning points; most lines plain.
- Feelings are "best effort" of the tool: few, clear feelings, and words that carry the feeling themselves. Neutral lines need no word.
- Write foreign names and English words inside Bengali in Bengali letters. Numbers and dates are read out by the tool; write difficult ones in words.
- Lines with one or two words are unsure. The score of a try measures words, likeness, melody, speed and a clean end, not beauty: a person listens to every line, above all in Bengali.

## Rights
Only the owner's voice, or a person's written permission. The licence word is `CLONED VOICE` with `proof`; `speak.py` writes both. Paste the credit: the makers ask that listeners are told. Rules of YouTube and the EU: `sound/SOUND_LICENCES.md`. `Voices` and the pages hold voice samples: never share or publish them.

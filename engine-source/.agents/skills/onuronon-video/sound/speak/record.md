# Quick voice from a few short samples, without training
**Use only your own voice, or the voice of a person who gave written permission for commercial AI use.** Colab does not allow deepfakes.

The cloned voice copies the sound of the room and the mood of each sample. Use a good microphone, 15 to 20 cm away, in a quiet room with curtains or a carpet. Read as you want the film to sound. A trained voice is better: `speak.py train`. You only upload files here.

1. Menu **Runtime**, then **Change runtime type**, then **L4 GPU**, then **Save**.
2. Run Step 1.
3. Run Step 2 **once for every sample**: choose language and mood, run it, upload the file with that text, then change the choice and run it again. "Calm" is needed in each language you use. The others make the feelings stronger.
4. Run Step 3 and listen. Repeat a sample if you do not like the result.
5. Run Step 4. It saves `voice.zip` on your computer.
6. Menu **Runtime**, then **Disconnect and delete runtime**.

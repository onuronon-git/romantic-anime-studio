# Train the narrator on your recordings
**Use only your own voice, or the voice of a person who gave written permission for commercial AI use.** Colab does not allow deepfakes. There is no live recording here: you only upload files.

You need a recording of the reading script. **Any part of it is enough**: about 25 lines (2 minutes) in one language for a gentle training, 60 lines (6 minutes) for the full one. One or several files. You can add more later.

1. Menu **Runtime**, then **Change runtime type**, then **L4 GPU**, then **Save**.
2. Run Step 1.
3. Run Step 2, tick the permission box and choose your files. **If Claude checked your recording already, choose only `training.zip`**; that is faster. Otherwise choose the recordings. You may have stopped, repeated or left half sentences: these are cut out, and the sound is cleaned. This takes about as long as half of the recording. Unclear lines are listed; lines that you did not read do not matter. For big files it is faster to open the folder symbol on the left and drop them into the folder `recordings`, then run Step 2 and press Cancel.
4. Run Step 3. It trains, then speaks lines it has never seen: before and after.
5. Listen, then run Step 4. It saves `voice.zip`.
6. Menu **Runtime**, then **Disconnect and delete runtime**, so that no more units are used.

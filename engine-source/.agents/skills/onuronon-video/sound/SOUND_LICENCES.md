# Sound licences, sources and credits

State: 2026-12-24. Written with care from the licence texts, but this is not legal advice. Licences of websites change: read them again before a large release.

## In short

- Everything that the sound engine brings with it is free for films that earn money, on YouTube and on Facebook. No credit is a duty.
- The engine stops before the export when a voice, a music file or a clip has no licence that allows it.
- Every finished film gets three files: `rights.md` (the proof, keep it), `credits.txt` (paste it under the film) and `report.json`.
- The weak point is nearly always the **voice**, not the sound. See the table of voices.

## Which licence allows what

| Licence | In a film that earns money | Credit | YouTube | Facebook | What to watch |
|---|---|---|---|---|---|
| CC0 1.0 | **yes** | not needed | yes | yes | Do not claim that the author supports your film. Trademarks and the rights of people who can be recognised are not covered. |
| Public domain | **yes** | not needed | yes | yes | Check that the recording itself is free, not only the old music in it: a new recording of Bach has its own rights. |
| Own work | **yes** | not needed | yes | yes | Other people whose voice is heard must have agreed. |
| Bought or written permission | **yes** | not needed | yes | yes | Keep the receipt. Write where it is in the field "proof". |
| CC BY | **yes** | duty | yes | yes | The credit is a duty: title, author, link, licence and "changed" if you changed it. Without it the right to use it ends. |
| YouTube Audio Library | **yes** | not needed | yes | no | YouTube promises nothing for Facebook or other places. |
| Sonniss GDC sounds | **yes** | not needed | yes | yes | Never pass the sounds on as sounds, never use them to train AI. Not part of this library. |
| MiniMax voice, paid plan | **yes** | not needed | yes | yes | The general terms say "personal, non-commercial use only". A voice made with the free plan must not be used in a film that earns money. A copied voice needs the consent of the person. |
| Cloned voice (narrator of this engine) | **yes** | duty | yes | yes | Only your own voice, or a written permission for commercial AI use. The makers ask you to tell listeners that the voice is synthetic: paste the credit. YouTube asks for no AI label when you clone your own voice; another person's voice can need one. In the European Union a cloned voice that sounds real can need a clear notice at the beginning. |
| CC BY-SA (share alike) | **no** | duty | no | no | Because sound that runs in time with a picture makes the film an adaptation, so the whole film would have to be given away under the same licence. |
| CC BY-ND (no changes) | **no** | does not matter | no | no | Because using it in time with a picture counts as a change, and changes may not be published. |
| Any NC licence (not commercial) | **no** | does not matter | no | no | Because it forbids use that earns money, also through advertising. |
| MiniMax voice, free plan | **no** | does not matter | no | no | Because the terms of the service say personal, non-commercial use only; make it again with a paid plan, then write MINIMAX PAID and the proof. |
| Edge read-aloud voices (edge-tts) | **no** | does not matter | no | no | Because using them without an Azure Speech account may break the terms of Microsoft; the same voices are cleared through a paid Azure account (then write LICENSED and the proof). |

## Voices

| Voice | For films that earn money | Write in sound.json | Note |
|---|---|---|---|
| Your own recorded voice | **yes** | `OWN` | The safest choice, also in Bengali |
| Your cloned voice (`speak.py`, Maya 2 Native), Bengali and English | **yes, with permission** | `CLONED VOICE` | Free. Rules: https://support.google.com/youtube/answer/14328491 (YouTube), https://artificialintelligenceact.eu/transparency-rules-article-50/ (EU). Written into sound.json by itself, with the proof from Voices/NAME/voice.json. https://huggingface.co/maya-research/maya2-native |
| Piper en_US-ljspeech | **yes** | `Public domain` | Free, English, runs on the computer. Trained from the beginning on public domain recordings. https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models |
| MiniMax (also the file in Voice_Sub_titles) | **only paid plan** | `MINIMAX PAID` | Check with which plan the file was made. Free plan: not for a channel that earns money. https://www.minimax.io/audio/doc/terms-of-service.html |
| Azure Speech (same voices as Edge, Bengali too) | **yes, with an Azure account** | `LICENSED` | Costs money after a free monthly amount. Read the current terms when you open the account. https://learn.microsoft.com/en-us/answers/questions/2088770/are-opensource-edge-tts-free-for-commercial-use |
| edge-tts (Andrew, Brian, Ryan, Pradeep, Nabanita) | **test only** | `EDGE` | Good for timing a draft. Replace before publishing |
| Piper en_GB-alan | **no** | not possible | Its model card keeps all rights. It is in some old demo films: do not publish those on a channel that earns money |
| Piper en_US-joe, en_US-lessac, en_US-ryan | **no** | not possible | Joe is built on the Lessac voice, whose licence forbids commercial use. Avoid every voice that was fine-tuned from Lessac |
| Kokoro (skill onetake) | **model yes, skill no** | not possible | The model is Apache 2.0, but the skill onetake is free for noncommercial use only. No Bengali |

## Where sound can come from

| Source | Allowed | Note |
|---|---|---|
| Library of this engine | **yes** | Every recording is CC0. Author and link of each one are in the list below |
| Music of this engine | **yes** | Written by rules in composer.py, played with CC0 instruments. No AI music, nobody else has rights in it |
| Calculated sounds (way B) | **yes** | Only formulas, no recording at all |
| YouTube Audio Library | **YouTube only** | Good for YouTube. For a film that also goes to Facebook use the music of this engine. https://support.google.com/youtube/answer/3376882 |
| Freesound.org, by hand | **look at each sound** | CC0: free. CC BY: with credit. CC BY-NC: no. The automatic interface of the site is free only for non-commercial use, so this engine does not use it. https://freesound.org/help/faq/ |
| Sonniss GDC packs | **yes, with care** | Allowed in films, never pass the files on, strict words about AI. Not used here. https://sonniss.com/gdc-bundle-license/ |
| Songs from streaming, films, other channels | **no** | Also not for a few seconds |

## Before you publish

1. Run `python .agents/skills/onuronon-video/sound/sound.py rights Projects/FILM/sound.json`. It must say CLEARED.
2. Open `rights.md` beside the finished sound and read the lines of voice, music and clips.
3. Paste `credits.txt` into the description, together with the picture credits of the film.
4. Keep `rights.md` with the film. If a platform claims a sound by mistake, dispute it with the link in that file.
5. A recording in which a person can be recognised needs the consent of that person, whatever the licence says.

## Every recording in the library

912 files from 199 sources. The labels were set by the people who uploaded them. The collection FSD50K, through which the single sounds were fetched, is described at https://zenodo.org/records/4060432 (its list is CC BY 4.0: Fonseca, Favory, Pons, Font, Serra; only clips marked CC0 were taken).

| Used for | Title | Author | Licence | Link |
|---|---|---|---|---|
| music: 5 instruments | Versilian Community Sample Library | Versilian Studios and others | CC0 1.0 | https://github.com/sgossner/VCSL |
| music: 13 instruments | VSCO 2 Community Edition | Versilian Studios | CC0 1.0 | https://github.com/sgossner/VSCO-2-CE |
| aircraft | Planes Idle | cliftonmcarlson | CC0 1.0 | https://freesound.org/s/251967/ |
| aircraft | Idle F-22 Jet Plane.flac | qubodup | CC0 1.0 | https://freesound.org/s/187734/ |
| applause | cheering and clapping crowd 1 | AlaskaRobotics | CC0 1.0 | https://freesound.org/s/221568/ |
| applause | Medium Crowd Clapping 1 | jentlemen | CC0 1.0 | https://freesound.org/s/432330/ |
| applause | Medium Crowd Clapping 6 | jentlemen | CC0 1.0 | https://freesound.org/s/432333/ |
| applause | Pleased Crowd.flac | qubodup | CC0 1.0 | https://freesound.org/s/182825/ |
| bark | LBS_FX DOG Small Alert Bark001.wav | LittleBigSounds | CC0 1.0 | https://freesound.org/s/163459/ |
| bark | one bark of a poodle dog | fabiopx | CC0 1.0 | https://freesound.org/s/170015/ |
| bark | Small Dog Barking | michorvath | CC0 1.0 | https://freesound.org/s/270586/ |
| bark | Dog Barking | Jace | CC0 1.0 | https://freesound.org/s/155312/ |
| bark | Dog Bark.wav | TOC1 | CC0 1.0 | https://freesound.org/s/364662/ |
| bark | Animal - Dog, Retriever (Teen) | colinpoh | CC0 1.0 | https://freesound.org/s/146343/ |
| bees | humlor i trädgården | straget | CC0 1.0 | https://freesound.org/s/401194/ |
| bell | Church Clock Strikes 1.wav | JarredGibb | CC0 1.0 | https://freesound.org/s/219047/ |
| bell | Church Clock Strikes 2.wav | JarredGibb | CC0 1.0 | https://freesound.org/s/219051/ |
| bicycle | BIKE CHAIN - 2 | SamuelGremaud | CC0 1.0 | https://freesound.org/s/426732/ |
| birds | Forest Birds singing | Maxyspb | CC0 1.0 | https://freesound.org/s/427085/ |
| birds | birds.wav | romabelenya | CC0 1.0 | https://freesound.org/s/392635/ |
| birds | Birds Chirping.wav | Lizardhood | CC0 1.0 | https://freesound.org/s/427040/ |
| birds | Birds in action.wav | straget | CC0 1.0 | https://freesound.org/s/404453/ |
| bodyfall | Body fall_04.wav | Adam_N | CC0 1.0 | https://freesound.org/s/346692/ |
| bodyfall | Body fall_03.wav | Adam_N | CC0 1.0 | https://freesound.org/s/346693/ |
| bodyfall | Body fall_02.wav | Adam_N | CC0 1.0 | https://freesound.org/s/346694/ |
| bodyfall | Body fall_01.wav | Adam_N | CC0 1.0 | https://freesound.org/s/346695/ |
| bodyfall | BodyFall.wav | 000600 | CC0 1.0 | https://freesound.org/s/187136/ |
| bubbles | bubbles fast.wav | 13henand | CC0 1.0 | https://freesound.org/s/217206/ |
| bubbles | bubbles.wav | kultkat | CC0 1.0 | https://freesound.org/s/184802/ |
| camera | Konica c35 01a.wav | hmilleo | CC0 1.0 | https://freesound.org/s/404844/ |
| camera | Camara.mp3 | sebbas414 | CC0 1.0 | https://freesound.org/s/392838/ |
| camera | Camera shutter sound.wav | TOMPARSONS | CC0 1.0 | https://freesound.org/s/425245/ |
| car_pass | MERCEDES passing slow.wav | addiofbaddi | CC0 1.0 | https://freesound.org/s/241724/ |
| car_start | Car_Start_Drive_2.wav | Duesenbert | CC0 1.0 | https://freesound.org/s/404431/ |
| cat | kitten12.wav | Department64 | CC0 1.0 | https://freesound.org/s/64007/ |
| cat | Mèo01.wav | SieuAmThanh | CC0 1.0 | https://freesound.org/s/396609/ |
| chalk | 10_psani_kridou.wav | 13GPanska_Markova_Lucie | CC0 1.0 | https://freesound.org/s/379893/ |
| chalk | writing - chalk - center 01.wav | Anthousai | CC0 1.0 | https://freesound.org/s/398491/ |
| church_bells | Churchbell 1 | derjuli | CC0 1.0 | https://freesound.org/s/426217/ |
| church_bells | Churchbell 2 | derjuli | CC0 1.0 | https://freesound.org/s/426216/ |
| clink | Empty Beer Bottles Clinking, Clanking.wav | Fugeni | CC0 1.0 | https://freesound.org/s/416288/ |
| clock | Clock Ticking | PhilllChabbb | CC0 1.0 | https://freesound.org/s/249580/ |
| clock | Clock ticking.wav | ZoeVixen | CC0 1.0 | https://freesound.org/s/417593/ |
| coins | Coin Jingle Trio | severaltimes | CC0 1.0 | https://freesound.org/s/173989/ |
| coins | Silver Quarter 3 | greenvwbeetle | CC0 1.0 | https://freesound.org/s/423339/ |
| coins | Dropping coins on the floor | davidkyoku | CC0 1.0 | https://freesound.org/s/152894/ |
| cow | Cow - Moo 4 - 96kHz.wav | JarredGibb | CC0 1.0 | https://freesound.org/s/233127/ |
| cow | Cow - Moo 6 - 96kHz.wav | JarredGibb | CC0 1.0 | https://freesound.org/s/233133/ |
| crickets | Single cricket up close | ClaudeDebussy | CC0 1.0 | https://freesound.org/s/428679/ |
| crickets | CricketFallEveningNov2011.wav | kvgarlic | CC0 1.0 | https://freesound.org/s/134772/ |
| crowd | people talking at street market | andrebola | CC0 1.0 | https://freesound.org/s/346960/ |
| crowd | People  02.wav | VKProduktion | CC0 1.0 | https://freesound.org/s/244947/ |
| crowd | Generic Crowd Noise | SoundsAreGr8 | CC0 1.0 | https://freesound.org/s/340928/ |
| door | DOOR_CLOSE_1-2.aif | mistorcaveman | CC0 1.0 | https://freesound.org/s/154717/ |
| door | door open close 01.wav | elpatronato | CC0 1.0 | https://freesound.org/s/371050/ |
| drip | Multiple_Drips_005.wav | jamesabels | CC0 1.0 | https://freesound.org/s/166958/ |
| drip | Multiple_Drips_004.wav | jamesabels | CC0 1.0 | https://freesound.org/s/166959/ |
| drip | sink_water_drip.wav | swiftoid | CC0 1.0 | https://freesound.org/s/117302/ |
| engine | engine2_idle_loop2.wav | ReadeOnly | CC0 1.0 | https://freesound.org/s/186936/ |
| engine | engine_idle_loop_1.wav | RichieMcMullen | CC0 1.0 | https://freesound.org/s/386793/ |
| engine | engine_idle_loop_2.wav | RichieMcMullen | CC0 1.0 | https://freesound.org/s/386792/ |
| explosion | Huge Explosion Part 3 - Long Crash | benjaminharveydesign | CC0 1.0 | https://freesound.org/s/366086/ |
| explosion | Explosion.wav | morganpurkis | CC0 1.0 | https://freesound.org/s/388329/ |
| explosion | Explosion_01.wav | tommccann | CC0 1.0 | https://freesound.org/s/235968/ |
| fire | Campfire 2_01.aif | bobv2 | CC0 1.0 | https://freesound.org/s/400900/ |
| fireworks | Shells1.mp3 | Mr Sensible | CC0 1.0 | https://freesound.org/s/14742/ |
| fireworks | firework_single.wav | zihengc | CC0 1.0 | https://freesound.org/s/335983/ |
| frogs | kc_animal_frog-lakeside-penticton-2013.wav | kayceemixer | CC0 1.0 | https://freesound.org/s/251495/ |
| frogs | Frogs on a summer night.MP3 | macdaddyno1 | CC0 1.0 | https://freesound.org/s/396993/ |
| gasp | Crowd gasp.wav | Adam_N | CC0 1.0 | https://freesound.org/s/324895/ |
| gasp | Gasp 1 with surprise.wav | jayfrosting | CC0 1.0 | https://freesound.org/s/333412/ |
| gasp | Gasp 3 with worry.wav | jayfrosting | CC0 1.0 | https://freesound.org/s/333399/ |
| gear | Ratchet - Stahlwille - Tighten 4 | ldezem | CC0 1.0 | https://freesound.org/s/386205/ |
| gear | Ratchet - Stahlwille - Tighten 1 | ldezem | CC0 1.0 | https://freesound.org/s/386206/ |
| gear | windingOldAlarmClock.wav | tenkism | CC0 1.0 | https://freesound.org/s/414260/ |
| glass_break | breaking_glass_mirror_Audio_Technica_MB2K.wav | gladkiy | CC0 1.0 | https://freesound.org/s/276939/ |
| glass_break | breaking glass.wav | Spankous | CC0 1.0 | https://freesound.org/s/245410/ |
| glass_break | glass-shattering-hit_01.ogg | C_Rogers | CC0 1.0 | https://freesound.org/s/203368/ |
| glass_break | Break something (ice/glass/...) | Aurelon | CC0 1.0 | https://freesound.org/s/422633/ |
| gulls | gulls.wav | 13FPanska_Krug_Antonin | CC0 1.0 | https://freesound.org/s/379082/ |
| gunshot | Single Pistol Gunshot 2.wav | morganpurkis | CC0 1.0 | https://freesound.org/s/371440/ |
| hammer | 04_hammering_into_the_anvil.wav | 14F_Panska_Dittrichova_Diana | CC0 1.0 | https://freesound.org/s/420102/ |
| hammer | 01_hammering_the_nail.wav | 14F_Panska_Dittrichova_Diana | CC0 1.0 | https://freesound.org/s/420105/ |
| helicopter | Various Helicopter Loops | qubodup | CC0 1.0 | https://freesound.org/s/162367/ |
| hey | pandora huuto1.wav | jukkis111 | CC0 1.0 | https://freesound.org/s/45603/ |
| hey | pandora huuto3.wav | jukkis111 | CC0 1.0 | https://freesound.org/s/45605/ |
| hoof_grass | Horse Galloping.wav | Max_Headroom | CC0 1.0 | https://freesound.org/s/175356/ |
| hoof_grass | Cabalgando.wav | nmarciniegasm | CC0 1.0 | https://freesound.org/s/237309/ |
| hoof_stone | Horse and Carriage.mp3 | maadmacs | CC0 1.0 | https://freesound.org/s/388391/ |
| hoof_stone | Horse Clip Clopping Downhill (stereo) | swiftoid | CC0 1.0 | https://freesound.org/s/182504/ |
| hoof_stone | Paardengetrappel.001(13).wav | kupper | CC0 1.0 | https://freesound.org/s/23500/ |
| hoof_stone | horse_arches.wav | giddykipper | CC0 1.0 | https://freesound.org/s/53488/ |
| hoof_stone | Horse walk with shoes | saeho90 | CC0 1.0 | https://freesound.org/s/345656/ |
| keyboard | Laptop Keyboard | rylandbrooks | CC0 1.0 | https://freesound.org/s/387930/ |
| keyboard | Computer keyboard typing.mp3 | Caitlin_100 | CC0 1.0 | https://freesound.org/s/365487/ |
| keyboard | Keyboard Typing | Trollarch2 | CC0 1.0 | https://freesound.org/s/331656/ |
| knock | Door Knock | Timmeh515 | CC0 1.0 | https://freesound.org/s/413270/ |
| knock | Knock_3b.wav | Adam_N | CC0 1.0 | https://freesound.org/s/144946/ |
| knock | Knock_7b.wav | Adam_N | CC0 1.0 | https://freesound.org/s/148951/ |
| knock | DOOR KNOCKING | SamuelGremaud | CC0 1.0 | https://freesound.org/s/426736/ |
| lion | lion_growls.wav | stratcat322 | CC0 1.0 | https://freesound.org/s/270383/ |
| lion | Roar.wav | waxsocks | CC0 1.0 | https://freesound.org/s/410343/ |
| machine | cardboard_factory_machine-014.wav | lagezon | CC0 1.0 | https://freesound.org/s/232882/ |
| metal | metal-hammer-hit-01.wav | Vehicle | CC0 1.0 | https://freesound.org/s/319529/ |
| metal | metal_clank.wav | vibe_crc | CC0 1.0 | https://freesound.org/s/59317/ |
| neigh | horse's whinny | Kubuzz | CC0 1.0 | https://freesound.org/s/347036/ |
| neigh | Horse_Whinny.wav | foxen10 | CC0 1.0 | https://freesound.org/s/149024/ |
| paper | crumpled papers.wav | victoriarey91 | CC0 1.0 | https://freesound.org/s/152992/ |
| paper | Paper Crumble.wav | tberger2168 | CC0 1.0 | https://freesound.org/s/405320/ |
| paper | Crumpling Newspaper.aif | settings | CC0 1.0 | https://freesound.org/s/429508/ |
| paper | Crumbling Newspaper2.aif | settings | CC0 1.0 | https://freesound.org/s/429509/ |
| phone | 8746.wav | oldbunny | CC0 1.0 | https://freesound.org/s/431669/ |
| phone | tele_Ring.wav | KeeKee | CC0 1.0 | https://freesound.org/s/389604/ |
| plane_pass | Jet Plane 8 | cliftonmcarlson | CC0 1.0 | https://freesound.org/s/251966/ |
| pour | Cup Pour | Timmeh515 | CC0 1.0 | https://freesound.org/s/413280/ |
| rain | Rain_01.wav | penetrermind | CC0 1.0 | https://freesound.org/s/405460/ |
| rain | Rain knocking on the window sill - downpour .wav | crazyadamos | CC0 1.0 | https://freesound.org/s/427549/ |
| rain | rain01.wav | BlindRainGames | CC0 1.0 | https://freesound.org/s/395937/ |
| rain | rain.wav | KleiwLinaraki | CC0 1.0 | https://freesound.org/s/418099/ |
| rain | Rainy Woods Ambience.wav | morganpurkis | CC0 1.0 | https://freesound.org/s/387225/ |
| rain | rain_tin_roof.flac | Cheeseness | CC0 1.0 | https://freesound.org/s/415236/ |
| rooster | Cocorico | cocoricosound | CC0 1.0 | https://freesound.org/s/235856/ |
| rooster | Rooster Crowing_27112016 [Processed] | cabled_mess | CC0 1.0 | https://freesound.org/s/391313/ |
| rooster | Rooster - Crow 3 - 96kHz.wav | JarredGibb | CC0 1.0 | https://freesound.org/s/233167/ |
| saw | Hand_Saw_000910_0408.wav | AlexanderChe | CC0 1.0 | https://freesound.org/s/404060/ |
| saw | handsaw-sawing-wood-01.wav | Vehicle | CC0 1.0 | https://freesound.org/s/319640/ |
| sea | sea 01.wav | hmilleo | CC0 1.0 | https://freesound.org/s/425074/ |
| sea | Furious sea-waves hit coast's rocks | theodoros_mix | CC0 1.0 | https://freesound.org/s/222468/ |
| sea | sea 03.wav | hmilleo | CC0 1.0 | https://freesound.org/s/425072/ |
| sheep | sheep_1-2.aif | ftha | CC0 1.0 | https://freesound.org/s/28326/ |
| sheep | sheep bleat sound | Garuda1982 | CC0 1.0 | https://freesound.org/s/428103/ |
| ship_horn | ship horn very close | tierrafilm@gmail.com | CC0 1.0 | https://freesound.org/s/420716/ |
| ship_horn | foghorn.mp3 | mlppeace | CC0 1.0 | https://freesound.org/s/371290/ |
| siren | siren_short.wav | UncleSigmund | CC0 1.0 | https://freesound.org/s/117121/ |
| siren | AMB_Siren_Police_Misc_Stationary_001.wav | conleec | CC0 1.0 | https://freesound.org/s/159743/ |
| splash | Water splash 6.wav | Adam_N | CC0 1.0 | https://freesound.org/s/164595/ |
| splash | Water splash 3.wav | Adam_N | CC0 1.0 | https://freesound.org/s/164592/ |
| splash | Splash_002.wav | jamesabels | CC0 1.0 | https://freesound.org/s/166966/ |
| steam | PressureCooker.wav | eduardogon | CC0 1.0 | https://freesound.org/s/383368/ |
| steam_whistle | Trainwhistle with natural delay.flac | jrosin | CC0 1.0 | https://freesound.org/s/209970/ |
| steam_whistle | Steam Whistle.wav | mike_stranks | CC0 1.0 | https://freesound.org/s/407394/ |
| step_grass | Walking_Grass.wav | jorgepotter | CC0 1.0 | https://freesound.org/s/335176/ |
| step_grass | grass footsteps fast.mp3 | DSOADigital | CC0 1.0 | https://freesound.org/s/362249/ |
| step_gravel | Footsteps_On_Rough_Gravel.wav | purplewalrus23 | CC0 1.0 | https://freesound.org/s/267499/ |
| step_gravel | Walk on a gravel.wav | 14FPanskaSilovsky_Petr | CC0 1.0 | https://freesound.org/s/419931/ |
| step_gravel | footsteps - gravel 01.wav | Anthousai | CC0 1.0 | https://freesound.org/s/398778/ |
| step_snow | Walking on Snow  | mamos2 | CC0 1.0 | https://freesound.org/s/262699/ |
| step_snow | Footsteps in snow.wav | XiiiSamples | CC0 1.0 | https://freesound.org/s/382275/ |
| step_snow | Steps on snow passing by | Aurelon | CC0 1.0 | https://freesound.org/s/422630/ |
| step_stone | Footsteps_Stone_2.wav | KieranKeegan | CC0 1.0 | https://freesound.org/s/422756/ |
| step_stone | Footsteps_Stone_4.wav | KieranKeegan | CC0 1.0 | https://freesound.org/s/422762/ |
| step_stone | Footsteps on concrete | callumgrgbrrgbrvb | CC0 1.0 | https://freesound.org/s/431902/ |
| step_stone | Footsteps on Concrete.mp3 | harrietniamh | CC0 1.0 | https://freesound.org/s/219673/ |
| step_wood | WoodType_1_Footstep_LeatherBoot.wav | monte32 | CC0 1.0 | https://freesound.org/s/405112/ |
| step_wood | WoodType_1_Footstep_Sneakers.wav | monte32 | CC0 1.0 | https://freesound.org/s/405114/ |
| step_wood | Footsteps.wav | singingmonk02 | CC0 1.0 | https://freesound.org/s/388504/ |
| stream | RIVER | SamuelGremaud | CC0 1.0 | https://freesound.org/s/411844/ |
| stream | Water Flowing Through Close Rapids 6 | Yoyodaman234 | CC0 1.0 | https://freesound.org/s/349067/ |
| stream | creek.MP3 | imagiatv | CC0 1.0 | https://freesound.org/s/412748/ |
| switch | Click | michorvath | CC0 1.0 | https://freesound.org/s/414763/ |
| switch | pressing a light toggle switch | hintringer | CC0 1.0 | https://freesound.org/s/249931/ |
| thunder | thunder1.aif | sophoclesarvanitis | CC0 1.0 | https://freesound.org/s/394071/ |
| thunder | thunder2.aif | sophoclesarvanitis | CC0 1.0 | https://freesound.org/s/394070/ |
| thunder | Thunder big (wav) | s-light | CC0 1.0 | https://freesound.org/s/427417/ |
| thunder | thunder - thunder roll 02.wav | Anthousai | CC0 1.0 | https://freesound.org/s/399326/ |
| thunder | peal of thunder close | bastipictures | CC0 1.0 | https://freesound.org/s/243778/ |
| thunder | Thunder 1 | Yoyodaman234 | CC0 1.0 | https://freesound.org/s/253953/ |
| thunder | Thunder 02 | squareal | CC0 1.0 | https://freesound.org/s/237409/ |
| thunder | 2016-10-06 Thunder Crack.wav | kingsrow | CC0 1.0 | https://freesound.org/s/361772/ |
| traffic | Autobus, rue Serpenoise, Metz.mp3 | schmutz | CC0 1.0 | https://freesound.org/s/382572/ |
| traffic | bus in traffic No fx,No eq.wav | manolispalai | CC0 1.0 | https://freesound.org/s/346610/ |
| traffic | Traffic | joaocardoso9 | CC0 1.0 | https://freesound.org/s/425077/ |
| train | Train Passing with Birdsong.wav | totalcult | CC0 1.0 | https://freesound.org/s/388569/ |
| train | psd_close.wav | hkmtrhah | CC0 1.0 | https://freesound.org/s/71242/ |
| train_horn | rocky_mtns_train_horn.wav | polymorpheva | CC0 1.0 | https://freesound.org/s/91558/ |
| train_horn | rocky_mtns_train_horn_moving.wav | polymorpheva | CC0 1.0 | https://freesound.org/s/91559/ |
| typewriter | Typewriter.mp3 | pakasit21 | CC0 1.0 | https://freesound.org/s/138049/ |
| typewriter | Typewriter keys_slow_near_mono.wav | _stubb | CC0 1.0 | https://freesound.org/s/406241/ |
| typewriter | typewriter at work.wav | NHumphrey | CC0 1.0 | https://freesound.org/s/204465/ |
| typewriter | Typewriter keys_fast_near_mono.wav | _stubb | CC0 1.0 | https://freesound.org/s/406242/ |
| whoosh | Woosh 7 | ihitokage | CC0 1.0 | https://freesound.org/s/395342/ |
| whoosh | Simple Swoosh_04.wav | s-cheremisinov | CC0 1.0 | https://freesound.org/s/402238/ |
| wings | antwerpen duiven vleugels.wav | NickPeeters | CC0 1.0 | https://freesound.org/s/415019/ |
| wings | Bird Wings.aif | TOC1 | CC0 1.0 | https://freesound.org/s/120107/ |
| wolf | wolf 2.wav | genel | CC0 1.0 | https://freesound.org/s/399186/ |
| wolf | Wolf howl | NaturesTemper | CC0 1.0 | https://freesound.org/s/398430/ |
| wood | hit - wooden 04.wav | Anthousai | CC0 1.0 | https://freesound.org/s/406270/ |
| wood | hit - wooden 03.wav | Anthousai | CC0 1.0 | https://freesound.org/s/406271/ |
| wood | hit - wooden 02.wav | Anthousai | CC0 1.0 | https://freesound.org/s/406272/ |
| wood | hit - wooden 01.wav | Anthousai | CC0 1.0 | https://freesound.org/s/406273/ |
| wood | hit - wooden 08.wav | Anthousai | CC0 1.0 | https://freesound.org/s/406274/ |
| wood | hit - wooden 07.wav | Anthousai | CC0 1.0 | https://freesound.org/s/406275/ |
| wood | hit - wooden 06.wav | Anthousai | CC0 1.0 | https://freesound.org/s/406276/ |
| wood | hit - wooden 05.wav | Anthousai | CC0 1.0 | https://freesound.org/s/406277/ |
| wood | hit - wooden 09.wav | Anthousai | CC0 1.0 | https://freesound.org/s/406278/ |
| writing | Pencil Drawing on Paper - Closer Aspect | rylandbrooks | CC0 1.0 | https://freesound.org/s/387927/ |
| zipper | zipper002.wav | Runey | CC0 1.0 | https://freesound.org/s/59803/ |
| zipper | Zipper2.wav | pagancow | CC0 1.0 | https://freesound.org/s/15414/ |
| zipper | Zipper Unzip 2 (Fast).wav | RutgerMuller | CC0 1.0 | https://freesound.org/s/51175/ |

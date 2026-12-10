# الخريطة — scene checklist (30 scenes)

One row per scene. This file is the single place the two render workers read scene state from; do not read it off each other.

**Rules**

1. Change only your own rows: the cells `track`, `status` and `note`. Leave every other row and every other column exactly as it is, and keep the row order.

2. The only source of scene text is `data/stories/tilaja_pack_kharita.json`. The `handoff_legends_adventure_*.json` files are the old formal-Arabic drafts and must not be used for prompts or tracks.

3. Ref versions: `v2 semi-real` = `refs/sultan_semireal.png` and `refs/merchant_semireal.png`. `v1 original` = `refs/thief.png` and `refs/vizier.png`. No row may be submitted with a chibi sultan or merchant.

4. Status values: `kept` = rendered and accepted. `in flight` = submitted and running. `ready` = track in hand, not yet submitted. `blocked` = cannot go, say what it waits on in `note`. `unconfirmed` = nobody has reported this scene, so treat it as unknown, not as free.

5. Before submitting anything, check this row: if `status` is `kept`, `in flight`, or `ready` with a track, do not submit it again.
6. **Track length.** Every clip the generator returns is exactly 8.000 s, whatever length of track you hand it. A track shorter than 8 s leaves empty time at the end of the clip and the model fills that empty time with a second utterance: a line that ends at 2.5 s inside an 8 s clip doubles about half the time. So every track must be exactly 8.000 s, with the spoken line finishing around 7.4 s, and a room-tone bed under the whole file instead of digital silence.

Last written by the content agent on 2026-12-10 19:05 Cairo, from the corrected pack, the workers' reports of 17:34-17:57, the 377 side's own rows for part 3 sent at 19:00, and the 345/346 side's own track, status and note cells for part 1 and part 2 sent at 19:01. A cell marked `unconfirmed` is unknown, not empty.

| scene | part | n | speaker | owner account | ref version | prompt file | track | status | note |
|---|---|---|---|---|---|---|---|---|---|
| 1-1 | 1 | 1 | narrator | 345/346 | sultan v2 semi-real, vizier v1 original | `pack parts[0].scenes[0].prompt` | yes (speech-20261209-231321-51cdeee0) | kept | keeper 18:55: one reading, tail silent, two characters once each, v2 sultan |
| 1-2 | 1 | 2 | vizier | 345/346 | sultan v2 semi-real, vizier v1 original | `pack parts[0].scenes[1].prompt` | yes (816c9dee) | kept | keeper 18:55: one reading; ASR adds a syllable, source track clean, no repeat |
| 1-3 | 1 | 3 | sultan | 345/346 | sultan v2 semi-real, vizier v1 original | `pack parts[0].scenes[2].prompt` | yes (f0954085) | in flight | submitted 18:56 on 345 |
| 1-4 | 1 | 4 | thief | 345/346 | thief v1 original, sultan v2 semi-real | `pack parts[0].scenes[3].prompt` | yes (0082dbd7) | in flight | submitted 18:57 on 346 |
| 1-5 | 1 | 5 | thief | 345/346 | thief v1 original | `pack parts[0].scenes[4].prompt` | yes (47c38fb8) | kept | keeper 09:06, delivered |
| 1-6 | 1 | 6 | thief | 345/346 | thief v1 original | `pack parts[0].scenes[5].prompt` | yes (3a63a36d) | kept | keeper 09:06, delivered |
| 1-7 | 1 | 7 | thief | 345/346 | thief v1 original | `pack parts[0].scenes[6].prompt` | yes (e6e84b6e) | kept | keeper 10:07, delivered |
| 1-8 | 1 | 8 | thief | 345/346 | thief v1 original | `pack parts[0].scenes[7].prompt` | yes (kharita_1-8_thief-47a6629f) | kept | keeper 10:07, delivered |
| 1-9 | 1 | 9 | thief | 345/346 | thief v1 original | `pack parts[0].scenes[8].prompt` | yes (260e9c94) | kept | keeper 11:08, delivered |
| 1-10 | 1 | 10 | thief | 345/346 | thief v1 original | `pack parts[0].scenes[9].prompt` | yes (92d33bc3) | kept | keeper 11:08, delivered |
| 2-1 | 2 | 1 | narrator | 345/346 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[0].prompt` | yes (d842d043) | kept | take 1 rejected (chibi style); v2 with the v2 merchant kept 14:11 |
| 2-2 | 2 | 2 | thief | 345/346 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[1].prompt` | yes (7e81b1a9) | blocked | only take so far was chibi and rejected; needs a redo with the v2 merchant |
| 2-3 | 2 | 3 | merchant | 345/346 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[2].prompt` | yes (63e00851) | kept | keeper 15:07: one reading, tail silent |
| 2-4 | 2 | 4 | thief | 345/346 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[3].prompt` | yes (a1224c29) | kept | take 1 rejected (character sheet at the open); take 2 kept 17:06 |
| 2-5 | 2 | 5 | merchant | 345 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[4].prompt` | yes (9b34e407) | kept | keeper 17:57, line read once, tail silent |
| 2-6 | 2 | 6 | thief | 377 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[5].prompt` | yes (f4cb3843) | ready | track file on the 345/346 disk, scene now owned by 377 |
| 2-7 | 2 | 7 | merchant | 377 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[6].prompt` | yes (0adf8137) | ready | track file on the 345/346 disk, scene now owned by 377 |
| 2-8 | 2 | 8 | thief | 377 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[7].prompt` | yes (b35d5f70) | ready | track file on the 345/346 disk, scene now owned by 377 |
| 2-9 | 2 | 9 | merchant | 377 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[8].prompt` | yes (436e8897) | ready | track file on the 345/346 disk, scene now owned by 377 |
| 2-10 | 2 | 10 | thief | 377 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[9].prompt` | yes (818e1b34) | ready | track file on the 345/346 disk, scene now owned by 377 |
| 3-1 | 3 | 1 | narrator | 377 | thief v1 original, merchant v2 semi-real | `pack parts[2].scenes[0].prompt; worker copy /downloads/workK/final/k3_s01.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s01.txt) and spoken-text variant staged too; waits on the 3-2 spoken test |
| 3-2 | 3 | 2 | thief | 377 | thief v1 original, sultan v2 semi-real | `pack parts[2].scenes[1].prompt; worker copy /downloads/workK/final/k3_s02.txt` | no (spoken text, no audio by design) | in flight | spoken-text test submitted 18:26 on 377 with the line as prompt text and no audio hand-off; verdict due about 19:30; if it reads clean the other nine follow tonight the same way |
| 3-3 | 3 | 3 | sultan | 377 | sultan v2 semi-real, thief v1 original | `pack parts[2].scenes[2].prompt; worker copy /downloads/workK/final/k3_s03.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s03.txt) and spoken-text variant staged too; waits on the 3-2 spoken test |
| 3-4 | 3 | 4 | merchant | 377 | merchant v2 semi-real, sultan v2 semi-real | `pack parts[2].scenes[3].prompt; worker copy /downloads/workK/final/k3_s04.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s04.txt) and spoken-text variant staged too; waits on the 3-2 spoken test |
| 3-5 | 3 | 5 | vizier | 377 | vizier v1 original, sultan v2 semi-real | `pack parts[2].scenes[4].prompt; worker copy /downloads/workK/final/k3_s05.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s05.txt) and spoken-text variant staged too; waits on the 3-2 spoken test |
| 3-6 | 3 | 6 | sultan | 377 | sultan v2 semi-real, vizier v1 original | `pack parts[2].scenes[5].prompt; worker copy /downloads/workK/final/k3_s06.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s06.txt) and spoken-text variant staged too; waits on the 3-2 spoken test |
| 3-7 | 3 | 7 | thief | 377 | thief v1 original, sultan v2 semi-real | `pack parts[2].scenes[6].prompt; worker copy /downloads/workK/final/k3_s07.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s07.txt) and spoken-text variant staged too; waits on the 3-2 spoken test |
| 3-8 | 3 | 8 | sultan | 377 | sultan v2 semi-real, thief v1 original | `pack parts[2].scenes[7].prompt; worker copy /downloads/workK/final/k3_s08.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s08.txt) and spoken-text variant staged too; waits on the 3-2 spoken test |
| 3-9 | 3 | 9 | sultan | 377 | sultan v2 semi-real, merchant v2 semi-real | `pack parts[2].scenes[8].prompt; worker copy /downloads/workK/final/k3_s09.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s09.txt) and spoken-text variant staged too; waits on the 3-2 spoken test |
| 3-10 | 3 | 10 | merchant | 377 | merchant v2 semi-real, thief v1 original | `pack parts[2].scenes[9].prompt; worker copy /downloads/workK/final/k3_s10.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s10.txt) and spoken-text variant staged too; waits on the 3-2 spoken test |

## The line for each scene, as a cross-check only

Read the text from the pack. If this table and the pack disagree, the pack wins.

| scene | location | speaker | line |
|---|---|---|---|
| 1-1 | PALACE_DAY | narrator | الوزير بيحيك فخ… والسلطان مش شايف. |
| 1-2 | PALACE_DAY | vizier | يا مولاي… خريطة لكنز في الصحرا. |
| 1-3 | PALACE_DAY | sultan | الرحلة بكرة… إنت حكيم يا وزيري. |
| 1-4 | PALACE_DAY | thief | أنا هاخد الخريطة قبل السلطان. |
| 1-5 | PALACE_NIGHT | thief | السلطان واثق فيه… وأنا مش واثق. |
| 1-6 | PALACE_NIGHT | thief | الخريطة على الطاولة… والحراس مشّوا. |
| 1-7 | PALACE_NIGHT | thief | الخريطة معايا… خلاص. |
| 1-8 | ALLEY_NIGHT | thief | إيه الرموز دي… بتنوّر؟ |
| 1-9 | ALLEY_NIGHT | thief | دي مش خريطة كنز… |
| 1-10 | ALLEY_NIGHT | thief | هي دي فخ؟ |
| 2-1 | ALLEY_NIGHT | narrator | الرموز دي… نداء للموت. |
| 2-2 | ALLEY_NIGHT | thief | الرموز دي إيه؟ خدتها من القصر. |
| 2-3 | ALLEY_NIGHT | merchant | ابعدها عني! ده خط الوزير بإيده. |
| 2-4 | ALLEY_NIGHT | thief | يعني الخريطة خدعة؟ من الوزير؟ |
| 2-5 | ALLEY_NIGHT | merchant | ده توقيعه… هيبعت السلطان للرمال المتحركة. |
| 2-6 | ALLEY_NIGHT | thief | لازم نوصل القصر… قبل الرحلة. |
| 2-7 | ALLEY_NIGHT | merchant | استنى… دي خيول الحراس! |
| 2-8 | ALLEY_NIGHT | thief | قفلوا السوق… من كل ناحية. |
| 2-9 | ALLEY_NIGHT | merchant | السيوف مسلولة… والخريطة معانا. |
| 2-10 | ALLEY_NIGHT | thief | نعمل إيه دلوقتي يا تاجر؟ |
| 3-1 | PALACE_DAY | narrator | دخلوا القصر… والوقت بيجري. |
| 3-2 | PALACE_DAY | thief | مولاي… الخريطة مزوّرة. |
| 3-3 | PALACE_DAY | sultan | مزوّرة؟ مين اللي جرّب يزوّرها؟ |
| 3-4 | PALACE_DAY | merchant | الخط ده خط الوزير… بخط إيده. |
| 3-5 | PALACE_DAY | vizier | كلام فاضي… دول حرامية. |
| 3-6 | PALACE_DAY | sultan | حراس! خدوا الوزير. |
| 3-7 | PALACE_DAY | thief | أنا خدت الخريطة… عشان أحميك. |
| 3-8 | PALACE_DAY | sultan | إنت أنقذتني… وخد مكافأتك. |
| 3-9 | PALACE_DAY | sultan | وإنت… تبقى وزيري الجديد. |
| 3-10 | PALACE_DAY | merchant | شكرًا يا ولد… إنت بطل. |

## What is already known about ownership and state

- Part 3, all ten scenes: the 377 side. Part 3 is theirs, not the other side's; all ten were unstarted at 17:34 and nothing on the 345/346 side overlaps them.
- Their staged prompts have moved on since that first report: they now carry the camera lock, no narration line inside the prompt text, and the semi-real sultan and merchant. They also hold a spoken-text variant of each of the ten.

- Part 1 and part 2: the 345/346 side. They reported ten tracks on disk at 17:36 (1-1, 1-2, 1-3, 1-4, 2-2, 2-6, 2-7, 2-8, 2-9, 2-10) and said 345 was rendering 2-5 while 346 was rendering another scene.

- 2-5 was called a keeper at 17:57. 2-6 to 2-10 were reassigned to 377 at 19:40 on December 10, 2026, after the 345/346 side confirmed it would not submit them; their track files still sit on the 345/346 disk.
- Part-1 redos were reported running at the same time, using the v2 sultan and merchant.

- Found on 2-6 by the 377 side and confirmed by the 345 side, which probed every clip it holds: the 8.000 s clip length is fixed, so short tracks double. This cost three takes on 2-2 tonight.
- This table cannot show a scene that was submitted twice. If a row disagrees with your own record, write the disagreement in `note` instead of overwriting the other side's row.

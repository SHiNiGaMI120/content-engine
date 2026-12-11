# الخريطة — scene checklist (30 scenes)

One row per scene. This file is the single place the two render workers read scene state from; do not read it off each other.

**Rules**

1. Change only your own rows: the cells `track`, `status` and `note`. Leave every other row and every other column exactly as it is, and keep the row order.

2. The only source of scene text is `data/stories/tilaja_pack_kharita.json`. The `handoff_legends_adventure_*.json` files are the old formal-Arabic drafts and must not be used for prompts or tracks.

3. Ref versions: `v2 semi-real` = `refs/sultan_semireal.png` and `refs/merchant_semireal.png`. `v1 original` = `refs/thief.png` and `refs/vizier.png`. No row may be submitted with a chibi sultan or merchant.

4. Status values: `kept` = rendered and accepted. `in flight` = submitted and running. `ready` = track in hand, not yet submitted. `rejected` = a take was judged and refused, so the row needs a new take, say what was wrong in `note`. `blocked` = cannot go, say what it waits on in `note`. `unconfirmed` = nobody has reported this scene, so treat it as unknown, not as free.

5. Before submitting anything, check this row: if `status` is `kept`, `in flight`, or `ready` with a track, do not submit it again.
6. **Track length.** Every track is exactly 8.000 s. The line starts at about 0.2 s and is finished by about 2.8 s, and the rest of the clip carries the room-tone bed: never digital silence, and never a long silent lead before the line. A long lead makes the model invent speech before the line, which is what killed 2-6.
7. **No deep hole in the bed.** No 100 ms window after the line may fall below about -40 dB mean. A deep hole in the bed is what the model fills: both 2-10 takes invented speech in the same 3.7 to 4.75 s window, which was the quietest stretch of the track. In practice the room-tone file is not steady (its 100 ms windows run from -18 to -66 dBFS), so a bed dropped a fixed number of dB under the voice still leaves holes. Cut the bed from its steadiest 300 ms and level that loop until the quietest 100 ms window of the finished track reads about -38 dBFS. Checked on three real takes (2-7, p2 s01, p3 s06): exactly 8.000 s, quietest window -38.0 dBFS, peak -2.4 to -4.9 dBFS.

8. **Silence is not the trigger, and a clean bed is not the cure.** A track that hard-cuts into digital silence makes the model invent speech: 2-6 ran 2.585 s of voice and then 4.915 s of exact zeros and produced a second invented utterance echoing the line's own ending. But filling the hole does not fix it either: a second take on a continuous room-tone bed at -38 dBFS, no seam and no zeros anywhere, still invented speech in bursts from 4.4 to 6.9 s. So do not spend more work building beds to prevent invention. Rules 6 and 7 are about how the track sounds, not a cure for this.

9. **Invented speech in the site's audio is not a reject. The picture is what we check.** If the character's mouth or mask does not animate outside our line's window, keep the take and lay our own track over the whole eight seconds. The site's audio does not have to be the audio. 2-6 was saved this way with no extra quota: video stream copied bit for bit, our wav over it as AAC 192k, then the three-part audio check on the finished file.

   Proof method for any take like this: crop the mouth region, measure mean absolute frame-to-frame difference per stretch, and compare the speaking window against the idle stretches. 2-6 measured 11.40 mean over the line, 4.01 and 5.84 in the two quiet stretches and 0.64 at the tail. Anything near the idle number means no speech animation, so the take is usable.

Last written by the content agent on 2026-12-11 07:42 Cairo, from the corrected pack, the workers' reports of 17:34-17:57, the 377 side's own rows for part 3 sent at 19:00, the 345/346 side's own track, status and note cells for part 1 and part 2 sent at 19:01, the 02:55 December 11 reconciliation (keepers on 2-7 and 2-9, retakes on 2-8 and 2-10, part 1 closed, rule 6 corrected, spoken-text test dropped), the 03:50 verdicts (2-8 kept with a 4.5 s trim, 2-10 take 2 rejected and take 3 in flight, rule 7 on deep holes in the bed), and the 07:41 findings: rules 8 and 9, and 2-6 kept by laying our own track over the site audio. A cell marked `unconfirmed` is unknown, not empty.

| scene | part | n | speaker | owner account | ref version | prompt file | track | status | note |
|---|---|---|---|---|---|---|---|---|---|
| 1-1 | 1 | 1 | narrator | 345/346 | sultan v2 semi-real, vizier v1 original | `pack parts[0].scenes[0].prompt` | yes (speech-20261209-231321-51cdeee0) | kept | keeper 18:55: one reading, tail silent, two characters once each, v2 sultan |
| 1-2 | 1 | 2 | vizier | 345/346 | sultan v2 semi-real, vizier v1 original | `pack parts[0].scenes[1].prompt` | yes (816c9dee) | kept | keeper 18:55: one reading; ASR adds a syllable, source track clean, no repeat |
| 1-3 | 1 | 3 | sultan | 345/346 | sultan v2 semi-real, vizier v1 original | `pack parts[0].scenes[2].prompt` | yes (f0954085) | kept | keeper: part 1 closed, 1-1 to 1-4 all keepers |
| 1-4 | 1 | 4 | thief | 345/346 | thief v1 original, sultan v2 semi-real | `pack parts[0].scenes[3].prompt` | yes (0082dbd7) | kept | keeper: part 1 closed, 1-1 to 1-4 all keepers |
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
| 2-6 | 2 | 6 | thief | 377 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[5].prompt` | yes (f4cb3843) | kept | keeper: the site audio invented a second utterance (2.585 s of voice, then 4.915 s of exact zeros), so it is replaced. Video stream copied bit for bit, our wav over the whole 8 s as AAC 192k, three-part audio check on the finished file. Mouth proof: 11.40 mean frame difference over the line against 4.01 and 5.84 in the two quiet stretches, 0.64 at the tail, so no speech animation outside our window |
| 2-7 | 2 | 7 | merchant | 345 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[6].prompt` | yes (0adf8137) | kept | keeper: delivered by 345 at 00:32, merchant's line once, frame held |
| 2-8 | 2 | 8 | thief | 345 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[7].prompt` | yes (b35d5f70) | kept | v1 trimmed to 4.5 s. The guard enters at the right edge from 2.4 s and is kept on purpose, because a spear at the frame edge supports the line about the market being sealed from every side. v2 rejected: both characters leave frame at 3 s. |
| 2-9 | 2 | 9 | merchant | 377 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[8].prompt` | yes (436e8897) | kept | keeper 00:07 on 377 |
| 2-10 | 2 | 10 | thief | 377 | thief v1 original, merchant v2 semi-real | `pack parts[1].scenes[9].prompt` | yes (818e1b34) | in flight | take 1 rejected 01:18: camera drift and an invented "Take a seat" after the line. Take 2 rejected 03:50, again invented speech, in the same 3.7 to 4.75 s window. Take 3 in flight at 04:30 with a rebuilt track and a revised prompt |
| 3-1 | 3 | 1 | narrator | 377 | thief v1 original, merchant v2 semi-real | `pack parts[2].scenes[0].prompt; worker copy /downloads/workK/final/k3_s01.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s01.txt); waits on its own track, part 3 uses our own tracks |
| 3-2 | 3 | 2 | thief | 377 | thief v1 original, sultan v2 semi-real | `pack parts[2].scenes[1].prompt; worker copy /downloads/workK/final/k3_s02.txt` | no | blocked | spoken-text test dropped: part 3 uses our own tracks, so this row waits on its own track like the rest |
| 3-3 | 3 | 3 | sultan | 377 | sultan v2 semi-real, thief v1 original | `pack parts[2].scenes[2].prompt; worker copy /downloads/workK/final/k3_s03.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s03.txt); waits on its own track, part 3 uses our own tracks |
| 3-4 | 3 | 4 | merchant | 377 | merchant v2 semi-real, sultan v2 semi-real | `pack parts[2].scenes[3].prompt; worker copy /downloads/workK/final/k3_s04.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s04.txt); waits on its own track, part 3 uses our own tracks |
| 3-5 | 3 | 5 | vizier | 377 | vizier v1 original, sultan v2 semi-real | `pack parts[2].scenes[4].prompt; worker copy /downloads/workK/final/k3_s05.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s05.txt); waits on its own track, part 3 uses our own tracks |
| 3-6 | 3 | 6 | sultan | 377 | sultan v2 semi-real, vizier v1 original | `pack parts[2].scenes[5].prompt; worker copy /downloads/workK/final/k3_s06.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s06.txt); waits on its own track, part 3 uses our own tracks |
| 3-7 | 3 | 7 | thief | 377 | thief v1 original, sultan v2 semi-real | `pack parts[2].scenes[6].prompt; worker copy /downloads/workK/final/k3_s07.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s07.txt); waits on its own track, part 3 uses our own tracks |
| 3-8 | 3 | 8 | sultan | 377 | sultan v2 semi-real, thief v1 original | `pack parts[2].scenes[7].prompt; worker copy /downloads/workK/final/k3_s08.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s08.txt); waits on its own track, part 3 uses our own tracks |
| 3-9 | 3 | 9 | sultan | 377 | sultan v2 semi-real, merchant v2 semi-real | `pack parts[2].scenes[8].prompt; worker copy /downloads/workK/final/k3_s09.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s09.txt); waits on its own track, part 3 uses our own tracks |
| 3-10 | 3 | 10 | merchant | 377 | merchant v2 semi-real, thief v1 original | `pack parts[2].scenes[9].prompt; worker copy /downloads/workK/final/k3_s10.txt` | no | blocked | no track yet; audio-shaped prompt staged (k3_s10.txt); waits on its own track, part 3 uses our own tracks |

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

- 2-5 was called a keeper at 17:57. 2-6 to 2-10 were reassigned to 377 at 19:40 on December 10, 2026, after the 345/346 side confirmed it would not submit them; their track files still sit on the 345/346 disk. On December 11 the split moved again: 2-7 and 2-8 are back on 345, while 2-6, 2-9 and 2-10 stay on 377.
- Part-1 redos were reported running at the same time, using the v2 sultan and merchant.
- As of 07:41 on December 11: part 2 is complete except 2-10, which is still running on take 3. 2-6 is a keeper under rule 9.

- Found on 2-6 by the 377 side and confirmed by the 345 side, which probed every clip it holds: the 8.000 s clip length is fixed, so a track that leaves empty time gets filled by the model. It cost three takes on 2-2 (a line finishing early doubled at the end) and it killed 2-6 (a long silent lead made the model speak before the line). The fix is rule 6 as corrected: line at about 0.2 s, finished by about 2.8 s, bed under the rest.
- This table cannot show a scene that was submitted twice. If a row disagrees with your own record, write the disagreement in `note` instead of overwriting the other side's row.

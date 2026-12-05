# Hypotheticool Short formats

Every Short is one of five formats. Store the format in the topic JSON as `"format": "story" | "mystery" | "what-if" | "would-you-rather" | "pick-a-scenario"`. **story** = a cartoon-cast science story (STORY MODE below); **mystery** = an original fictional mystery story (MYSTERY MODE below, the user's 3rd reference); the other three are **fact videos** (HOUSE STYLE, no cast needed). Older topic files with no `format` field count as `what-if`.

## Rotation (Shorts only; the weekly long video is always What If)
Repeat this 4-step cycle (2026-12-05, user's choice after the view drop): **would-you-rather → what-if → pick-a-scenario → story**. MYSTERY is PAUSED (worst format on both platforms: YouTube 1–19 views, Instagram ~150); don't make mysteries until the user turns them back on. Continue from the latest non-mystery format in pipeline/claims/ (if the latest was a mystery, continue from the format before it).
**Part 2s:** when a story's topic json has `"cliffhanger": true`, the NEXT story slot makes its Part 2 (same `series`, `part` + 1, same cast and set, a 1-line "Previously…" recap, then the payoff). It's still 35–50 s, still accurate, and it can end on another cliffhanger for a Part 3 (max 3 parts), otherwise it resolves. Story topic jsons carry `"series": "<slug of part 1>"`, `"part": N`, `"cliffhanger": true|false`. Titles: "... (Part 2)".
Special posts (claim/topic format starting with `special-`, e.g. a trending-event special the user asked for) are SKIPPED when working out the rotation. To find the next format, sort the Short topic files in `pipeline/topics/` and the claims in `pipeline/claims/` by post date/time and take the latest one that has a format (a claim file's first line can start with `format: <name>`). Then use the next step of the cycle. If two runs collide on the same slot, the claim file decides.

## VIEWS RECOVERY (2026-12-05): ONE Short a day, quality first
YouTube views collapsed around Nov 29 (from ~400–1,300 per Short to 1–45), right after we went to 6 posts a day, posted 7 videos 15 minutes apart, and deleted + re-uploaded near-duplicate cuts. Instagram stayed ~150 per Reel. So now:
- **One Short a day at 16:00 America/New_York**, to YouTube + Instagram. Never two Shorts within 20 hours of each other.
- **Never re-upload, repost or re-cut a video that has been published.** Never delete videos to repost them. Every upload must be new, original work.
- **Spend the time on quality:** a stronger topic (proven by the research table), a frame-1 image that would stop a thumb, more shots and detail (DETAIL LEVEL), tighter script (35–50 s). Each Short now gets one long production run (see TOP-TIER ANIMATION).
- **Vary the look between videos:** different color palettes, settings and opening shot types, so the channel doesn't look templated or mass-produced.
- Each research log must also note how the last 5 of our Shorts did (YouTube views + avg view duration, Instagram views + skip rate) and one thing this video does differently because of it.

## LENGTH: every Short is 35–50 seconds (user's rule, 2026-12-01; replaces the old 60–90 s rule). Never over 50 s.
Why: our 85–90 s Shorts were watched for only ~25–35 s on average (about a third), so YouTube/Instagram stopped pushing them past ~1,000 views. About 11–16 narration lines. Cut ruthlessly: one setup line at most, every line adds something new, no recap, no filler. A new shot every 1.5–2.5 s. Keep the full render within the run's time: use plates + 2D motion, simple sets and cheaper samples on wide shots.

## STORY MODE (format: story): the user's 2nd reference ("The Bottom Floor Disappears Every Day", a viral cartoon story Short). Fact videos (what-if, would-you-rather, pick-a-scenario) follow HOUSE STYLE instead, though they may borrow the cast for a quick reaction shot.
Study pipeline/reference/story_ref_*.jpg. Copy the techniques, never the story, characters or visuals.
- **A strange rule as the premise, told as a story with characters.** Our "What if…?" questions become lived-through stories: "What if the Sun went out?" → our cast wakes up, notices it's dark at 8 AM, the clock ticks, they react, the facts unfold through what happens to them. The science stays 100% accurate and sourced. Characters, dialogue and plot are clearly fiction, the physics/biology/numbers are real.
- **Recurring cast** (kit.character): `kai` (spiky brown hair, olive shirt: the calm, skeptical one), `leo` (orange curly hair, yellow-black stripes: the jumpy one), `mia` (dark bob, red top: the smart one who explains), `nora` (red beanie, blue-white stripes: the brave one). Use 1–3 per video, same personalities every time, so viewers come back for them. Switch faces with kit.set_expr(parts, frame, 'neutral|surprised|worried|smirk|happy|angry|scared|bored') on reaction beats, and use kit.talk() while they speak. The white astronaut mascot can still appear in space scenes.
- **Dialogue:** characters speak short quoted lines in their own voice: write the line as `@am_michael: "Kai, the Sun's gone."` (voices: kai am_michael, leo am_echo, mia af_heart, nora af_nova; the narrator stays am_puck). Mix about 70% narrator and 30% dialogue.
- **In-world props carry facts:** notices, signs, clocks, screens, newspapers, phone alerts with real numbers on them (e.g. a clock reading 8:20 = the 8 min 20 s for sunlight to reach Earth). Close-ups of the props are their own shots.
- **Escalation and countdown:** a timer, a shrinking number or rising stakes all the way through ("41 floors left", "12 hours of oxygen").
- **Shot grammar:** wide establishing shot → over-the-shoulder → extreme close-up on a face reaction → prop insert → wide. Quick whip-pans or motion-blur transitions between beats. Shallow depth of field on close-ups. Warm practical lights (lamps, screens) in moody, dark-blue/industrial sets.
- **Captions:** 1–2 words, white with a heavy dark outline and the key word highlighted, placed just below the middle of the frame (compose.py CAP_Y = 0.62). Keep faces and key action above that line.
- **PACING (user's rule 2026-11-30: stories were too slow, too much build-up):** cold open IN the action: line 1 is the most dramatic moment, not setup. Explain the premise in ONE line within the first 5 s. At most 2 lines of setup in the whole video. Something new happens EVERY line (a clue, a reaction, a number changing, a turn); cut any line that only describes mood or restates. The first turn/escalation lands by 10 s, the twist or payoff by ~40 s. Aim for 40–50 s. Fast cuts (1–2 s) during escalation; save `{pause}` for reveals only.
- **Ending:** end on a twist that loops back into line 1, or on a cliffhanger with on-screen "PART 2?" (set `"cliffhanger": true`; the next story slot continues it). Viewers should feel they must follow to see what happens.
- **Titles:** story-style, e.g. "The Sun went out at 8:12 AM 🌑" / "... (Part 2)", plus #shorts. Hashtags include #story #whatif #shorts #science.

## MYSTERY MODE (format: mystery): the user's 3rd reference ("Roll Call", a viral animated mystery Short, 2026-11-29)
Study what made it work; copy the techniques, NEVER its story, building, characters, names or visuals. Original stories only. This is FICTION: no fact sourcing needed for the plot, but any real-world fact it mentions must still be true, and it must never be presented as a true story (description says "An original fictional story.").
- **Premise: an ordinary place with a strange daily system.** One location everyone knows (apartment block, night bus, motel, school, lighthouse, hospital ward, ferry), a routine that repeats every day with NUMBERS (a board of lights for every flat, a roll-call sheet, a 7:00 AM buzz, a count of passengers, room keys on hooks). Told first person by someone who lives in it ("I've lived in flat 23 for six years.").
- **The rule, then the break.** First 15 s: show how the system always works. Then one day it changes: a light doesn't come on, a number is crossed off, the count is one short. Everything after is the narrator noticing more.
- **A clue every 5–8 s.** Small sensory details that stack up: knocking at night, a buzz, rain, footsteps, a whisper through a vent, a name on a list, a door with planks across it. Each clue gets its own close-up shot.
- **One unexplained figure** (e.g. a caretaker in a hazmat suit, a conductor nobody has seen the face of). Never fully explained; seen through a peephole, at the end of a corridor, at a window.
- **PACING (user's rule 2026-11-30: applies to mystery too, too much build-up):** cold open IN the action: line 1 is the most dramatic moment, not setup. Explain the premise in ONE line within the first 5 s. At most 2 lines of setup in the whole video. Something new happens EVERY line (a clue, a reaction, a number changing, a turn); cut any line that only describes mood or restates. The first turn/escalation lands by 10 s, the twist or payoff by ~40 s. Aim for 40–50 s. Fast cuts (1–2 s) during escalation; save `{pause}` for reveals only.
- **Twist + loop.** The last 10 s reveal what was really going on and reframe the opening; the final line flows straight back into line 1 (the reference opens and ends on the same two words). Or end on a cliffhanger and use the Part 2 rules.
- **Tone:** eerie and tense, not gory. No blood, injuries or violence on screen; implied only. Fine for a general audience (still madeForKids false).
- **Voice:** one narrator (am_puck), first person, short plain sentences, past tense. At most 2–4 short dialogue lines with @voice tags. Same pronunciation rules.
- **Visuals (our own cast and sets in kit.py, never Roblox/game assets):** rainy night exterior establishing shot (volume_cloud/rain particles, wet street lamps), then moody interiors: cold green corridors with flickering strip lights vs warm lamp-lit rooms, a dark-blue night palette. The numbered motif prop (light board, list, clock) gets repeated extreme close-ups that change as the story escalates (lights going out one by one). POV shots (peephole fisheye, under-door gap, through rain on glass), slow push-ins, whip-pans between beats. A new shot every 1.5–2.5 s. Use the recurring cast (kai/leo/mia/nora) as residents with set_expr reactions.
- **Captions:** TOP of the frame, ALL CAPS, 1–2 words, white with a heavy dark outline, key words highlighted. Set `"cap_y": 0.12, "cap_upper": true` in the topic json. Keep overlays out of the top 20% (use the middle/lower half), and skip badges: the story carries it.
- **Length:** 35–50 s like every Short (the reference ran ~2:25; if a story needs more, split it with the Part 2 rules instead of going over 50 s).
- **Market research:** same table rule: 10+ recent animated mystery/creepy story Shorts with views and views/day; pick the premise type (place + system) that's winning, then write an original story.
- **Title:** short ominous phrase + emoji + #shorts, e.g. "The 7 AM count was one short 🚪 #shorts", "... (Part 2)". Hashtags: #story #mystery #shorts #animation #creepy. Description starts with the hook and includes "An original fictional story."

## TOP-TIER ANIMATION (user's rule 2026-12-05: "top of the line animations" now that we post once a day)
Each Short now gets one long daily production run (up to ~6 hours, ~4 of them rendering; an unfinished video is resumed by the next run from work/<slug>/STATUS.md). Spend it on motion and polish, not on more static plates:
- **Real motion in every shot.** No shot is a still plate with only a 2D zoom. Every shot has a moving camera (dolly, orbit, crane, handheld drift, whip pan between beats) AND something moving in the scene (characters, debris, water, smoke, traffic, lights flickering, crowds). Plates + 2D are allowed only for map/diagram inserts.
- **Character acting:** characters walk, turn, gesture, react (set_expr changes, blinks, head turns, leaning, recoil), mouths move on their dialogue (talk()), with anticipation and overshoot on big moves (ease-in/out, a small settle). Background extras idle (shift weight, look at phones). No frozen T-poses, no sliding feet.
- **Cinematic camera & light:** 24 fps with motion blur on (Cycles motion blur, shutter ~0.5), depth of field on close-ups (focus on the subject, background soft), volumetric light shafts/haze where it fits, rim light to separate the subject, golden-hour or moody palette per DETAIL LEVEL. Cartoon line art for cast scenes: Blender Freestyle works with Cycles here (render.use_freestyle = True, line_thickness ~1.5–2.5 px at 1080p).
- **Effects with physics feel:** fire, smoke, sparks, splashes, dust, snow, glass shards: particle systems / volume_cloud with real motion and secondary bounce, never pasted sprites.
- **Pacing in the edit:** a new angle every 1.5–2.5 s; match cuts and whip pans between beats; a punch-in (scale 1.0→1.08) on every reveal; screen shake (small) on impacts; sound-driven cuts on the narration beats.
- **Quality gate before compose:** render a contact sheet of every shot (first/middle/last frame) and check at phone size: subject big and readable, nothing clipping or floating, no black/empty frames, lighting consistent, characters on-model, text not covering faces. Fix and re-render any failing shot. Then compare 4 frames with pipeline/reference/ (titan_ref, story_ref, detail_ref) and our last video: ours must look at least as rich.
- Render settings for finals: 1080x1920, Cycles with OpenImageDenoise, samples 48–96 (more for volumes), adaptive sampling; render shots in parallel background processes only if memory allows; encode each finished shot to work/<slug>/shots/s<i>.mp4 so a later run can pick up where the last stopped.

## DETAIL LEVEL (ALL videos, user's 4th reference "The Midnight Offer", 2026-12-01)
The user wants graphics this detailed. Study pipeline/reference/detail_ref_*.jpg (never reuse them). What makes it look rich:
- **Fully dressed sets, never empty space.** Every frame is a complete place: a street of 4–6 houses with porches, windows, doors, fences, mailboxes, trees and bushes, parked cars, lamp posts, sidewalks; interiors with furniture, shelves, wall art, lamps, clutter. Build sets from kit.py parts (terrain, mat_pbr, simple modeled props, instanced trees/cars/houses) and reuse them across shots of the same video. No plain backgrounds, no floating subjects, no grey voids.
- **Golden-hour / dusk lighting with a gradient sky** (warm sun, purple-pink sky, long soft shadows), or a clear night look for night scenes. Saturated but not neon.
- **Crowds where the story has people:** 6–15 background extras (reuse the cast rig with different hair/shirt/pants colors and props), each doing something (checking a phone, holding a sign, talking).
- **Characters with distinct outfits and props** that tell you who they are at a glance (beanie + backpack, black suit + sunglasses + briefcase, police uniform), kept identical in every shot.
- **Props carry the facts/story** in close-up inserts: a contract, a phone at 0%, a briefcase, a gauge, a map.
- **Story trackers (HUD):** when a number or deadline drives the video, put it in a persistent tracker card that stays on screen and updates as the story escalates (topic json "trackers", drawn by compose.py): a running value (highest bid, depth, people count, temperature) and/or a countdown clock that ticks in real seconds. Place them top-left under the hook area, out of the caption zone.
- **Shot variety:** wide establishing → over-the-shoulder → close-up reactions → insert of the prop, a new angle every 1.5–2.5 s, the subject always big and clearly lit.
- **Clean cartoon line art:** for cast stories/mysteries, render plates with outlines (Blender Freestyle if it fits the render budget, otherwise a 2D ink pass in the anim step: dark edges from a depth/normal or luminance edge map, 2–3 px) so it reads like an illustrated cartoon.
- **Choice endings:** stories can end on an A/B decision ("A: sell for two million / B: wait until midnight", "COMMENT A OR B") and make the Part 2 follow the winning comment (Part 2 rules).
- Before rendering, compare 3–4 of your stills side by side with the detail_ref frames at phone size: if ours look emptier, add set dressing and extras before rendering.

## HOUSE STYLE: the user's reference video (applies to EVERY Short, all formats; overrides older "calm pacing / one cut per scene" rules)
The user showed a reference Short they love (a story-explainer about the Titan sub implosion). It's the target for animation, speed, detail and facts. Copy its *techniques*, never its script, visuals or topic.
**Story and facts**
- Tell it like a mini-documentary of a real event or real phenomenon: a place/date stamp opener, then concrete, specific facts (exact depths, pressures, dates, times, distances, real quotes and messages), rising stakes, and a payoff or twist at the end. Even "what if" topics are told as a vivid sequence of events ("At 9:14 AM...").
- **Every big number gets a relatable comparison** shown on screen (e.g. pressure = "a pickup truck balanced on a postage stamp", a material = "the same carbon fiber as racing bikes"). The comparison must be checked and true.
- Real quotes and messages appear as **speech bubbles** (`{"type":"bubble","text":"..."}`) only when they're sourced word for word.
**Speed**
- The visual changes every **1.5–2.5 s**: a new shot, a cut to a closer angle, a push-in, or a new overlay. A narration line usually has 2–3 shots (use timeline-marker camera cuts or several cameras per scene). The voice pace stays the same (never change it). It's the picture that moves fast.
- No shot lingers on a static image. There's always motion (camera drift, particles, light shafts, objects moving).
**Look**
- Cinematic, stylized 3D illustration: clean simple shapes with fine detail where it matters (panels, bolts, windows, labels on the real object), soft volumetric light shafts, rain/particles/bubbles/dust, a moody dark palette (deep teal/navy/charcoal) with warm accent light (sunset orange, amber lamps). One consistent palette per video.
- Use the real-data assets for accuracy (real Earth/planets/NASA models/anatomy), graded into this palette. For scenes like the deep ocean, a ship at sunset or a city, build clean stylized models in kit.py.
- Use **cross-section and diagram shots** for scale: surface-to-depth views with a `{"type":"measure","x":..,"y0":..,"y1":..}` line plus a **stat badge** `{"type":"badge","value":"2.5","unit":"miles","pos":[x,y]}`. Use a `{"type":"datestamp","text":"PLACE · DATE"}` on the opener when the story has a real place and date.
**Captions**
- 1–2 words at a time in sentence case, with the key word highlighted (engine.py already does this: CAP_WORDS = 2, CAP_UPPER = False), just below the middle of the frame. Stat values go in badges, not only in the captions.

## Pronunciation (EVERY video): the voice must say every word correctly
The voice engine reads words without context, so it guesses wrong on words spelled the same but said differently. It once said "melt lead" as "leed" instead of "led" (the metal).
- Write the word as `[shown](spoken)` in the script line: the captions show the first part, the voice says the second. Examples: `[lead](led)` (the metal), `[read](red)` (past tense), `[minute](mynoot)` (tiny), `[tear](tair)` (a rip), `[wound](woond)` (an injury), `[live](lyve)` (adjective), `[wind](wynd)` (verb), `[close](cloze)` (verb), `[desert](dezzert)`, `[record](REK-ord)` (noun), `[Huygens](HOY-gens)`.
- audio_prep.py stops with "PRONUNCIATION CHECK FAILED" if a common heteronym (lead, read, live, wind, tear, minute, close, bass, bow, row, wound, object, present, record, content, produce, project…) isn't marked. Mark it even when the default reading is right (e.g. `[lead](leed)` for "to lead").
- After audio_prep, READ `<root>/pronunciation.txt` (the phonemes the voice will use for every line) and fix anything wrong: names (people, probes, places), units and symbols (write "kilometers", "degrees Celsius", never "km" or "°C" in the spoken part), abbreviations (NASA = "NASA", ESA = "E S A" or "ee-sa" as officially said), big numbers (write them in words), and years.
- Listen check: render line 1 and any line with a name or number, and confirm by its phonemes that it matches the intended pronunciation before the full render.

## DELIVERY: pauses and rhythm (EVERY video, user's rule 2026-11-30)
The narration must breathe like a person telling it, not read like a list. Mark pauses in the script:
- `{beat}` = 0.35 s, `{pause}` = 0.6 s, `{pause 1.0}` = custom. Use them mid-line or at the end of a line (= a hold before the next line). Captions stay in sync automatically.
- Where to pause: right before a reveal or twist ("Nobody had opened it." {pause}), after a big number lands, between a question and its answer, after a character's line before the reaction, before the last line of a story. Never pause in the first 2 seconds, and never more than about one pause every 3 lines.
- Vary rhythm: mix very short lines ("Silence.", "Then it moved.") with normal ones. Use commas and full stops the way a speaker breathes. No line over ~18 words.
- After audio_prep, listen check: pronunciation.txt plus the durations; if a pause feels dead (nothing changes on screen), cut it or put a visual beat (cut, zoom, reaction) on it.

## The first second (ALL Shorts): stop the swipe
Our first Short kept only 54% of viewers (46% swiped away immediately). Top Shorts keep 70%+. On Instagram (Nov 2026) our Reels that lost only 25–31% in the first 3 s got 1,300–2,000 views; the ones that lost 35–50% got ~150. Every Short must win the first second:
- **STRONGER FIRST FRAME (user's rule 2026-12-01):** frame 1 is an EXTREME close-up or the single most shocking image of the video, mid-action, filling the frame (a face in panic, a wave about to hit, a red-hot meteor inches away, the number exploding onto the screen). Bright subject on a dark background, saturated warm accent, strong contrast, motion already happening (fast push-in, shake, debris flying). Never a wide/establishing shot, a calm scene, text on black, or anything that needs context. Check it as a still: would it stop YOUR thumb at phone size? If not, redo it.
- **Hook text = the payoff or a shocking number, 2–5 words, huge** (e.g. "120 MPH INTO WATER", "ONLY 27 PEOPLE", "IT WASN'T EMPTY"). Line 1 spoken says the same thing in ≤7 words, starting on frame 1.
- **Answer the hook only at the end** so the loop pays off; never resolve it in the first half.
- **Frame 1 is the payoff.** The most dramatic, high-contrast shot of the video is already in motion on the very first frame: the subject is big in frame, bright against the dark, with something visibly happening (exploding, falling, collapsing, glowing). No black or empty frames, no fade-in, no intro, no logo, no slow establishing shot.
- **The voice starts on frame 1.** audio_prep/engine do this automatically (HOOK_LEAD = 0.02 s for line 1); never add silence or music before it. Line 1 is at most ~2 seconds when spoken (under 8 words).
- **On-screen hook text from frame 1:** scene 0's meta.json must include `{"type":"hook","text":"<2-6 punchy words>"}`, a short, bold, TRUE version of the payoff (e.g. "THE SKY WOULD GO DARK", "2 TONS WOULD SURVIVE"). It's drawn big at the top (white, last row yellow) and is visible from frame 1, so people who scroll with the sound off are hooked too. Keep the line-1 caption too.
- **Create a question in the viewer's head within 2 seconds** (stakes, surprise, a number, "you"), then answer it by the end, so they stay to the loop.
- In market research, study the first second of the top Shorts you find (what's on screen, the first words) and use the patterns that work, in our own words and visuals.
- When analytics are available (Metricool, or numbers the user shares), log each Short's "viewed vs swiped away" and average % viewed in the research log, and adjust hooks based on what keeps people.

## Market research: do this BEFORE choosing any topic (Shorts and the long video)
**View counts are required.** Read pipeline/research/VIEWS.md first. Then build a table of at least 10 comparable Shorts from roughly the last 30 days (title, channel, views, upload age, **views per day**, length, and channel size if known), found with web searches (YouTube search pages, vidIQ/Social Blade/OutlierKit-style stats pages, articles listing viral Shorts). Rank them by views per day and by outlier score (views ÷ the channel's typical views). Pick the angle or topic type with the highest proven views that also fits our rules. Copy the table into the research log, and append a one-line summary (top 3 comparables with views) to the "Running log" in VIEWS.md. When Metricool (or the user) has our own numbers, record each Short's views at 48 hours and 7 days in VIEWS.md, and update "What this means for us" when our own data disagrees with it.
The goal is to pick topics that are already proven to pull views, then make our own accurate, original 3D version. Spend about 15–25 minutes on this and use many searches.
1. **What's working in this format right now.** Use WebSearch/WebFetch to find the most-viewed recent Shorts and videos for the chosen format, e.g. "what if" science shorts, "would you rather" space/science, and "pick a planet/scenario" shorts. Check YouTube search results, the Shorts tabs of the top channels in each niche, and pages that list viral Shorts. Note titles, view counts, upload age (views per day matters more than totals), hooks and thumbnails. Look for topics and angles that keep repeating among the big hits.
2. **What people are searching and talking about.** Check Google Trends and trending-topic pages, this week's science and space news, and popular threads on Reddit (r/space, r/askscience, r/whatif, r/WouldYouRather, r/nostupidquestions) and similar communities. Prefer a topic with rising interest.
3. **Our own results.** Use Metricool analytics (getAnalyticsAvailableMetrics + getAnalyticsDataByMetrics, blogId 8192121, YouTube) to see which of our posts got the most views, watch time, likes and comments. Do more of what works for us (themes, formats, title styles) and less of what flopped.
4. **Pick.** Choose the topic with the best mix of proven demand + rising interest + fit for our channel (science, showable in 3D, 100% verifiable). Never copy another creator's script, title or visuals; only use the idea as a starting point.
5. **Log it.** Write pipeline/research/<post-date>-<slug>.md with: the format, the 5–10 best examples you found (title, channel, views, age, URL), trend signals, our own analytics takeaways, the 2–3 runner-up ideas, and why you picked this one. Commit it with the video. Later runs read the latest 3–5 logs first so research builds over time (reuse good runner-up ideas that aren't taken yet).

## Visual accuracy and detail (EVERY video, EVERY topic)
Space, Earth science, the human body, oceans, weather, animals, physics, engineering, history: all of them get the same standard. Graphics must be as detailed, precise and accurate as the narration. Nothing generic, nothing invented, nothing low-effort.

**1. Real data first.** If a real dataset or official model exists for the subject, use it:
- Space: `kit.earth()` (real 8K Blue Marble-based map, night lights, clouds, ocean glint; `face_lon` turns the region being discussed toward the camera, e.g. -80 Americas, 15 Europe/Africa, 100 Asia), `kit.moon()`, `kit.planet(...)` (real maps and tilts, Saturn's real rings), `kit.sun_sphere()`, `kit.world()` (real Milky Way), and `kit.nasa_model('<name>')` (official NASA spacecraft; catalog in assets/nasa_models.txt; `kit.hubble()` uses it).
- Human body: `kit.anatomy('<regex>', ...)` loads real segmented human anatomy (BodyParts3D: 900+ organs, bones, vessels, muscles, brain regions; catalog in assets/anatomy_parts.txt), at true proportions with realistic tissue colors and subsurface scattering. Example: `kit.anatomy('wall of heart', 'aorta', 'lobe of .* lung', size=3)`. Never sketch organs by hand when the real part exists.
- Anything else: search GitHub for an openly licensed 3D model or dataset of the exact subject (e.g. `gh api "search/repositories?q=<subject>+glb"` or `search/code?q=<subject>+extension:glb`). Use it only if its license is CC0, public domain, CC BY or CC BY-SA, or MIT (check the LICENSE file) and it looks like the real thing. Download it into /home/claude/nasa_cache, import it (glb via `nasa_model`-style import, STL/OBJ via bpy.ops.wm.stl_import/obj_import), and add its credit to the post (see CREDITS.md). Note the source in the research log.

**2. Physically based everything else.** When there's no ready model, build one in kit.py (reusable) to the standard of the real-data assets:
- Lighting: `kit.sky(sun_elevation, sun_rotation)` gives physically based daylight (real atmospheric scattering, sunrise/sunset colors) with a matching sun. Space shots use `kit.world()` and one sun. Light direction stays consistent between shots.
- Materials: `kit.mat_pbr(kind)` has real optical values (skin/organ/muscle with subsurface scattering, bone, blood, glass IOR 1.5, diamond 2.42, ice 1.31, water 1.333, gold/silver/copper/iron/steel/aluminium, rust, concrete, wood, fur, feathers, leaves, bark, sand, rock, snow, lava, magma). `kit.mat_water()` absorbs light with depth like real water.
- Nature: `kit.ocean()` is a spectral wave simulation with real wave shapes and wind-driven whitecaps. `kit.terrain(kind=...)` gives detailed landscapes (rock, desert, snow, grass, lava, volcanic, ice, mud). `kit.volume_cloud(kind=...)` makes real volumetric clouds, storm cells, smoke, volcanic ash, fog, steam and dust.
- Modeling: match real reference photos (look up at least 2 photos or diagrams of the exact subject from reputable sources before modeling). Get the proportions right from real measurements, use enough geometry (subdivision, bevels, no faceting), and add surface detail (bump/normal noise, wear, texture variation) and secondary details (seams, bolts, veins, scales, feathers, pores) where they would be visible.

**3. Precision on screen.**
- Sizes, distances, speeds and quantities are true to scale or labeled "not to scale". `kit.scale_ref(1.8)` adds the astronaut at real human height for size comparisons.
- Real colors (e.g. Mars rust-orange, deoxygenated blood is dark red not blue, real animal coloration). Correct counts (legs, planets, chambers of the heart, bones). Correct orientation and placement (left/right organs, north up, real geography).
- Processes are shown as they really happen (e.g. how a tornado forms, how a tsunami's wave grows near shore, how blood flows through the heart), matching the cited sources.
- Any on-screen number, label, chart or map uses the sourced value.

**4. Detail and polish.** The subject fills the frame. Use macro-style depth of field for small subjects and slow realistic motion (rotation, drift, flow, breathing, waves). Keep the channel style on top: cinematic lighting, warm glows, the white astronaut mascot as the "you" in the story.

**5. Check before the full render.** Render a still of every scene and compare it side by side with real reference imagery (NASA/ESA/NOAA/USGS photos, medical atlases, wildlife photos). Fix anything inaccurate, generic, faceted, blurry, flat-lit or out of scale. Note the reference URLs used for each scene in the research log.

**Credits:** the post text must end with the credit line(s) in pipeline/assets/CREDITS.md for the assets actually used (attribution is required for CC BY / CC BY-SA assets).
**Setup:** `pip install --break-system-packages DracoPy pygltflib` is required (NASA models are Draco-compressed and kit decodes them once). Models and anatomy parts download on demand to /home/claude/nasa_cache.

## Counting posts
When counting posts for the monthly cap or the 2-a-day cap, ignore Metricool posts with draft = true (they never publish).

## Rules for all formats
- ACCURACY IS #1. Every claim is backed by at least two reputable sources (NASA, ESA, NOAA, USGS, universities, peer-reviewed summaries, major science outlets). Hedge where the science is uncertain. Options must be real-science hypotheticals, never made-up "facts".
- Hook first (line 1 = punchy true payoff under 8 words over the most dramatic shot), seamless loop (the last line flows back into line 1 and the last shot matches the first), calm pacing (at most one camera cut per scene), the same voice and pace, and 3D scenes built with kit.py.
- The last scene carries `{"type":"cta"}`. Never put `cta` in the same scene as `choice` or `options`, because they share the top of the frame.
- Captions sit just below the middle (mystery: at the top, see MYSTERY MODE), so overlays only use the free part of the frame.

## what-if
11–16 lines, 35–50 s. As before: line 2 asks "What if…?", then explains what would really happen. CTA uses the default text. Titles keep the "What if" framing. Hashtags include #whatif #shorts.

## would-you-rather (11–16 lines, 35–50 s)
- Two science-based options that are interesting to compare, e.g. "a day on Mars or a day on the Moon", "swim in the Dead Sea or float on Titan's lakes".
- Line 2: "Would you rather <A> or <B>?". Keep a `{"type":"choice","a":"<A, max ~4 words>","b":"<B>"}` overlay on every scene from line 2 until the verdict.
- Next scene: "Comment A or B." with a `{"type":"prompt","text":"Comment A or B","pos":[0.5,0.42]}` overlay and a `{"type":"countdown","secs":3,"pos":[0.5,0.55]}` overlay. Make this scene at least 3.5 s; a pause or "Think about it" line helps.
- Then 2–3 lines on A and 2–3 on B, covering what it would really be like (temperature, gravity, air, danger, and so on). Each visual shows the option being discussed.
- Verdict line: which one is safer or better by the science, with `"win":"a"` or `"win":"b"` on the choice overlay. If it's a matter of taste, say so honestly.
- Last line loops back into the hook. Use `{"type":"cta","text":"FOLLOW FOR MORE WOULD YOU RATHERS"}` on the last scene with no choice overlay there.
- Title: "Would you rather <A> or <B>? 🤔 #shorts" (accurate, under 100 chars). Hashtags include #wouldyourather #shorts #science.

## pick-a-scenario (11–16 lines, 35–50 s)
- 3 or 4 short options in one theme, e.g. "Pick a planet to stand on for 10 seconds: Venus, Mars, Jupiter, Neptune".
- Line 2: "Pick one: <theme>." Show `{"type":"options","items":["<option 1, max ~5 words>", ...]}` on that scene and the next one.
- Next scene: "Pick 1, 2, 3 or 4 and comment." with `{"type":"countdown","secs":3,"pos":[0.5,0.55]}` (at least 3.5 s).
- Then one or two lines per option revealing what would really happen. Show the options overlay with `"pick": <index>` highlighting the option being discussed, and make the 3D visual match it.
- Final reveal line: the best or surprising choice. The last line loops back into the hook. Use `{"type":"cta","text":"FOLLOW FOR MORE SCENARIOS"}` on the last scene with no options overlay there.
- Title: "Pick a <theme>… which one survives? 🤔 #shorts" style, accurate and under 100 chars. Hashtags include #pickone #shorts #science.

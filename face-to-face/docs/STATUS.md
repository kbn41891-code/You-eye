# What works, how it was tested, and what is left

## Test results

| Test | What it covers | Result |
|---|---|---|
| `server`: `npm test` | accounts, recovery, friends, blocks, privacy, rooms, conversation turns and limits, shared queue, reconnecting, deletion, rough input, nothing private leaking | 11 of 11 pass |
| `social/two.js` | two phones with separate storage, accounts, songs and AIs, through the real server | all 20 checks pass |
| `social/two.js ai` | the same, with a real language model behind each avatar | conversation checks pass; each avatar stayed in character |
| `BODY=1 social/two.js` | the same, with whole-body avatars | all pass, using a stand-in body |
| Android emulator with a browser phone | the installed app: sign-up, encrypted key storage, rooms, its own AI calls, song reading | passes: joined a room, five or more AI replies with the right key, song shown to the room |
| `android/t.js` | the single-person app: music buttons, trigger word, microphone refused or busy, split screen | passes |
| Snap | eleven generated faces that are not in the cast | a character each time in about 1.5 seconds; a file that isn't a photo is refused |

Two physical Android phones were not available here. Before relying on it, do the checks at the end of this page on two real ones.

## Done

- Accounts without email or password, recovery on a new phone, deletion
- Friends: search, requests, remove, block; who is around, what they play, which room they are in
- Rooms: private, friends or public; temporary or kept; invitations; settings for place, size, who picks songs, how much avatars may talk
- Several avatars together: positions, faces, lip movement, expressions, gestures, group dancing; live portraits, or whole bodies for people with filmed movements
- Each avatar run by its owner's own AI: Claude, ChatGPT, Gemini, or anything with an OpenAI-compatible address, including a local model
- Avatars greet, introduce themselves, answer, start conversations, react to songs, suggest songs, and remember people as far as the owner allows
- Limits: lines a minute, lines in a row without a person, replies a day, Pause my AI
- Songs: friends see song, artist and state; shared queue; everyone's phone starts the shared song in its own YouTube Music and lines it up
- Privacy: who sees the avatar, the songs, whose words the AI may answer, whether it can be found, whether it joins rooms by itself, what it remembers
- Change in a snap: a photo, read only on the phone, picks matching features and clothes colour
- Everything the app did before

## Limits

- **The server has to be put online once** (see SETUP.md) before Friends works.
- **Songs line up to about a second or two, not exactly.** YouTube Music offers no way to play in step. Adverts, Premium, regional songs and slow connections shift it. Starting a chosen song depends on YouTube Music accepting "play from search".
- **Keep Face to face on screen**, for example in split screen. Android pauses it in the background, and it shows as away.
- **A friend's own invented mix of parts** shows the same way on your phone, but a person who is added in a later version appears as somebody else on an older app.
- **Snap makes someone who resembles you, not a copy of you.** It carries over clothes colour, not the garment. The cast has few people with deep brown skin or East Asian features in middle age, so those matches are looser.
- **Whole bodies:** the filming is still being made. Until then rooms use live portraits.
- Voices play one at a time, so a busy room is heard in turn.

## Check on two real phones

1. Install on both, make two accounts, add each other.
2. Allow song access on both, play something, and see it under Friends.
3. Open a room, invite the other, and listen to the avatars greet each other.
4. Turn one phone to flight mode for a minute, then back. It should return to its place.
5. Play a song together, then leave. Each phone's own music carries on.

## 2.1: whole body in 3D, House, acting

- The body is a real 3D figure: 79 bones with fingers, adult shapes only, always clothed. If the graphics can't start, it falls back to the older flat body. It is never shown unclothed.
- 98 recorded human movements, seen from any side: swipe across the character to turn them, double tap to face front.
- Clothes from a photo wrap round the body. The face is the live portrait from the front; when turned, a modelled head wears the same picture.
- The character puts a hand on Back, Play and Skip. `android/pr.js` checks where the hand lands.
- Jobs are acted out step by step, 81 ways, alone or with another person's character after its owner agrees.
- The house builder runs inside the app, with the character as the worker.

Known limits: tools and objects are labelled cartons until their pictures are made; small gaps can show at ankles and hems; hair seen from behind is simplified; `android/st.js` tests the older filmed body and no longer applies. Not tried on a real phone: Bluetooth call sound, YouTube Music timing, the camera, the Claude app hand-off.

Credits: body shapes from MakeHuman (CC0); movement recordings from the CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu (created with funding from NSF EIA-0196217).

## Next version (in the page source; not yet in the Android app or on the live page)

- Bare feet with every toe, shorts, sleeveless; close-ups by asking ("show your feet", "show your back", "zoom out"); drag up or down to tilt.
- Nothing just appears: shoes, sleeves and trouser legs are changed by hand; tools are fetched, carried in and taken away; a new look or a new person walks off and back in. The close-up companion view does not do this yet.
- Characters stay clothed. Private parts are not modelled.
- 30 photographed outfits on the 3D body. Object pictures are still being made; missing ones show as labelled boxes.
- Two people on the page ("invite a friend"): they share one floor and scale, hands really meet, and things are handed over. Giving, catch, cheers, carrying furniture together, jobs where one fetches each tool for the other, trading shoes and clothes, rolling each other's sleeves, handshake, high five, hug, cuddle, kiss, foreheads together, arm around, hand on cheek, kissing a hand, slow dance.
- Tops and trousers are traded off screen; shoes on screen. Rooms in the app still use the older pair movements. Nothing sexual, always clothed.
## Adult Agents prototype — current branch state

- Six specialist roles are registered and use the owner's configured provider only when explicitly called.
- Shared-room adult-scene invitations are server-mediated: selected participants must be present and mutually visible; every participant must self-confirm 18+ and opt in; the lowest intensity ceiling applies; any withdrawal, disconnect, or room exit stops the scene. This is self-attestation, not identity verification.
- Four original 2D accessory sprites are registered with named 3D skeleton attachment points (left hand, right hand, mouth, and pelvis). They are not deforming 3D toy meshes.
- Existing solo clips and non-explicit partner choreography are exposed through the adult-agent tool interface when their renderer is available.
- Clothing coverage can switch between fully clothed and a limited partial state. Nude anatomy is not modelled. Explicit sexual act animations are not authored.
- Automated server and accessory tests have been added, but GitHub Actions currently fails before any job step starts (runner_id 0, no steps). No passing test result is claimed.
- An Android APK workflow now assembles the app, downloads its speech dependencies, and signs a debug build if no release keystore is supplied. GitHub's runner currently fails before build steps, so no APK artifact has been produced. A debug key also cannot update an install signed with a different key; the existing release keystore is required for an in-place update.

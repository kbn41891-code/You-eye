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

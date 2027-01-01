# U&I

An Android app: a realistic person you talk to face to face, who controls your YouTube Music, and who can meet your friends' avatars in shared rooms.

| Folder | What it is |
|---|---|
| `page/` | the faces, voices and page the app is made from (`site/`), and `make2.py`, which builds `index.html` from its parts |
| `android/` | the Android app: Java, resources, page changes for the phone (`mkapp.py`, `app.js`) and `build.sh` |
| `social/` | friends, rooms and each person's own AI (`friends.js`, `room.js`, `minds.js`, `net.js`), added by `mksocial.py` |
| `server/` | accounts, friends, presence and rooms: a Cloudflare Worker with two Durable Object classes |
| `docs/` | [setup](docs/SETUP.md), [test results, what works, limits](docs/STATUS.md) |

## How it fits together

- **Hub** (one object): accounts, friends, privacy, presence. **Room** (one per room): who is where, movements, conversation turns, shared queue. Phones hold one WebSocket to each; the server sleeps between messages and nothing polls it.
- **Accounts** have no email or password. The phone holds a random secret; the server stores only its hash. A recovery code moves the account.
- **Conversation:** each avatar's lines are written on its owner's phone by its owner's AI. An avatar asks for a turn, the room grants one at a time per conversation, and the server stamps who spoke. Rooms limit lines a minute and lines in a row without a person; each owner also sets a daily limit.
- **Music:** each phone plays in its own YouTube Music through Android's media controls. Rooms share only the song's name and start time.

## Building

Needs a JDK, Python 3, and the Android SDK build-tools and a platform jar.

    cd android && ./get.sh                # speech model, libraries, D8
    python3 mkapp.py && SERVER= python3 ../social/mksocial.py www && python3 ../play/mkplay.py www && node old.cjs www
    KEY=/path/to/key.jks PASS=... ./build.sh "arm64-v8a armeabi-v7a" FaceToFace.apk

For the AI that lives on the phone, first build its engine with `engine.sh` and add `AI=/path/to/output` in front of `./build.sh`. The app builds without it; that one feature is then hidden.

Updates must be signed with the same key as the installed app. The key is not in this repository.

## Testing

    cd server && npm install && npm test  # server
    node social/two.js                    # two phones, two accounts, stand-in AIs

# New in 2.7

- **3D room**: tap "3D room", or say "open the 3D room". Walk, pick up, sit, talk, dance, and carry on as someone else.
- **Faces move**: blinking, eyes and heads that follow you, mouths that move with the sound of the voice.
- **Radio**: runs YouTube Music on the phone (play, pause, skip, back, volume, a song by name). The hand reaches the radio first, then the song starts. People dance while music plays.
- **Computer**: opens a live web page, which grows from the computer's screen to become the background. "Use the page" sends touches to the page; "Move people" sends them back.
- **Bring a page from another browser**: Share there, then Face to face.
- The microphone, trigger word and the person's own AI work in the room as they do in the rest of the app.

The web page runs in the app's own plain browser. It gets none of the app's bridges and no camera, microphone, location or files. It does not have the sign-ins of the phone's other browsers, and Google does not allow signing in inside apps.

Built by `play/mkplay.py` after `mksocial.py`; the room itself comes from `gamedev/` (`python3 -m gdp run starter`). Test: `play/play.test.cjs`.

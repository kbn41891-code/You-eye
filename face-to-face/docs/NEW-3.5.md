# U&I 3.5: found items draw themselves

Pick an item, and it is drawn in the game with its pictures. No chat, no copying.

## Connect once
The first time an item needs an AI to look at it, the game offers **Connect once, then it's automatic**. **Get my free key** opens Google AI Studio in the phone's browser. The person signs in there, makes a key and copies it. Back in the game the key is already in the box; **Connect** tries it and carries on with the item straight away.

- The key is kept in the phone's locked store, as in Friends → My AI. No friends account is needed. A key that doesn't work is not kept.
- Only something that looks like a key is taken from what was copied.
- Google's free plan has a daily limit per model, set by Google. When the normal model's is used up, the lighter one takes over. Google may use what is sent on the free plan to improve its products.
- On the free plan the drawing is checked against the pictures, but the last fine detail is left out to save the allowance. A Claude key does all of it, and costs money.
- Once connected, the same AI also answers in the 3D room. Avatars still only talk by themselves if that is switched on.

## Or the Claude app, with less to do
After the first time, the question and the pictures open in Claude right away. Tap send, copy the answer, come back: the game picks the answer up by itself. Another app cannot press send in Claude. One item is now one question; before, it could ask several times over.

## Tests
`home/pics.test.cjs`, `home/auto.test.cjs <app folder> <drawing.json>`. Not tested: a real Google key, the real Claude app.

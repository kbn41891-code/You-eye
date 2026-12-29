# Setting up friends and rooms

The app works by itself without any of this. Friends, shared rooms and avatars that meet need a small server, so that phones can find each other. It runs on Cloudflare's free plan.

## 1. Put the server online (once, about ten minutes)

1. Make a free account at dash.cloudflare.com.
2. Open **Workers & Pages**, choose **Create**, then **Import a repository**.
3. Connect GitHub and pick the **you-eye** repository. A private one is fine.
4. Fill in:
   - **Project name:** `face-to-face`
   - **Production branch:** the branch that holds the `face-to-face` folder
   - **Root directory** (under advanced settings): `face-to-face/server`
   - **Build command:** leave empty
   - **Deploy command:** `npx wrangler deploy`
5. Press **Deploy**. At the end Cloudflare shows an address like `https://face-to-face.yourname.workers.dev`.
6. Open that address in a browser. It should say that the Face to face server is running.

From a computer instead: `cd face-to-face/server && npm install && npx wrangler login && npx wrangler deploy`.

## 1A. Deploy from GitHub after the first setup

A manual deployment workflow is now included at **Actions > Face to face server deployment**. It runs only when manually started and the confirmation input is checked.

1. In Cloudflare, create an account API token for Workers deployment. For a first deployment that creates the Worker, grant Workers Admin at the account's Workers product scope. If the Worker already exists, Workers Editor scoped to that Worker is sufficient. See [Cloudflare Workers roles and permissions](https://developers.cloudflare.com/workers/authorization/workers/).
2. In GitHub, open this repository's **Settings > Secrets and variables > Actions**.
3. Add two repository secrets:
   - `CLOUDFLARE_API_TOKEN`: the token you just created.
   - `CLOUDFLARE_ACCOUNT_ID`: your Cloudflare account ID.
4. Open **Actions > Face to face server deployment > Run workflow**, check the deployment confirmation, and start it.
5. When the run succeeds, the Worker address is `https://face-to-face.<your-subdomain>.workers.dev` unless you configured a custom domain.

The workflow does not deploy automatically on ordinary commits. It uses the checked-in Wrangler configuration and the locked server dependencies.

## 2. Each person's phone

1. Install the APK over the old one. Nothing you set up before is lost.
2. Tap **Friends**, paste the server address, pick a username and an avatar name, and tap **Create account**.
3. Save the recovery code. It is the only way to move the account to another phone.
4. To show friends your songs: **Friends > Privacy > Open that setting**, then allow Face to face. If Android says it is restricted: phone **Settings > Apps > Face to face**, the three dots, **Allow restricted settings**, then try again.

To save everyone typing the address, build the app with `SERVER=https://…` (see the README).

## 3. Give your avatar its own AI (optional)

**Friends > My AI**: choose Claude, ChatGPT, Gemini, or "Other or local model", and paste an API key from that company. A chat subscription does not include API use; keys are bought separately. Without one, the avatar still greets and answers with a few set lines.

A local model needs an OpenAI-compatible address, such as `http://192.168.1.20:11434` for a computer on the same Wi-Fi running Ollama.

The key is encrypted by the phone's own key store. The key and your instructions are never sent to the server or to other people. What your avatar says out loud, its name, look and introduction are shared with the people you allow. While it talks, your AI company receives the room's recent conversation.

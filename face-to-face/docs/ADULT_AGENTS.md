# Adult content specialist agents

This module is loaded by `social/mksocial.py` into the generated app page as `adult-agents.js`. It does not alter the separate HIVE project or the `XRAT-ANDROID` app.

## Registered agents

| Agent | Responsibility |
|---|---|
| `BODY_SYSTEM_AGENT` | Adult body-state planning and anatomy/renderer compatibility |
| `OUTFIT_ASSET_AGENT` | Clothing assets, fit, and acted-out outfit transitions |
| `PROPS_INTERACTION_AGENT` | Approved prop catalogue, attachment points, and interaction compatibility |
| `ANIMATION_AGENT` | Solo/partner choreography, motion sequencing, and stop behavior |
| `AI_SCENE_AGENT` | Scene planning, consent state, intensity limits, and tool orchestration |
| `QA_RELEASE_AGENT` | Adult-only checks, privacy, regression tests, and release readiness |

These are six bounded specialist roles orchestrated through the AI provider the owner already configured in **Friends > My AI**. They are not six separately hosted models or six separately provisioned accounts. A specialist call uses the owner's configured provider and may incur that provider's normal API charges. Nothing is called automatically on app launch.

## Scene safety model

- Adult mode requires explicit adult metadata on every participant; the runtime does not infer age from appearance.
- Each participant must explicitly self-confirm that they are 18 or older and opt into the current scene.
- Consent is scene-specific, can be withdrawn, and withdrawal stops the scene.
- The lowest participant intensity ceiling applies to the whole scene.
- Private scene state and provider credentials stay on the owner's phone; the room server is not given scene prompts or keys.
- This is a client-side self-attestation gate, not identity or age verification. It must not be represented as legally verified age assurance.

## Tool interface

The coordinator exposes `window.AdultAgents`:

- `enable(true, actors)`
- `consent(participantId, { explicit: true, adultConfirmed: true, intensityMax })`
- `beginScene(sceneId, actors)`
- `ask(role, task, context)`
- `plan(task, context)`
- `execute(toolName, args, context)`
- `revokeConsent(participantId)`

Registered tools:

- `set_body_state`: `clothed`, `partial`, `nude`
- `equip_toy`: a registered prop ID and attachment slot
- `start_act`: a registered act ID and participant list
- `change_intensity`: integer from 0 through 5, bounded by every participant's limit
- `stop_scene`: immediate stop

## Current implementation boundary — important

The existing Face to face 3D body is documented in `docs/STATUS.md` and `page/site/body/fig.js` as always clothed. The current repository does **not** yet contain verified partial/nude anatomy meshes, an adult toy catalogue with attachment rigs, or a registered adult act animation library.

Accordingly, the tool layer deliberately returns `ASSET_NOT_IMPLEMENTED` or `ANIMATION_NOT_IMPLEMENTED` for those actions. It does not fake success, reveal hidden body geometry, or trigger unrelated existing animations. The existing acted-out clothing changes remain unchanged.

## Tests

Run from `face-to-face/server`:

```sh
node --test ../social/adult-agents.test.js
```

The GitHub Actions workflow runs these checks alongside the server regression suite.

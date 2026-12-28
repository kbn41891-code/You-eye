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
- Shared rooms support host invitations, individual accept/decline, per-person intensity ceilings, host start only after all selected participants accept, and immediate shutdown on withdrawal, disconnect, or room exit.
- The server checks that selected participants are present and mutually visible. It does not independently verify age; every participant's 18+ confirmation is self-attested.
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

The existing renderer exposes `Whole.setBodyCoverage()` through its original `Dress.Act` transition system. `clothed` restores the baseline outfit; `partial` is limited to exposed arms, lower legs, and bare feet. This is a clothing-coverage change, not nude anatomy.

Four original adult-accessory sprites are registered and can be attached to named 3D skeleton joints: left hand, right hand, mouth, and pelvis/genital attachment point. These are 2D sprites anchored to the existing 3D skeleton, not separate deforming 3D meshes. The renderer has no nude anatomical mesh.

The existing renderer's solo movement clips and non-explicit partner choreography are wired through `start_act` where the relevant actor/Duet view is available. Explicit sexual act sequences are not authored or tested, and unsupported act IDs remain blocked.

## Shared-room consent protocol

- A participant starts a request from inside a room and selects the other participants.
- The room server validates presence and mutual visibility, then sends a private invitation to each selected participant.
- Each recipient must separately self-confirm 18+ and accept; declining stops the request.
- The host can start only after every selected participant accepts. The lowest stated intensity ceiling applies.
- Any participant can withdraw or stop; disconnect, room exit, and stale invitations fail closed.
- Consent messages contain IDs and consent state only; scene prompts and private AI memory are not sent to the room server.

## Tests

Run from `face-to-face/server`:

```sh
node --test ../social/adult-agents.test.js ../social/adult-props.test.js
```

The GitHub Actions workflow runs these checks alongside the server regression suite.

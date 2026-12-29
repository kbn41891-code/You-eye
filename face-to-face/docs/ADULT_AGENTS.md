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
- Consent is scene-specific, can be withdrawn, and withdrawal stops tracked room-avatar animations, clears attached accessory state, and restores the clothed baseline when the active renderer supports it. Age metadata and participant IDs are validated before a scene can start.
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

## Shared-room character controls — current branch update

After every selected participant accepts and the host starts the scene, each participant now receives a local control panel for their own room avatar. The controls use that phone's existing Whole.Actor instance rather than the separate page-level avatar instance.

Currently wired in the shared room:

- Apply the renderer's limited partial-clothing transition or restore the clothed baseline.
- Start the existing solo dance clip when the local 3D actor reports that clip is available.
- Attach one of the four registered 2D accessory sprites to a named skeleton point on the local room avatar.
- Ask the owner's configured AI provider for a scene plan. The plan is displayed locally and is not automatically executed or sent to other participants.
- Use the room's existing stop/withdraw control to stop the shared scene and clear consent. The client tracks room actors used for props and choreography so a disconnect or withdrawal can stop those actors, clear the accessory attachment, and attempt to restore the clothed baseline.

Important boundaries:

- These controls operate only on the local participant's own avatar. They do not remotely control another participant's character.
- Accessory sprites remain 2D overlays; they are not deforming 3D meshes.
- The partial clothing state remains limited to the renderer's existing exposed arms, lower legs, and bare feet.
- Nude anatomy and explicit sexual animation sequences remain unimplemented.
- Partner choreography is not yet wired to the shared-room avatar instances. The existing page-level Duet renderer is separate from the room's per-avatar renderers.
- Agent-generated plans are advisory text only. A plan does not imply that any animation or interaction was executed.

## Validation status

The adult-agent tests now cover malformed age metadata and participant IDs, room-avatar clothing/accessory cleanup after consent withdrawal, tracked room-actor stopping, synchronized partner-dance stopping, and the existing solo movement path. The test and Android workflows were triggered after this change, but GitHub failed both jobs before assigning a runner (runner_id: 0, zero steps). Therefore these changes have not yet been verified by CI or on a physical Android device.


## Shared-room synchronized movement update

The shared-room actor path now supports a consent-checked **synchronized slow-dance** action:

- The room server accepts only the registered `partner_slow_dance` action, only during an active scene, and only for two unique participants who are both in the scene's current consent set.
- The server broadcasts one scheduled start time to the scene participants.
- Each phone applies the same registered 3D `dance big` clip to the two selected room actors, with the actors oriented toward one another.
- The room renderer now supports scheduled dance starts on its own `Whole.Actor` instances; this no longer depends on the separate page-level `Whole.on` view.
- Stopping or withdrawing consent stops room-actor movement and clears the temporary facing state.

This is a synchronized paired movement, not full contact choreography. The existing Duet pose engine is still page-level and has not been ported to the independent room canvases. Kissing, cuddling, hand contact, and other partner sequences remain unavailable in shared rooms.

## Still not implemented

- The four accessories remain 2D sprites anchored to 3D joints. No 3D accessory mesh library or verified 3D attachment renderer has replaced them.
- The current body renderer still does not have a verified nude anatomy asset set. The `nude` body-state request is intentionally rejected.
- No explicit animation sequences have been authored or tested.
- GitHub Actions runs continue to be blocked before job execution when no runner is assigned. A queued retry is not a passing test or a completed APK build.

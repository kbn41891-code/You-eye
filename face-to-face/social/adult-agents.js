// Adult-only specialist agent layer for Face to face.
// These are role-specialized workers using the owner's already configured AI provider.
// No extra provider, API key, or paid model is silently selected.
(() => {
  'use strict';
  const VERSION = '1.0.0';
  const ROLES = Object.freeze({
    BODY_SYSTEM_AGENT: {
      name: 'Body System Agent',
      scope: 'Adult character body-state planning, anatomy asset compatibility, and outfit transitions.',
      rules: 'Work only with invented adult characters aged 18+. Never infer age from appearance; require explicit adult cast metadata. Preserve the existing acted-out clothing-change system. Distinguish supported body states from missing meshes. Never claim a nude or partial state is rendered unless the renderer confirms the required anatomy assets are loaded.'
    },
    OUTFIT_ASSET_AGENT: {
      name: 'Outfit and Asset Agent',
      scope: 'Clothing, adult wardrobe assets, fit, transitions, and asset manifests.',
      rules: 'Use only licensed or user-created assets. Keep outfit changes physically staged through the existing Dress system. Validate asset paths and metadata before use. Do not replace existing assets or clothing workflows without a verified migration.'
    },
    PROPS_INTERACTION_AGENT: {
      name: 'Props and Interaction Agent',
      scope: 'Adult props, attachment points, inventory, and hand/mouth/body interaction compatibility.',
      rules: 'Only use approved, non-hazardous prop assets with explicit attachment metadata. Never report an attachment as successful unless the runtime confirms the target slot and asset. Respect character boundaries and stop commands.'
    },
    ANIMATION_AGENT: {
      name: 'Animation Agent',
      scope: 'Solo and partner choreography, animation sequencing, collision checks, and graceful stopping.',
      rules: 'Use existing motion clips where possible. Never invent a clip identifier. Check actor availability, reach, collisions, and required props before starting. Partner animation requires explicit consent from every participating account for this scene.'
    },
    AI_SCENE_AGENT: {
      name: 'AI Scene Agent',
      scope: 'Scene planning, dialogue-to-action interpretation, consent state, intensity limits, and tool orchestration.',
      rules: 'Treat the scene as a state machine. Consent is specific to each action and can be withdrawn at any time. Never infer consent from silence, prior participation, relationship, or character behavior. Keep intensity within each participant’s current limit. Stop immediately on pause, stop, revoke, or disconnect.'
    },
    QA_RELEASE_AGENT: {
      name: 'QA and Release Agent',
      scope: 'Adult-only gating, scene validation, privacy, regression checks, and release readiness.',
      rules: 'Reject unknown age, missing consent, unsupported assets, invalid action parameters, and untested release claims. Keep adult scene state local to the owner unless every participant explicitly opts into sharing. Do not send private instructions, API keys, or private scene memory to the room server.'
    }
  });
  const TOOLS = Object.freeze({
    set_body_state: { args: ['state'], states: ['clothed', 'partial', 'nude'] },
    equip_toy: { args: ['toy_id', 'attachment'], attachments: ['hand_left', 'hand_right', 'mouth', 'genital'] },
    start_act: { args: ['act_id', 'participants'], minParticipants: 1, maxParticipants: 2 },
    change_intensity: { args: ['level'], min: 0, max: 5 },
    stop_scene: { args: [], immediate: true }
  });
  const state = {
    enabled: false,
    intensity: 0,
    bodyState: 'clothed',
    consent: Object.create(null),
    sceneId: null,
    stopped: true,
    lastError: null,
    equipped: null,
    equippedActor: null,
    bodyActor: null,
    activeActors: []
  };
  const own = v => Object.prototype.hasOwnProperty.call(v || {}, 'id');
  const adult = actor => !!actor && actor.adult === true && Number.isFinite(Number(actor.age)) && Number.isInteger(Number(actor.age)) && Number(actor.age) >= 18;
  const result = (ok, code, detail) => ({ ok, code, detail, version: VERSION });
  const clone = v => JSON.parse(JSON.stringify(v));
  const grantConsent = (participantId, opts = {}) => {
    if (typeof participantId !== 'string' || !participantId.trim() || opts.explicit !== true || opts.adultConfirmed !== true) return result(false, 'CONSENT_NOT_VERIFIED', 'A valid participant ID and explicit adult self-attestation and opt-in are required. This is self-attestation, not identity verification.');
    state.consent[participantId] = { explicit: true, adultConfirmed: true, intensityMax: Math.max(0, Math.min(5, Number(opts.intensityMax) || 0)), at: Date.now() };
    return result(true, 'CONSENT_GRANTED', 'Consent applies only to this scene and can be withdrawn at any time.');
  };
  const revokeConsent = participantId => {
    state.consent = Object.create(null); // one withdrawal invalidates every consent in this scene
    state.stopped = true;
    state.sceneId = null;
    state.intensity = 0;
    const whole = window.Whole, actor = whole && whole.me;
    const equippedActor = state.equippedActor, bodyActor = state.bodyActor;
    // Stop motion first so a later stop call cannot cancel the clothing restoration transition.
    for (const active of new Set([...state.activeActors, equippedActor, actor, bodyActor].filter(Boolean))) {
      if (typeof active.stop === 'function') active.stop();
      if (active.dancing !== undefined) active.dancing = false;
    }
    state.activeActors = [];
    if (window.Duet && typeof window.Duet.stop === 'function') window.Duet.stop();
    if (whole && whole.stop) whole.stop();
    for (const attached of new Set([equippedActor, actor].filter(Boolean))) {
      if (attached.stand) attached.stand.hold = null;
    }
    state.equipped = null;
    state.equippedActor = null;
    if (state.bodyState === 'partial') {
      const target = { bare: 0, leg: 1.93, arm: 1.97 };
      if (bodyActor && bodyActor.pu && bodyActor.pu.three && typeof bodyActor.change === 'function') {
        if (bodyActor.change(target, () => bodyActor.worn(target))) state.bodyState = 'clothed';
      } else if (whole && typeof whole.setBodyCoverage === 'function' && whole.setBodyCoverage('clothed')) {
        state.bodyState = 'clothed';
      }
    }
    state.bodyActor = null;
    return result(true, 'CONSENT_REVOKED', 'Scene stopped, consent withdrawn, and attached accessories cleared. Clothing was restored where the renderer supported it.');
  };
  const participantsReady = actors => Array.isArray(actors) && actors.length >= 1 && actors.length <= 10 && actors.every(a => a && typeof a.id === 'string' && a.id.trim()) && new Set(actors.map(a => a.id)).size === actors.length && actors.every(a => adult(a) && state.consent[a.id] && state.consent[a.id].explicit);
  const beginScene = (sceneId, actors) => {
    const id = String(sceneId || '').trim().slice(0, 80);
    if (!state.enabled || !id) return result(false, 'CONSENT_REQUIRED', 'Adult mode and a valid scene identifier are required.');
    // Consent is scoped to one scene. Moving directly to another scene must stop the old one and collect fresh consent.
    if (state.sceneId && state.sceneId !== id && !state.stopped) {
      revokeConsent();
      return result(false, 'CONSENT_REQUIRED', 'The previous scene was stopped. Every participant must opt in again for this new scene.');
    }
    if (!participantsReady(actors)) return result(false, 'CONSENT_REQUIRED', 'Every participant must confirm adult status and consent to this scene.');
    state.sceneId = id; state.stopped = false; state.intensity = 0;
    return result(true, 'SCENE_READY', 'Scene started with current participant consent.');
  };
  const setEnabled = (on, actors) => {
    if (!on) { state.enabled = false; revokeConsent(); return result(true, 'ADULT_MODE_OFF', 'Adult scene mode is off.'); }
    if (!Array.isArray(actors) || !actors.length || actors.some(a => !adult(a))) return result(false, 'ADULT_ONLY', 'Every participant must explicitly self-confirm that they are 18 or older.');
    state.enabled = true;
    return result(true, 'ADULT_MODE_READY', 'Adult mode enabled. Scene-specific consent is still required.');
  };
  const tools = {
    set_body_state(args = {}, ctx = {}) {
      if (!state.enabled || !participantsReady(ctx.actors)) return result(false, 'CONSENT_REQUIRED', 'Adult mode and current scene consent are required.');
      const s = String(args.state || '');
      if (!TOOLS.set_body_state.states.includes(s)) return result(false, 'INVALID_BODY_STATE', 'Unknown body state.');
      if (s === 'nude') return result(false, 'ASSET_NOT_IMPLEMENTED', 'No verified nude anatomy mesh is registered. No visual change was made.');
      const roomActor = ctx.actor;
      if (roomActor && roomActor.pu && roomActor.pu.three && typeof roomActor.change === 'function') {
        const target = s === 'partial' ? { bare: 1, leg: .55, arm: .14 } : { bare: 0, leg: 1.93, arm: 1.97 };
        if (!roomActor.change(target, () => roomActor.worn(target))) return result(false, 'RENDER_FAILED', 'The room character clothing transition could not start. The selected state was not applied.');
        state.bodyState = s;
        state.bodyActor = s === 'partial' ? roomActor : null;
        return result(true, 'BODY_STATE_SET', s === 'partial' ? 'Limited partial clothing state applied to your room character: exposed arms, lower legs, and bare feet. No nude anatomy is shown.' : 'The room character clothing baseline is being restored.');
      }
      if (!window.Whole || typeof window.Whole.setBodyCoverage !== 'function') return result(false, 'RENDERER_UNAVAILABLE', 'Open the 3D whole-body view first; its clothing renderer is not ready.');
      if (!window.Whole.setBodyCoverage(s)) return result(false, 'RENDER_FAILED', 'The existing clothing transition could not start. The selected state was not applied.');
      state.bodyState = s;
      state.bodyActor = null;
      return result(true, 'BODY_STATE_SET', s === 'partial' ? 'Partial clothing state applied: exposed arms, lower legs, and bare feet. No genital or nude anatomy is shown.' : 'Fully clothed baseline restored through the existing clothing-change animation.');
    },
    equip_toy(args = {}, ctx = {}) {
      if (!state.enabled || !participantsReady(ctx.actors)) return result(false, 'CONSENT_REQUIRED', 'Adult mode and current scene consent are required.');
      if (!args.toy_id || !TOOLS.equip_toy.attachments.includes(args.attachment)) return result(false, 'INVALID_PROP', 'A known toy asset and supported attachment slot are required.');
      const catalogue = window.AdultPropAssets, whole = window.Whole, actor = ctx.actor || whole && whole.me;
      if (!catalogue || !catalogue.has(args.toy_id)) return result(false, 'ASSET_NOT_IMPLEMENTED', 'That accessory sprite is not registered.');
      if (!actor || !actor.pu || !actor.pu.three) return result(false, 'RENDERER_UNAVAILABLE', 'Open a 3D whole-body character before attaching an accessory.');
      const slot = catalogue.slots[args.attachment]; if (!slot) return result(false, 'INVALID_ATTACHMENT', 'The attachment slot is not registered.');
      actor.stand = actor.stand || { yaw: 0, ox: 0, oz: 0, hold: null };
      actor.stand.hold = { k: args.toy_id, joint: slot.joint, jointOffset: slot.offset, s: .82, top: 1 };
      state.equipped = { id: args.toy_id, attachment: args.attachment };
      state.equippedActor = actor;
      return result(true, 'PROP_ATTACHED', catalogue.assets[args.toy_id].label + ' attached at ' + args.attachment + '. This is a 2D accessory sprite anchored to the 3D skeleton, not a separate deforming 3D mesh.');
    },
    start_act(args = {}, ctx = {}) {
      if (!state.enabled || !participantsReady(ctx.actors)) return result(false, 'CONSENT_REQUIRED', 'Adult mode and current scene consent are required.');
      if (!args.act_id || !Array.isArray(args.participants) || args.participants.length < 1 || args.participants.length > 2) return result(false, 'INVALID_ACT', 'A registered act and one or two choreography participants are required.');
      const activeIds = new Set(ctx.actors.map(a => a.id));
      if (args.participants.some(id => !activeIds.has(id) || !state.consent[id])) return result(false, 'CONSENT_REQUIRED', 'Every choreography participant must be present in this scene and included in its active consent set.');
      const whole = window.Whole, actor = ctx.actor || whole && whole.me, duet = ctx.duet || window.Duet;
      const solo = { solo_dance: 'dance', solo_stretch: 'stretch', solo_yoga: 'yoga', solo_wave: 'wave' };
      const partner = { partner_kiss: 'kiss', partner_cuddle: 'cuddle', partner_slow_dance: 'slow dance', partner_cheek_kiss: 'kiss on the cheek', partner_forehead_touch: 'foreheads together' };
      if (solo[args.act_id]) {
        if (args.participants.length !== 1 || !actor || !actor.pu || !actor.pu.three) return result(false, 'ANIMATION_UNAVAILABLE', 'A ready 3D room actor is required for this movement.');
        if (args.act_id === 'solo_dance' && typeof actor.startDanceAt === 'function') {
          if (!actor.startDanceAt(ctx.startAt)) return result(false, 'ANIMATION_UNAVAILABLE', 'The room actor does not have the registered dance clip.');
        } else {
          if (!actor.has(solo[args.act_id])) return result(false, 'ANIMATION_UNAVAILABLE', 'The selected solo movement is not available on this 3D actor.');
          if (!actor.go(solo[args.act_id])) return result(false, 'ANIMATION_FAILED', 'The solo movement could not be queued.');
        }
        if (!state.activeActors.includes(actor)) state.activeActors.push(actor);
        return result(true, 'ACT_STARTED', 'Started the existing solo ' + args.act_id.replace('solo_', '') + ' movement clip.');
      }
      if (partner[args.act_id]) {
        if (args.participants.length !== 2) return result(false, 'INVALID_ACT', 'Partner choreography requires exactly two consenting participants.');
        if (args.act_id === 'partner_slow_dance' && Array.isArray(ctx.partnerActors) && ctx.partnerActors.length === 2) {
          const pair = ctx.partnerActors;
          if (pair.some(a => !a || !a.pu || !a.pu.three || typeof a.startDanceAt !== 'function' || !a.has('dance big'))) return result(false, 'ANIMATION_UNAVAILABLE', 'Both room avatars must have the 3D dance clip loaded.');
          pair.forEach((a, i) => { a.stand = { ...(a.stand || {}), yaw: i === 0 ? 1.12 : -1.12 }; });
          if (!pair.every(a => a.startDanceAt(ctx.startAt))) { pair.forEach(a => a.stop()); return result(false, 'ANIMATION_FAILED', 'The synchronized dance could not start on both room avatars.'); }
          for (const active of pair) if (!state.activeActors.includes(active)) state.activeActors.push(active);
          return result(true, 'ACT_STARTED', 'Started synchronized slow-dance movement on both consenting room avatars.');
        }
        if (!duet || !duet.on || !whole || !whole.on) return result(false, 'ANIMATION_UNAVAILABLE', 'This partner movement is not connected to shared-room avatars yet.');
        if (!duet.go(partner[args.act_id])) return result(false, 'ANIMATION_FAILED', 'The existing partner choreography could not start.');
        return result(true, 'ACT_STARTED', 'Started existing non-explicit partner choreography: ' + args.act_id.replace('partner_', '').replaceAll('_', ' ') + '.');
      }
      return result(false, 'ANIMATION_NOT_IMPLEMENTED', 'That explicit adult act has no authored and tested animation sequence. No animation was started.');
    },
    change_intensity(args = {}, ctx = {}) {
      if (!state.enabled || !participantsReady(ctx.actors)) return result(false, 'CONSENT_REQUIRED', 'Adult mode and current scene consent are required.');
      const n = Number(args.level);
      if (!Number.isInteger(n) || n < 0 || n > 5) return result(false, 'INVALID_INTENSITY', 'Intensity must be an integer from 0 to 5.');
      const ceiling = Math.min(...ctx.actors.map(a => state.consent[a.id].intensityMax));
      if (n > ceiling) return result(false, 'INTENSITY_LIMIT', 'The requested intensity exceeds a participant’s limit.');
      state.intensity = n;
      return result(true, 'INTENSITY_SET', 'Intensity updated within all participant limits.');
    },
    stop_scene() { revokeConsent(); return result(true, 'SCENE_STOPPED', 'Scene stopped and attached accessory cleared.'); }
  };
  const promptFor = role => {
    const r = ROLES[role];
    if (!r) throw Error('Unknown adult specialist role: ' + role);
    return [
      'You are the ' + r.name + ' in Face to face.',
      'Your bounded responsibility: ' + r.scope,
      'Rules: ' + r.rules,
      'Project constraints: adult-only invented characters; preserve existing clothing transitions; no API spending outside the owner-configured provider; private keys and private instructions remain on the owner phone.',
      'Return concise JSON only when asked for a structured plan. Use only these tool names: ' + Object.keys(TOOLS).join(', ') + '. Do not claim a tool ran; the runtime executes and verifies it.'
    ].join('\n');
  };
  async function ask(role, task, context = {}) {
    if (!window.Mind || !Mind.ready()) throw Error('Configure the owner’s AI in Friends > My AI first.');
    const system = promptFor(role);
    const input = JSON.stringify({ task: String(task || '').slice(0, 5000), context: clone(context) });
    return Mind.ask(system, [{ role: 'user', content: input }], { max: 1800 });
  }
  async function plan(task, context = {}) {
    const roles = ['AI_SCENE_AGENT', 'BODY_SYSTEM_AGENT', 'PROPS_INTERACTION_AGENT', 'ANIMATION_AGENT', 'QA_RELEASE_AGENT'];
    const notes = [];
    for (const role of roles) notes.push({ role, output: await ask(role, task, { ...context, specialistNotes: notes.map(n => ({ role: n.role, output: n.output })) }) });
    return { version: VERSION, notes };
  }
  window.AdultAgents = Object.freeze({
    version: VERSION, roles: ROLES, toolDefinitions: TOOLS, state,
    promptFor, ask, plan, tools, beginScene,
    enable: setEnabled, consent: grantConsent, revokeConsent,
    status: () => ({ enabled: state.enabled, bodyState: state.bodyState, intensity: state.intensity, stopped: state.stopped, equipped: state.equipped, consentedParticipants: Object.keys(state.consent) }),
    execute(name, args, context) {
      const fn = tools[name];
      if (!fn) return result(false, 'UNKNOWN_TOOL', 'Tool is not registered.');
      if (name !== 'stop_scene' && state.stopped) return result(false, 'SCENE_STOPPED', 'Start a newly consented scene first.');
      return fn(args, context);
    }
  });
})();
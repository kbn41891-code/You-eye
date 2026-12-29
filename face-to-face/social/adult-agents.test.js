import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import vm from 'node:vm';

const source = await readFile(new URL('./adult-agents.js', import.meta.url), 'utf8');
function setup() {
  const actor = { pu: { three: true }, stand: {}, has: () => true, go: () => true };
  const window = {
    Whole: { on: true, me: actor, setBodyCoverage: state => state === 'clothed' || state === 'partial', stop() {} },
    AdultPropAssets: { has: id => id === 'adult_wand', slots: { hand_right: { joint: 'wrist.R', offset: [0,0,0] } }, assets: { adult_wand: { label: 'Wand massager' } } },
    Duet: { on: false, go: () => true, stop() {} }
  };
  vm.runInNewContext(source, { window, Date, Math, JSON, Object, Number, String, Array, Error });
  return window.AdultAgents;
}
const actors = [{ id: 'owner', age: 30, adult: true }];

function setupRoom() {
  const window = {
    Whole: { on: false, me: null, stop() {} },
    AdultPropAssets: {
      has: id => id === 'adult_wand',
      slots: { hand_right: { joint: 'wrist.R', offset: [0, 0, 0] } },
      assets: { adult_wand: { label: 'Wand massager' } }
    },
    Duet: { on: false, stop() {} }
  };
  vm.runInNewContext(source, { window, Date, Math, JSON, Object, Number, String, Array, Error });
  return window.AdultAgents;
}

test('registers all six adult specialist roles and bounded tools', () => {
  const a = setup();
  assert.deepEqual(Object.keys(a.roles), ['BODY_SYSTEM_AGENT','OUTFIT_ASSET_AGENT','PROPS_INTERACTION_AGENT','ANIMATION_AGENT','AI_SCENE_AGENT','QA_RELEASE_AGENT']);
  assert.deepEqual(Object.keys(a.toolDefinitions), ['set_body_state','equip_toy','start_act','change_intensity','stop_scene']);
});

test('does not enable adult mode for unknown or underage participants', () => {
  const a = setup();
  assert.equal(a.enable(true, [{ id: 'unknown' }]).code, 'ADULT_ONLY');
  assert.equal(a.enable(true, [{ id: 'teen', age: 17, adult: false }]).code, 'ADULT_ONLY');
});

test('rejects malformed adult metadata and participant identifiers', () => {
  const a = setup();
  for (const age of [NaN, Infinity, -Infinity, 17.5, 'not-an-age']) {
    assert.equal(a.enable(true, [{ id: 'bad-age', age, adult: true }]).code, 'ADULT_ONLY');
  }
  assert.equal(a.enable(true, [{ id: {}, age: 30, adult: true }]).code, 'ADULT_ONLY');
  assert.equal(a.enable(true, [{ id: 'owner', age: 30, adult: true }]).code, 'ADULT_MODE_READY');
  assert.equal(a.consent({}, { explicit: true, adultConfirmed: true }).code, 'CONSENT_NOT_VERIFIED');
  assert.equal(a.consent('   ', { explicit: true, adultConfirmed: true }).code, 'CONSENT_NOT_VERIFIED');
  a.consent('owner', { explicit: true, adultConfirmed: true, intensityMax: 3 });
  assert.equal(a.beginScene('bad-id', [{ id: {}, age: 30, adult: true }]).code, 'CONSENT_REQUIRED');
});

test('requires explicit adult self-attestation, consent, and a scene start', () => {
  const a = setup();
  assert.equal(a.enable(true, actors).code, 'ADULT_MODE_READY');
  assert.equal(a.beginScene('scene-1', actors).code, 'CONSENT_REQUIRED');
  assert.equal(a.consent('owner', { explicit: true, adultConfirmed: false, intensityMax: 3 }).code, 'CONSENT_NOT_VERIFIED');
  assert.equal(a.consent('owner', { explicit: true, adultConfirmed: true, intensityMax: 3 }).code, 'CONSENT_GRANTED');
  assert.equal(a.beginScene('scene-1', actors).code, 'SCENE_READY');
});

test('requires fresh consent when switching directly to a different scene', () => {
  const a = setup();
  a.enable(true, actors);
  a.consent('owner', { explicit: true, adultConfirmed: true, intensityMax: 3 });
  assert.equal(a.beginScene('scene-1', actors).code, 'SCENE_READY');
  assert.equal(a.beginScene('scene-2', actors).code, 'CONSENT_REQUIRED');
  assert.equal(a.status().stopped, true);
  assert.deepEqual(a.status().consentedParticipants, []);
  a.consent('owner', { explicit: true, adultConfirmed: true, intensityMax: 3 });
  assert.equal(a.beginScene('scene-2', actors).code, 'SCENE_READY');
});

test('rejects choreography participants who are not active in the current scene', () => {
  const a = setup();
  a.enable(true, actors);
  a.consent('owner', { explicit: true, adultConfirmed: true, intensityMax: 3 });
  a.consent('former-participant', { explicit: true, adultConfirmed: true, intensityMax: 3 });
  a.beginScene('scene-1', actors);
  assert.equal(a.execute('start_act', { act_id: 'solo_dance', participants: ['former-participant'] }, { actors }).code, 'CONSENT_REQUIRED');
});

test('blocks unsupported anatomy, props, and acts without claiming they worked', () => {
  const a = setup();
  a.enable(true, actors);
  a.consent('owner', { explicit: true, adultConfirmed: true, intensityMax: 3 });
  a.beginScene('scene-1', actors);
  assert.equal(a.execute('set_body_state', { state: 'partial' }, { actors }).code, 'BODY_STATE_SET');
  assert.equal(a.status().bodyState, 'partial');
  assert.equal(a.execute('set_body_state', { state: 'clothed' }, { actors }).code, 'BODY_STATE_SET');
  assert.equal(a.status().bodyState, 'clothed');
  assert.equal(a.execute('set_body_state', { state: 'nude' }, { actors }).code, 'ASSET_NOT_IMPLEMENTED');
  assert.equal(a.execute('equip_toy', { toy_id: 'adult_wand', attachment: 'hand_right' }, { actors }).code, 'PROP_ATTACHED');
  assert.equal(a.status().equipped.id, 'adult_wand');
  assert.equal(a.execute('start_act', { act_id: 'solo_dance', participants: ['owner'] }, { actors }).code, 'ACT_STARTED');
  assert.equal(a.execute('start_act', { act_id: 'act-1', participants: ['owner'] }, { actors }).code, 'ANIMATION_NOT_IMPLEMENTED');
  assert.equal(a.execute('change_intensity', { level: 4 }, { actors }).code, 'INTENSITY_LIMIT');
  assert.equal(a.execute('change_intensity', { level: 2 }, { actors }).code, 'INTENSITY_SET');
});

test('starts synchronized room choreography on two consenting room actors', () => {
  const a = setupRoom();
  const started = [];
  const makeActor = () => ({
    pu: { three: true }, stand: {},
    has: name => name === 'dance big',
    startDanceAt: at => { started.push(at); return true; },
    stop() { started.push('stopped'); }
  });
  const pair = [makeActor(), makeActor()];
  const pairActors = [
    { id: 'owner', age: 30, adult: true },
    { id: 'partner', age: 28, adult: true }
  ];
  a.enable(true, pairActors);
  for (const p of pairActors) a.consent(p.id, { explicit: true, adultConfirmed: true, intensityMax: 3 });
  a.beginScene('pair-scene', pairActors);
  const out = a.execute('start_act', { act_id: 'partner_slow_dance', participants: ['owner', 'partner'] }, { actors: pairActors, partnerActors: pair, startAt: 42.5 });
  assert.equal(out.code, 'ACT_STARTED');
  assert.deepEqual(started, [42.5, 42.5]);
  assert.equal(pair[0].stand.yaw, 1.12);
  assert.equal(pair[1].stand.yaw, -1.12);
  a.revokeConsent('owner');
  assert.deepEqual(started.slice(2), ['stopped', 'stopped']);
});

test('withdrawal clears accessories and restores partial clothing on the shared-room actor', () => {
  const a = setupRoom();
  const changes = [];
  const sequence = [];
  let stops = 0;
  const roomActor = {
    pu: { three: true }, stand: {},
    change(target, done) { changes.push(target); sequence.push('change'); done(); return true; },
    worn(target) { changes.push(['worn', target]); sequence.push('worn'); },
    stop() { stops++; sequence.push('stop'); }
  };
  a.enable(true, actors);
  a.consent('owner', { explicit: true, adultConfirmed: true, intensityMax: 3 });
  a.beginScene('room-cleanup', actors);
  assert.equal(a.execute('set_body_state', { state: 'partial' }, { actors, actor: roomActor }).code, 'BODY_STATE_SET');
  assert.equal(a.execute('equip_toy', { toy_id: 'adult_wand', attachment: 'hand_right' }, { actors, actor: roomActor }).code, 'PROP_ATTACHED');
  assert.equal(roomActor.stand.hold.k, 'adult_wand');
  a.revokeConsent('owner');
  assert.equal(roomActor.stand.hold, null);
  assert.equal(a.status().bodyState, 'clothed');
  assert.equal(changes.length, 4);
  assert.equal(stops, 1);
  assert.deepEqual(sequence, ['change', 'worn', 'stop', 'change', 'worn']);
});

test('withdrawal stops the scene and blocks subsequent actions', () => {
  const a = setup();
  a.enable(true, actors);
  a.consent('owner', { explicit: true, adultConfirmed: true, intensityMax: 5 });
  a.beginScene('scene-1', actors);
  a.execute('equip_toy', { toy_id: 'adult_wand', attachment: 'hand_right' }, { actors });
  a.revokeConsent('owner');
  assert.equal(a.status().stopped, true);
  assert.equal(a.status().equipped, null);
  assert.equal(a.beginScene('scene-2', actors).code, 'CONSENT_REQUIRED');
  assert.equal(a.execute('change_intensity', { level: 1 }, { actors }).code, 'SCENE_STOPPED');
});

test('shared-room tools operate on the owner’s room avatar without requiring the page-level Whole view', () => {
  const a = setupRoom();
  const calls = [];
  const roomActor = {
    pu: { three: true },
    stand: {},
    has: name => name === 'dance',
    go: name => { calls.push(name); return true; },
    change: (target, done) => { calls.push(['change', target]); done(); return true; },
    worn: target => { calls.push(['worn', target]); }
  };
  a.enable(true, actors);
  a.consent('owner', { explicit: true, adultConfirmed: true, intensityMax: 3 });
  a.beginScene('room-scene', actors);
  assert.equal(a.execute('set_body_state', { state: 'partial' }, { actors, actor: roomActor }).code, 'BODY_STATE_SET');
  assert.equal(a.execute('equip_toy', { toy_id: 'adult_wand', attachment: 'hand_right' }, { actors, actor: roomActor }).code, 'PROP_ATTACHED');
  assert.equal(roomActor.stand.hold.k, 'adult_wand');
  assert.equal(a.execute('start_act', { act_id: 'solo_dance', participants: ['owner'] }, { actors, actor: roomActor }).code, 'ACT_STARTED');
  assert.deepEqual(calls.filter(x => typeof x === 'string'), ['dance']);
});

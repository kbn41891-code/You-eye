// Small, phone-first wardrobe and ordinary-movement panel. Loaded after Whole.
(() => {
  if (window.__wardrobeMenuInstalled) return;
  window.__wardrobeMenuInstalled = true;
  const css = document.createElement('style');
  css.textContent = `
    #wardrobe-menu{position:fixed;right:12px;bottom:12px;z-index:100000;
      display:flex;flex-direction:column;align-items:flex-end;gap:8px;
      color:#fff;font:14px/1.35 system-ui,sans-serif;pointer-events:auto}
    #wardrobe-menu button{appearance:none;border:1px solid #555565;border-radius:12px;
      min-height:48px;padding:11px 14px;background:#242431;color:#fff;
      font:inherit;font-size:14px;touch-action:manipulation}
    #wardrobe-menu button:active{background:#45455a}
    #wardrobe-menu .toggle{background:#7a3650;font-weight:700;min-width:76px}
    #wardrobe-menu .panel{display:none;flex-direction:column;gap:8px;
      width:min(88vw,320px);max-height:70vh;overflow:auto;padding:12px;
      border:1px solid #4b4b5a;border-radius:16px;background:rgba(18,18,27,.97);
      box-shadow:0 8px 32px #0009}
    #wardrobe-menu .panel.open{display:flex}
    #wardrobe-menu .group{display:flex;flex-direction:column;gap:6px}
    #wardrobe-menu .heading{font-size:11px;letter-spacing:.09em;text-transform:uppercase;color:#aaaab8}
    #wardrobe-menu .buttons{display:grid;grid-template-columns:1fr 1fr;gap:7px}
    #wardrobe-menu .status{min-height:18px;color:#c9c9d3;font-size:12px}
    #wardrobe-menu button.stop{background:#603333}
  `;
  document.head.append(css);
  const root = document.createElement('section');
  root.id = 'wardrobe-menu';
  root.innerHTML = `
    <div class="panel" aria-label="Character controls">
      <div class="status" aria-live="polite">Character controls</div>
      <div class="group"><div class="heading">Outer clothing</div>
        <div class="buttons">
          <button data-phrase="take shirt off">Remove shirt</button>
          <button data-phrase="take trousers off">Remove trousers</button>
          <button data-phrase="put shirt on">Put shirt on</button>
          <button data-phrase="put trousers on">Put trousers on</button>
          <button data-phrase="put clothes on">Restore outfit</button>
        </div>
      </div>
      <div class="group"><div class="heading">Fit</div>
        <div class="buttons">
          <button data-phrase="sleeveless">Sleeveless</button>
          <button data-phrase="short sleeves">Short sleeves</button>
          <button data-phrase="long sleeves">Long sleeves</button>
          <button data-phrase="shorts">Shorts</button>
          <button data-phrase="long pants">Full-length trousers</button>
        </div>
      </div>
      <div class="group"><div class="heading">Movement</div>
        <div class="buttons">
          <button data-move="wave">Wave</button>
          <button data-move="dance">Dance</button>
          <button data-move="stretch">Stretch</button>
          <button data-move="bow">Bow</button>
        </div>
      </div>
      <button class="stop" data-stop>Stop current movement</button>
    </div>
    <button class="toggle" type="button" aria-expanded="false">Controls</button>`;
  document.body.append(root);
  const panel = root.querySelector('.panel');
  const toggle = root.querySelector('.toggle');
  const status = root.querySelector('.status');
  const sayStatus = value => { status.textContent = value; };
  root.addEventListener('pointerdown', e => e.stopPropagation());
  root.addEventListener('touchstart', e => e.stopPropagation(), {passive:true});
  toggle.addEventListener('click', () => {
    const open = !panel.classList.contains('open');
    panel.classList.toggle('open', open);
    toggle.setAttribute('aria-expanded', String(open));
  });
  const ensureWhole = async () => {
    const W = window.Whole;
    if (!W) throw new Error('Whole-body controls are not available on this screen.');
    if (!W.on && !(await W.open())) throw new Error('Could not open the whole-body view.');
    if (!W.me || !W.me.pu || !W.me.pu.three) throw new Error('The 3D character is not ready yet.');
    return W;
  };
  root.querySelectorAll('[data-phrase]').forEach(button => button.addEventListener('click', async () => {
    root.querySelectorAll('button').forEach(b => b.disabled = true);
    try {
      const W = await ensureWhole();
      const accepted = W.say(button.dataset.phrase);
      if (!accepted) throw new Error('That wardrobe change could not be started.');
      sayStatus('Running: ' + button.textContent);
    } catch (e) { sayStatus(e.message || 'Could not apply that change.'); }
    finally { root.querySelectorAll('button').forEach(b => b.disabled = false); }
  }));
  root.querySelectorAll('[data-move]').forEach(button => button.addEventListener('click', async () => {
    root.querySelectorAll('button').forEach(b => b.disabled = true);
    try {
      const W = await ensureWhole();
      const n = await W.perform(button.dataset.move);
      if (!n) throw new Error('That movement is not available.');
      sayStatus('Playing: ' + button.textContent);
    } catch (e) { sayStatus(e.message || 'Could not start that movement.'); }
    finally { root.querySelectorAll('button').forEach(b => b.disabled = false); }
  }));
  root.querySelector('[data-stop]').addEventListener('click', () => {
    if (window.Whole) Whole.stop();
    sayStatus('Stopped the current movement.');
  });
})();
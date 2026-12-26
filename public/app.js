(() => {
  const $ = (q) => document.querySelector(q);
  const root = $('#root'), film = $('#film'), skip = $('#skip'), form = $('#form'), status = $('#status'), send = $('#send');
  const TEAMS = { ops: 'Operations and event management', tech: 'Technical team', design: 'Design team' };
  const QUESTIONS = ['whyteam', 'whyecell', 'quality', 'batchmates', 'fix', 'hours'];
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode */ } },
    del(k) { try { localStorage.removeItem(k); } catch (e) { /* private mode */ } }
  };

  /* ---------- Intro ---------- */
  // The page opens on a still of the garage, so the intro is always the first thing people see.
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)');
  let run = null, timers = [];
  const clear = () => { timers.forEach(clearTimeout); timers = []; };

  function finish() {
    run = null;
    clear(); film.pause();
    root.className = 'still'; skip.hidden = true;
  }
  // Slow connection, or the phone blocks autoplay (low power mode): hold the still, then bring in the form.
  function short() {
    clear(); film.pause();
    root.className = 'play short';
    timers.push(setTimeout(() => { skip.hidden = true; }, 1100), setTimeout(finish, 2200));
  }
  function play() {
    const me = run = {};
    clear();
    window.scrollTo(0, 0);
    root.className = 'load'; skip.hidden = false;
    if (!film.src) film.src = window.innerWidth <= 640 ? 'img/phone.mp4' : 'img/wide.mp4';
    timers.push(setTimeout(() => { if (run === me) short(); }, 3000));
    film.muted = true;
    film.currentTime = 0;
    film.play().then(() => {
      if (run !== me || root.className !== 'load') return;
      clear();
      root.className = 'play';
      timers.push(setTimeout(() => { skip.hidden = true; }, 3600), setTimeout(finish, 4700));
    }).catch(() => { if (run === me && root.className === 'load') short(); });
  }
  skip.onclick = finish;
  $('#replay').onclick = play;
  calm.addEventListener('change', () => { if (calm.matches) finish(); });
  if (calm.matches) finish(); else play();

  /* ---------- Form ---------- */
  let order = [], busy = false;
  const setErr = (k, m) => {
    $('#err-' + k).textContent = m || '';
    const el = form.elements[k];
    if (el && el.setAttribute) el.setAttribute('aria-invalid', m ? 'true' : 'false');
  };
  const rollOf = (v) => {
    const m = String(v || '').toUpperCase().replace(/[^A-Z0-9]/g, '').match(/^(20\d{2})([A-Z]{2,4})(\d{3})$/);
    return m ? `${m[1]}${m[2]}-${m[3]}` : null;
  };
  const phoneOf = (v) => {
    const d = String(v || '').replace(/\D/g, '').replace(/^(?:0|91)(?=\d{10}$)/, '');
    return /^[6-9]\d{9}$/.test(d) ? d : null;
  };
  function paintTeams() {
    document.querySelectorAll('[data-team]').forEach((b) => {
      const n = order.indexOf(b.dataset.team) + 1;
      b.setAttribute('aria-pressed', String(n > 0));
      b.querySelector('b').textContent = n || '';
    });
  }
  function save() {
    const d = { order };
    ['name', 'roll', 'phone', ...QUESTIONS].forEach((k) => { d[k] = form.elements[k].value; });
    store.set('ecell-draft', JSON.stringify(d));
  }
  try {
    const d = JSON.parse(store.get('ecell-draft') || '{}');
    ['name', 'roll', 'phone', ...QUESTIONS].forEach((k) => { if (typeof d[k] === 'string') form.elements[k].value = d[k]; });
    if (Array.isArray(d.order)) order = d.order.filter((k, i, a) => TEAMS[k] && a.indexOf(k) === i);
  } catch (e) { /* ignore a broken draft */ }
  paintTeams();

  document.querySelectorAll('[data-team]').forEach((b) => {
    b.onclick = () => {
      const k = b.dataset.team;
      order = order.includes(k) ? order.filter((x) => x !== k) : order.concat(k);
      paintTeams(); setErr('teams', ''); save();
    };
  });
  form.addEventListener('input', (e) => { if (e.target.name) setErr(e.target.name, ''); save(); });
  form.elements.roll.addEventListener('blur', (e) => {
    const v = e.target.value.trim();
    if (!v) return;
    e.target.value = rollOf(v) || v.toUpperCase();
    setErr('roll', rollOf(v) ? '' : 'Use the format 2026IMG-099.');
    save();
  });

  // This key is meant to be public. It can only submit a registration, never read one.
  const call = (fn, body) => fetch(`${window.REGISTRATION.url}/rest/v1/rpc/${fn}`, {
    method: 'POST',
    headers: { apikey: window.REGISTRATION.key, 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });

  const MESSAGES = {
    closed: 'Registration is closed right now.',
    duplicate: 'This roll number is already registered. If you need to change something, contact E-Cell.',
    invalid: "Something in the form didn't go through. Check your answers and try again."
  };

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (busy) return;
    const val = (k) => form.elements[k].value.trim(), errors = {};
    if (!val('name')) errors.name = 'Enter your name.';
    if (!rollOf(val('roll'))) errors.roll = 'Use the format 2026IMG-099.';
    if (!phoneOf(val('phone'))) errors.phone = 'Enter a 10-digit mobile number.';
    if (order.length < 3) errors.teams = 'Rank all three teams.';
    QUESTIONS.forEach((k) => { if (!val(k)) errors[k] = 'Write a short answer.'; });
    const all = ['name', 'roll', 'phone', 'teams', ...QUESTIONS];
    all.forEach((k) => setErr(k, errors[k]));
    status.textContent = '';
    const first = all.find((k) => errors[k]);
    if (first) { (first === 'teams' ? $('[data-team]') : form.elements[first]).focus(); return; }
        const body = { name: val('name'), roll: rollOf(val('roll')), phone: phoneOf(val('phone')), teams: order.map((k) => TEAMS[k]) };
    QUESTIONS.forEach((k) => { body[k] = val(k); });
    busy = true; send.disabled = true; send.textContent = 'Submitting...';
    let res;
    try {
      const r = await call('register', { payload: body });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      res = await r.json();
    } catch (err) {
      res = null;
    }
    busy = false; send.disabled = false; send.textContent = 'Submit registration';
    if (res && res.ok) {
      store.del('ecell-draft');
      $('#done-name').textContent = body.name.split(/\s+/)[0];
      $('#done-roll').textContent = body.roll;
      $('#open').hidden = true; $('#done').hidden = false;
      window.scrollTo(0, 0); $('#done h1').focus();
    } else {
      status.textContent = res ? (MESSAGES[res.code] || MESSAGES.invalid)
        : "We couldn't confirm your registration. Your answers are saved here. Check your connection and submit again; you won't be registered twice.";
    }
  });

  // Tell people early if registration is closed, before they write six answers.
  call('registration_open', {}).then((r) => (r.ok ? r.json() : null)).then((open) => {
    if (open === false) { form.hidden = true; $('#closed').hidden = false; }
  }).catch(() => {});
})();

/* ============================================================
   F Launcher — admin dashboard
   Schema-driven editors. Behind the sign-in screen at /fasterz/login.
   ============================================================ */
(function () {
  'use strict';

  var state = { doc: null, schema: [], section: 'overview', dirty: false, pendingImage: null,
              user: null, isDefaultPassword: false,
              // Live counts for the two public queues. Null means "not read yet"; the objects carry
              // { ok, waiting, total, message } so the panel can say "could not read" instead of "none".
              counts: { partners: null, tickets: null } };

  var $ = function (sel) { return document.querySelector(sel); };

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function svg(id, cls) {
    var s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    if (cls) s.setAttribute('class', cls);
    s.setAttribute('aria-hidden', 'true');
    var u = document.createElementNS('http://www.w3.org/2000/svg', 'use');
    u.setAttribute('href', '#a-' + id);
    s.appendChild(u);
    return s;
  }
  function clone(o) { return JSON.parse(JSON.stringify(o == null ? null : o)); }

  /* ---------- path helpers ---------- */
  function pathGet(obj, path) {
    var cur = obj;
    for (var i = 0; i < path.length; i++) {
      if (cur == null) return undefined;
      cur = cur[path[i]];
    }
    return cur;
  }
  function pathSet(obj, path, val) {
    var cur = obj;
    for (var i = 0; i < path.length - 1; i++) {
      var k = path[i];
      if (cur[k] == null) cur[k] = typeof path[i + 1] === 'number' ? [] : {};
      cur = cur[k];
    }
    cur[path[path.length - 1]] = val;
  }
  function expand(k) { return String(k).split('.'); }

  /* ---------- api ---------- */
  function api(url, opts) {
    opts = opts || {};
    opts.credentials = 'same-origin';
    return fetch(url, opts).then(function (r) {
      if (r.status === 401) {
        location.replace('/fasterz/login');
        throw new Error('Session expired — sign in again.');
      }
      var ct = r.headers.get('content-type') || '';
      var body = ct.indexOf('json') > -1 ? r.json() : r.text();
      return body.then(function (data) {
        if (!r.ok) throw new Error((data && data.error) || ('HTTP ' + r.status));
        return data;
      });
    });
  }

  /* ---------- toast ---------- */
  var toastTimer;
  function toast(msg, isErr) {
    var t = $('#toast');
    t.textContent = msg;
    t.className = 'toast on' + (isErr ? ' err' : '');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.className = 'toast'; }, 2400);
  }

  /* ---------- dirty state ---------- */
  function setDirty(v) {
    state.dirty = v;
    var s = $('#status');
    s.className = 'status' + (v ? ' dirty' : '');
    s.textContent = v ? 'Unsaved changes' : 'Saved';
    $('#saveBtn').disabled = !v;
  }

  /* ---------- boot ---------- */
  function boot() {
    api('/api/session').then(function (session) {
      if (!session.authed) { location.replace('/fasterz/login'); return null; }
      state.user = session.username;
      state.isDefaultPassword = !!session.isDefaultPassword;
      var ini = document.getElementById('userInitial');
      var nm = document.getElementById('userName');
      if (ini) ini.textContent = (session.username || 'a').slice(0, 1);
      if (nm) { nm.textContent = session.username; nm.title = 'Signed in as ' + session.username; }
      return Promise.all([api('/api/content'), api('/api/schema')]);
    }).then(function (res) {
      if (!res) return;
      state.doc = res[0];
      state.schema = res[1].schema;
      buildSidebar();
      setDirty(false);
      window.addEventListener('hashchange', route);
      route();
      readQueues();
      setInterval(readQueues, 60000);
    }).catch(function (e) {
      $('#content').innerHTML = '';
      var p = el('p', 'sec-head');
      p.textContent = 'Could not load content: ' + e.message;
      $('#content').appendChild(p);
    });
  }

  function buildSidebar() {
    var nav = $('#sideNav');
    nav.innerHTML = '';

    var ov = el('button', 'nav-item');
    ov.innerHTML = '';
    ov.appendChild(svg('grid'));
    ov.appendChild(el('span', null, 'Overview'));
    ov.onclick = function () { go('overview'); };
    ov.dataset.key = 'overview';
    nav.appendChild(ov);

    nav.appendChild(el('div', 'side-group', 'Content'));
    state.schema.forEach(function (s) {
      var b = el('button', 'nav-item');
      b.dataset.key = s.key;
      b.appendChild(svg(s.icon || 'edit'));
      b.appendChild(el('span', null, s.label));
      var val = state.doc[s.key];
      if (Array.isArray(val)) b.appendChild(el('span', 'count', String(val.length)));
      b.onclick = function () { go(s.key); };
      nav.appendChild(b);
    });

    nav.appendChild(el('div', 'side-group', 'Queues'));
    [['partners', 'server', 'Partnership applications'],
     ['tickets', 'chat', 'Support tickets']].forEach(function (q) {
      var b = el('button', 'nav-item');
      b.dataset.key = q[0];
      b.appendChild(svg(q[1]));
      b.appendChild(el('span', null, q[2]));
      var badge = el('span', 'count', '');
      badge.dataset.count = q[0];
      badge.style.cssText = 'background:rgba(255,92,92,.18);color:#ff9b9b';
      badge.hidden = true;
      b.appendChild(badge);
      b.onclick = function () { go(q[0]); };
      nav.appendChild(b);
    });

    var acc = el('button', 'nav-item');
    acc.dataset.key = 'account';
    acc.appendChild(svg('lock'));
    acc.appendChild(el('span', null, 'Account & password'));
    acc.onclick = function () { go('account'); };
    nav.appendChild(acc);

    nav.appendChild(el('div', 'side-group', 'More'));
    var news = el('a', 'nav-item');
    news.href = '/news'; news.target = '_blank'; news.rel = 'noopener';
    news.appendChild(svg('chat'));
    news.appendChild(el('span', null, 'News pages (live)'));
    nav.appendChild(news);

    var out = el('button', 'nav-item');
    out.appendChild(svg('shutdown'));
    out.appendChild(el('span', null, 'Sign out (' + (state.user || '') + ')'));
    out.onclick = signOut;
    nav.appendChild(out);
  }

  function go(key) {
    state.section = key;
    if (location.hash !== '#/' + key) location.hash = '#/' + key;
    else render();
  }

  function route() {
    var key = (location.hash || '').replace(/^#\/?/, '') || 'overview';
    var known = key === 'overview' || key === 'account' || key === 'partners' || key === 'tickets' ||
                state.schema.some(function (s) { return s.key === key; });
    state.section = known ? key : 'overview';
    render();
  }

  function render() {
    document.querySelectorAll('.nav-item').forEach(function (n) {
      n.classList.toggle('on', n.dataset.key === state.section);
    });
    document.body.classList.remove('nav-open');
    if (state.section === 'overview') renderOverview();
    else if (state.section === 'account') renderAccount();
    else if (state.section === 'partners') renderPartners();
    else if (state.section === 'tickets') renderTickets();
    else renderSection(state.section);
    $('#content').scrollTop = 0;
  }


  /* ============================================================
     queues: partnership applications and support tickets
     ============================================================
     Both read from /api/admin/* , which only answers an admin session, and both write back through the same
     endpoint. Nothing a visitor submits is rendered here as HTML: it all goes in through textContent. */

  /* ---- queue counts: "is anything waiting for me?" answered at a glance ----
     A submission that landed in the database is worthless if the dashboard never says so, so the overview and
     the sidebar both show how many rows are waiting. `ok:false` from the server (missing service key, database
     down) is reported as an error, never as an empty queue. */
  function readQueues() {
    var get = function (url, waitingStatus) {
      return api(url).then(function (res) {
        var rows = (res && res.rows) || [];
        return {
          ok: !(res && res.ok === false),
          waiting: rows.filter(function (r) { return (r.status || waitingStatus) === waitingStatus; }).length,
          total: rows.length,
          message: (res && res.message) || ''
        };
      }).catch(function (e) {
        return { ok: false, waiting: 0, total: 0, message: e.message || 'request failed' };
      });
    };
    return Promise.all([get('/api/admin/partners', 'pending'), get('/api/admin/tickets', 'open')])
      .then(function (r) {
        state.counts = { partners: r[0], tickets: r[1] };
        updateCountBadges();
        return state.counts;
      });
  }

  function updateCountBadges() {
    ['partners', 'tickets'].forEach(function (k) {
      var c = state.counts[k];
      var b = document.querySelector('[data-count="' + k + '"]');
      if (!b) return;
      if (!c || !c.ok) { b.hidden = true; return; }
      b.textContent = String(c.waiting);
      b.hidden = c.waiting === 0;
    });
  }

  function queueCards(box) {
    var c = state.counts;
    var make = function (key, data, label, blurb) {
      var card = el('div', 'card');
      card.style.cssText = 'padding:16px;cursor:pointer';
      var n = el('b', null, '…');
      n.style.fontSize = '26px';
      if (data && !data.ok) { n.textContent = '!'; n.style.color = '#ff9b9b'; }
      else if (data) { n.textContent = String(data.waiting); if (data.waiting > 0) n.style.color = '#3ddc84'; }
      card.appendChild(n);
      card.appendChild(el('span', null, label));
      card.appendChild(el('p', 'card-hint',
        data && !data.ok ? ('Could not read the queue: ' + (data.message || 'unknown error'))
                          : blurb));
      card.onclick = function () { go(key); };
      box.appendChild(card);
    };
    make('partners', c.partners, 'partnership applications waiting', 'Submitted from /partnership. Approving one publishes it there.');
    make('tickets', c.tickets, 'support tickets still open', 'Submitted from /support. Reply, set a status, or close it.');
  }

  function readError(what, message) {
    var box = el('div', 'card');
    box.style.cssText = 'padding:16px;border-color:rgba(255,92,92,.4);background:rgba(255,92,92,.07)';
    var b = el('b', null, 'Could not read the ' + what + ' queue');
    b.style.color = '#ff9b9b';
    box.appendChild(b);
    box.appendChild(el('p', 'card-hint',
      (message || 'The server did not answer.') + ' — this is a failed read, NOT an empty queue. ' +
      'Submissions may still be arriving; check the server key (SUPABASE_SERVICE_ROLE_KEY) and reload.'));
    return box;
  }

  function queueHead(title, blurb, onReload) {
    var head = el('div', 'sec-head');
    head.appendChild(el('h1', null, title));
    head.appendChild(el('p', null, blurb));
    var bar = el('div');
    bar.style.cssText = 'display:flex;gap:8px;margin:14px 0 4px;flex-wrap:wrap';
    var refresh = el('button', 'btn btn-ghost');
    refresh.appendChild(svg('undo'));
    refresh.appendChild(el('span', null, 'Reload'));
    refresh.onclick = onReload;
    bar.appendChild(refresh);
    head.appendChild(bar);
    return head;
  }

  function pillFor(text, tone) {
    var p = el('span', 'status', text);
    p.style.cssText = 'padding:3px 9px;border-radius:999px;font-size:12px;letter-spacing:.02em';
    if (tone === 'ok') { p.style.background = 'rgba(31,182,106,.16)'; p.style.color = '#3ddc84'; }
    else if (tone === 'bad') { p.style.background = 'rgba(255,80,80,.16)'; p.style.color = '#ff7b7b'; }
    else { p.style.background = 'rgba(255,255,255,.09)'; }
    return p;
  }

  function fieldBlock(label, control) {
    var f = el('div', 'field');
    var top = el('div', 'field-top');
    top.appendChild(el('label', null, label));
    f.appendChild(top);
    f.appendChild(control);
    return f;
  }

  function textArea(value, rows) {
    var t = el('textarea', 'input');
    t.rows = rows || 3;
    t.value = value || '';
    t.style.cssText = 'width:100%;padding:10px;border-radius:10px;border:1px solid rgba(255,255,255,.14);' +
                      'background:rgba(255,255,255,.04);color:inherit;font:inherit;resize:vertical';
    return t;
  }

  function selectFrom(options, value) {
    var sel = el('select', 'input');
    sel.style.cssText = 'padding:9px 10px;border-radius:10px;border:1px solid rgba(255,255,255,.14);' +
                        'background:rgba(255,255,255,.04);color:inherit;font:inherit';
    options.forEach(function (o) {
      var opt = el('option', null, o[1]);
      opt.value = o[0];
      if (o[0] === value) opt.selected = true;
      sel.appendChild(opt);
    });
    return sel;
  }

  function toast(msg, bad) {
    var st = $('#status');
    if (!st) return;
    st.textContent = msg;
    st.classList.toggle('bad', !!bad);
    setTimeout(function () { st.textContent = 'Ready'; st.classList.remove('bad'); }, 4000);
  }

  function renderPartners() {
    var c = $('#content');
    c.innerHTML = '';
    var wrap = el('div', 'wrap-admin');
    wrap.appendChild(queueHead('Partnership applications',
      'Every "Apply for Partnership" submission lands here. Approving a row publishes it on /partnership — ' +
      'and its contact details appear only if "show contact publicly" is ticked.', renderPartners));
    var list = el('div', 'list');
    list.appendChild(el('p', 'card-hint', 'Loading…'));
    wrap.appendChild(list);
    c.appendChild(wrap);

    api('/api/admin/partners').then(function (res) {
      list.innerHTML = '';
      var rows = (res && res.rows) || [];
      if (res && res.ok === false) {
        list.appendChild(readError('partnership applications', res.message));
        return;
      }
      if (!rows.length) {
        list.appendChild(el('p', 'card-hint',
          'No applications yet — the queue really is empty. New submissions appear here the second they are sent.'));
        return;
      }
      rows.forEach(function (r) {
        var card = el('div', 'card');
        card.style.cssText = 'padding:16px;margin-bottom:12px';

        var top = el('div');
        top.style.cssText = 'display:flex;gap:10px;align-items:center;flex-wrap:wrap';
        top.appendChild(el('b', null, r.server_name || '(no name)'));
        top.appendChild(pillFor(r.status || 'pending', r.status === 'approved' ? 'ok' : (r.status === 'rejected' ? 'bad' : '')));
        var when = el('span', 'card-hint', (r.created_at || '').slice(0, 10));
        top.appendChild(when);
        card.appendChild(top);

        var meta = el('p', 'card-hint');
        meta.textContent = [r.region, r.player_capacity ? r.player_capacity + ' slots' : '',
                            r.server_address, r.website].filter(Boolean).join('  ·  ');
        card.appendChild(meta);

        var contact = el('p');
        contact.style.cssText = 'margin-top:8px;font-size:14px';
        contact.textContent = 'Contact: ' + (r.contact_name || '') + ' <' + (r.contact_email || '') + '>' +
                              (r.contact_discord ? ' · Discord ' + r.contact_discord : '');
        card.appendChild(contact);

        var desc = el('p');
        desc.style.cssText = 'margin-top:8px;font-size:14px;opacity:.85;white-space:pre-wrap';
        desc.textContent = r.description || '';
        card.appendChild(desc);

        var status = selectFrom([['pending', 'Pending'], ['approved', 'Approved'], ['rejected', 'Rejected']], r.status);
        var blurb = textArea(r.public_blurb || '', 2);
        blurb.placeholder = 'Public blurb shown on /partnership (leave empty to reuse the application text)';
        var note = textArea(r.admin_note || '', 2);
        note.placeholder = 'Internal note (never shown publicly)';
        var toggleWrap = el('label');
        toggleWrap.style.cssText = 'display:flex;gap:8px;align-items:center;margin-top:8px;font-size:14px';
        var toggle = el('input');
        toggle.type = 'checkbox';
        toggle.checked = !!r.contact_public;
        toggleWrap.appendChild(toggle);
        toggleWrap.appendChild(el('span', null, 'Show contact publicly (only after approval)'));

        var tools = el('div');
        tools.style.cssText = 'display:grid;gap:10px;margin-top:12px;max-width:640px';
        tools.appendChild(fieldBlock('Status', status));
        tools.appendChild(fieldBlock('Public blurb', blurb));
        tools.appendChild(fieldBlock('Internal note', note));
        tools.appendChild(toggleWrap);
        card.appendChild(tools);

        var save = el('button', 'btn btn-primary btn-sm');
        save.style.marginTop = '12px';
        save.appendChild(svg('check'));
        save.appendChild(el('span', null, 'Save'));
        save.onclick = function () {
          save.disabled = true;
          api('/api/admin/partners/' + r.id, {
            method: 'POST',
            headers: { 'content-type': 'application/json' },
            body: JSON.stringify({ status: status.value, public_blurb: blurb.value, admin_note: note.value,
                                   contact_public: toggle.checked })
          }).then(function (out) {
            save.disabled = false;
            toast(out && out.ok ? 'Saved ' + (r.server_name || '') : 'Could not save', !(out && out.ok));
            if (out && out.ok) renderPartners();
          }).catch(function () { save.disabled = false; toast('Could not save', true); });
        };
        card.appendChild(save);
        list.appendChild(card);
      });
    }).catch(function () {
      list.innerHTML = '';
      list.appendChild(el('p', 'card-hint', 'Could not load applications.'));
    });
  }

  function renderTickets() {
    var c = $('#content');
    c.innerHTML = '';
    var wrap = el('div', 'wrap-admin');
    wrap.appendChild(queueHead('Support tickets',
      'Everything sent through /support. Set a status, write the reply that goes out by email, and keep the ' +
      'priority honest.', renderTickets));
    var list = el('div', 'list');
    list.appendChild(el('p', 'card-hint', 'Loading…'));
    wrap.appendChild(list);
    c.appendChild(wrap);

    api('/api/admin/tickets').then(function (res) {
      list.innerHTML = '';
      var rows = (res && res.rows) || [];
      if (res && res.ok === false) {
        list.appendChild(readError('support tickets', res.message));
        return;
      }
      if (!rows.length) {
        list.appendChild(el('p', 'card-hint',
          'No tickets yet — the queue really is empty. New submissions appear here the second they are sent.'));
        return;
      }
      rows.forEach(function (t) {
        var card = el('div', 'card');
        card.style.cssText = 'padding:16px;margin-bottom:12px';

        var top = el('div');
        top.style.cssText = 'display:flex;gap:10px;align-items:center;flex-wrap:wrap';
        top.appendChild(el('b', null, t.subject || '(no subject)'));
        top.appendChild(pillFor(t.status || 'open', t.status === 'resolved' || t.status === 'closed' ? 'ok' : ''));
        top.appendChild(pillFor(t.priority || 'normal', t.priority === 'urgent' || t.priority === 'high' ? 'bad' : ''));
        top.appendChild(el('span', 'card-hint', (t.created_at || '').slice(0, 16).replace('T', ' ')));
        card.appendChild(top);

        var meta = el('p', 'card-hint');
        meta.textContent = (t.email || '') + ' · ' + (t.category || 'general') +
                           (t.launcher_version ? ' · launcher ' + t.launcher_version : '');
        card.appendChild(meta);

        var msg = el('p');
        msg.style.cssText = 'margin-top:8px;font-size:14px;opacity:.88;white-space:pre-wrap';
        msg.textContent = t.message || '';
        card.appendChild(msg);

        var status = selectFrom([['open', 'Open'], ['in_progress', 'In progress'], ['resolved', 'Resolved'], ['closed', 'Closed']], t.status);
        var prio = selectFrom([['low', 'Low'], ['normal', 'Normal'], ['high', 'High'], ['urgent', 'Urgent']], t.priority);
        var reply = textArea(t.admin_reply || '', 3);
        reply.placeholder = 'Reply to send to ' + (t.email || 'the player');

        var tools = el('div');
        tools.style.cssText = 'display:grid;gap:10px;margin-top:12px;max-width:640px';
        tools.appendChild(fieldBlock('Status', status));
        tools.appendChild(fieldBlock('Priority', prio));
        tools.appendChild(fieldBlock('Reply', reply));
        card.appendChild(tools);

        var save = el('button', 'btn btn-primary btn-sm');
        save.style.marginTop = '12px';
        save.appendChild(svg('check'));
        save.appendChild(el('span', null, 'Save'));
        save.onclick = function () {
          save.disabled = true;
          api('/api/admin/tickets/' + t.id, {
            method: 'POST',
            headers: { 'content-type': 'application/json' },
            body: JSON.stringify({ status: status.value, priority: prio.value, admin_reply: reply.value })
          }).then(function (out) {
            save.disabled = false;
            toast(out && out.ok ? 'Ticket saved' : 'Could not save', !(out && out.ok));
            if (out && out.ok) renderTickets();
          }).catch(function () { save.disabled = false; toast('Could not save', true); });
        };
        card.appendChild(save);
        list.appendChild(card);
      });
    }).catch(function () {
      list.innerHTML = '';
      list.appendChild(el('p', 'card-hint', 'Could not load tickets.'));
    });
  }

  /* ============================================================
     overview
     ============================================================ */
  function renderOverview() {
    var d = state.doc;
    var c = $('#content');
    c.innerHTML = '';
    var wrap = el('div', 'wrap-admin');

    var head = el('div', 'sec-head');
    head.appendChild(el('h1', null, 'Overview'));
    head.appendChild(el('p', null, 'Every section of the site is editable here. Changes save to data/site.json and show up on the public site immediately.'));
    wrap.appendChild(head);

    var notice = el('div', 'notice');
    notice.appendChild(svg('lock'));
    var nt = el('div');
    nt.innerHTML = '<b>You are signed in as <b>' + (state.user || '') + '</b>.</b> This area requires the account that lives on the server — ' +
      'there is no sign-up page, and no other credentials will work. Change the username or password under <b>Account &amp; password</b>, ' +
      'or run <code>reset_admin.py</code> on the host if you get locked out.';
    notice.appendChild(nt);
    wrap.appendChild(notice);

    if (state.isDefaultPassword) {
      var warn = el('div', 'notice');
      warn.style.borderColor = 'rgba(255,92,92,.36)';
      warn.style.background = 'rgba(255,92,92,.09)';
      warn.style.color = '#ffb0b0';
      warn.appendChild(svg('lock'));
      var wt = el('div');
      wt.innerHTML = '<b>You are still using the default password.</b> Anyone who knows it can sign in here. ' +
        'Set a new one under <b>Account &amp; password</b>.';
      warn.appendChild(wt);
      wrap.appendChild(warn);
    }

    var qg = el('div', 'group');
    qg.appendChild(el('div', 'group-head', 'Waiting for you'));
    var qb = el('div', 'group-body');
    var qcards = el('div', 'cards');
    qcards.appendChild(el('p', 'card-hint', 'Checking the queues…'));
    qb.appendChild(qcards);
    qg.appendChild(qb);
    wrap.appendChild(qg);
    readQueues().then(function () {
      qcards.innerHTML = '';
      queueCards(qcards);
    });

    var cards = el('div', 'cards');
    [
      [d.news.items.filter(function (p) { return p.published; }).length, 'news posts published'],
      [d.servers.items.length, 'servers listed'],
      [d.features.tabs.length, 'feature tabs'],
      [d.faq.items.length, 'FAQ entries'],
      [d.changelog.entries.length, 'releases in changelog'],
      [d.smallthings.items.length, 'feature cards']
    ].forEach(function (p) {
      var card = el('div', 'card');
      card.appendChild(el('b', null, String(p[0])));
      card.appendChild(el('span', null, p[1]));
      cards.appendChild(card);
    });
    wrap.appendChild(cards);

    var g = el('div', 'group');
    var gh = el('div', 'group-head', 'Quick actions');
    g.appendChild(gh);
    var gb = el('div', 'group-body');
    var quick = el('div', 'quick');

    var site = location.origin + '/';
    var linkBox = el('div', 'field');
    var lp = el('div', 'field-top');
    lp.appendChild(el('label', null, 'Public site'));
    linkBox.appendChild(lp);
    var pill = el('div', 'url-pill');
    pill.appendChild(el('span', null, site));
    var copyBtn = el('button', 'mini');
    copyBtn.appendChild(svg('copy'));
    copyBtn.title = 'Copy URL';
    copyBtn.onclick = function () {
      navigator.clipboard.writeText(site).then(function () { toast('URL copied'); });
    };
    pill.appendChild(copyBtn);
    linkBox.appendChild(pill);
    gb.appendChild(linkBox);

    function q(icon, title, sub, fn, danger) {
      var b = el('button', danger ? 'danger' : '');
      b.appendChild(svg(icon));
      var t = el('div');
      t.appendChild(el('b', null, title));
      t.appendChild(el('small', null, sub));
      b.appendChild(t);
      b.onclick = fn;
      quick.appendChild(b);
    }
    q('eye', 'Preview site', 'Open the public home page', function () { window.open('/', '_blank'); });
    q('save', 'Save changes', 'Write everything to the site', save);
    q('undo', 'Restore previous', 'Revert to the last saved version', restorePrev);
    q('download', 'Export JSON', 'Download a backup of the content', exportJson);
    q('image', 'Import JSON', 'Replace content from a backup file', importJson);
    q('trash', 'Reset content', 'Back to the shipped defaults', resetAll, true);

    gb.appendChild(quick);
    g.appendChild(gb);
    wrap.appendChild(g);

    c.appendChild(wrap);
  }

  /* ============================================================
     account
     ============================================================ */
  function renderAccount() {
    var c = $('#content');
    c.innerHTML = '';
    var wrap = el('div', 'wrap-admin');

    var head = el('div', 'sec-head');
    head.appendChild(el('h1', null, 'Account & password'));
    head.appendChild(el('p', null, 'This is the only account on the site. There is no sign-up: nothing here creates new users, it only changes the credentials you sign in with.'));
    wrap.appendChild(head);

    if (state.isDefaultPassword) {
      var warn = el('div', 'notice');
      warn.style.borderColor = 'rgba(255,92,92,.36)';
      warn.style.background = 'rgba(255,92,92,.09)';
      warn.style.color = '#ffb0b0';
      warn.appendChild(svg('lock'));
      var wt = el('div');
      wt.innerHTML = '<b>Default password in use.</b> The account is still <b>admin</b> / <b>flauncher</b>. Change it below.';
      warn.appendChild(wt);
      wrap.appendChild(warn);
    }

    var g = el('div', 'group');
    g.appendChild(el('div', 'group-head', 'Credentials'));
    var gb = el('div', 'group-body');

    function inputRow(label, type, placeholder, value) {
      var f = el('div', 'field');
      var t = el('div', 'field-top');
      t.appendChild(el('label', null, label));
      f.appendChild(t);
      var i = el('input');
      i.type = type;
      i.placeholder = placeholder || '';
      if (value != null) i.value = value;
      f.appendChild(i);
      gb.appendChild(f);
      return i;
    }

    var uIn = inputRow('Username', 'text', 'admin', state.user || '');
    var cIn = inputRow('Current password (required to save)', 'password', '••••••••');
    var nIn = inputRow('New password (leave blank to keep)', 'password', 'At least 8 characters');
    var n2In = inputRow('Repeat new password', 'password', '••••••••');

    var errBox = el('div', 'err');
    errBox.style.display = 'none';
    errBox.style.color = '#ffa8a8';
    errBox.style.background = 'rgba(255,107,107,.1)';
    errBox.style.border = '1px solid rgba(255,107,107,.34)';
    errBox.style.padding = '10px 12px';
    errBox.style.borderRadius = '9px';
    errBox.style.fontSize = '13px';
    gb.appendChild(errBox);

    var actions = el('div');
    actions.style.display = 'flex';
    actions.style.gap = '9px';
    actions.style.flexWrap = 'wrap';
    var saveBtn = el('button', 'btn btn-primary');
    saveBtn.appendChild(svg('save'));
    saveBtn.appendChild(document.createTextNode('Save account'));
    var outBtn = el('button', 'btn btn-ghost');
    outBtn.appendChild(svg('shutdown'));
    outBtn.appendChild(document.createTextNode('Sign out'));
    outBtn.onclick = signOut;
    actions.appendChild(saveBtn);
    actions.appendChild(outBtn);
    gb.appendChild(actions);

    function showErr(msg) {
      errBox.textContent = msg;
      errBox.style.display = 'block';
    }

    saveBtn.onclick = function () {
      errBox.style.display = 'none';
      if (!cIn.value) { showErr('Enter your current password to save changes.'); return; }
      if (nIn.value && nIn.value !== n2In.value) { showErr('The two new passwords do not match.'); return; }
      saveBtn.disabled = true;
      api('/api/account', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          username: uIn.value.trim(),
          currentPassword: cIn.value,
          newPassword: nIn.value || ''
        })
      }).then(function (res) {
        state.user = res.username;
        if (res.changedPassword) state.isDefaultPassword = false;
        var ini = document.getElementById('userInitial');
        var nm = document.getElementById('userName');
        if (ini) ini.textContent = res.username.slice(0, 1);
        if (nm) nm.textContent = res.username;
        buildSidebar();
        render();
        toast(res.changedPassword ? 'Account and password updated' : 'Account updated');
      }).catch(function (e) {
        showErr(e.message);
        saveBtn.disabled = false;
      });
    };

    g.appendChild(gb);
    wrap.appendChild(g);

    var info = el('div', 'group');
    info.appendChild(el('div', 'group-head', 'Notes'));
    var ib = el('div', 'group-body');
    var p1 = el('p');
    p1.style.margin = '0';
    p1.style.fontSize = '13.2px';
    p1.style.lineHeight = '1.6';
    p1.style.color = 'var(--mute)';
    p1.innerHTML = 'Passwords are stored as a PBKDF2-SHA256 hash with a per-install salt in <code>data/auth.json</code> — ' +
      'never in plain text. Sessions are signed cookies that expire after 7 days; changing the password keeps you signed in ' +
      'but changing the username signs other browsers out.';
    ib.appendChild(p1);
    var p2 = el('p');
    p2.style.margin = '10px 0 0';
    p2.style.fontSize = '13.2px';
    p2.style.color = 'var(--mute)';
    p2.innerHTML = 'Locked out? On the host run <code>python3 reset_admin.py</code> to restore the default account.';
    ib.appendChild(p2);
    info.appendChild(ib);
    wrap.appendChild(info);

    c.appendChild(wrap);
    $('#crumb').innerHTML = '';
    $('#crumb').appendChild(document.createTextNode('Account'));

    uIn.focus();
  }

  function signOut() {
    api('/api/logout', { method: 'POST' }).then(function () {
      location.replace('/fasterz/login');
    }).catch(function () {
      location.replace('/fasterz/login');
    });
  }

  /* ============================================================
     section editor
     ============================================================ */
  function renderSection(key) {
    var s = state.schema.filter(function (x) { return x.key === key; })[0];
    if (!s) return;
    var c = $('#content');
    c.innerHTML = '';
    var wrap = el('div', 'wrap-admin');

    var head = el('div', 'sec-head');
    head.appendChild(el('h1', null, s.label));
    if (s.hint) head.appendChild(el('p', null, s.hint));
    wrap.appendChild(head);

    (s.groups || []).forEach(function (group) {
      var g = el('div', 'group');
      var gh = el('div', 'group-head', group.title);
      g.appendChild(gh);
      var gb = el('div', 'group-body');
      (group.fields || []).forEach(function (f) {
        gb.appendChild(renderField(f, pathGet(state.doc, [key].concat(expand(f.k))), [key].concat(expand(f.k))));
      });
      g.appendChild(gb);
      wrap.appendChild(g);
    });

    c.appendChild(wrap);
    $('#crumb').innerHTML = '';
    $('#crumb').appendChild(document.createTextNode('Content'));
    $('#crumb').appendChild(el('span', 'crumb-sep', '/'));
    $('#crumb').appendChild(document.createTextNode(s.label));
  }

  /* ---------- field factory ---------- */
  function renderField(f, value, path) {
    var box = el('div', 'field');

    var mark = function () { setDirty(true); };

    if (f.type === 'list') return renderListField(f, value || [], path);

    var top = el('div', 'field-top');
    var lb = el('label', null, f.label || f.k);
    top.appendChild(lb);
    if (f.hint && f.type !== 'image') top.appendChild(el('span', 'help', f.hint));
    box.appendChild(top);

    if (f.type === 'bool') {
      var lab = el('label', 'toggle');
      var cb = el('input');
      cb.type = 'checkbox';
      cb.checked = !!value;
      var track = el('span', 'track');
      var lbl = el('span', 'lbl', value ? 'On' : 'Off');
      lab.appendChild(cb); lab.appendChild(track); lab.appendChild(lbl);
      cb.onchange = function () {
        pathSet(state.doc, path, cb.checked);
        lbl.textContent = cb.checked ? 'On' : 'Off';
        mark();
      };
      box.appendChild(lab);
      return box;
    }

    if (f.type === 'image') {
      var wrapI = el('div', 'img-field');
      var prev = el('div', 'img-prev');
      var setPrev = function (v) {
        prev.style.backgroundImage = v ? 'url("' + v + '")' : '';
        prev.innerHTML = '';
        if (!v) prev.appendChild(svg('image'));
      };
      setPrev(value);
      wrapI.appendChild(prev);

      var ctl = el('div', 'img-ctl');
      var row = el('div', 'img-row');
      var inp = el('input');
      inp.type = 'text';
      inp.value = value || '';
      inp.placeholder = '/static/img/… or upload a file';
      inp.oninput = function () { pathSet(state.doc, path, inp.value.trim()); setPrev(inp.value.trim()); mark(); };
      var up = el('button', 'btn btn-ghost btn-sm');
      up.appendChild(svg('image'));
      up.appendChild(document.createTextNode('Upload'));
      up.onclick = function () { pickImage(path, inp, setPrev); };
      row.appendChild(inp); row.appendChild(up);
      ctl.appendChild(row);
      var hint = el('div', 'hint', 'PNG, JPG, WebP, GIF or SVG · up to 12 MB · stored in /uploads');
      ctl.appendChild(hint);
      wrapI.appendChild(ctl);
      box.appendChild(wrapI);
      return box;
    }

    if (f.type === 'select') {
      var sel = el('select');
      (f.options || []).forEach(function (o) {
        var op = el('option', null, o);
        op.value = o;
        if (o === value) op.selected = true;
        sel.appendChild(op);
      });
      sel.onchange = function () { pathSet(state.doc, path, sel.value); mark(); };
      box.appendChild(sel);
      return box;
    }

    if (f.type === 'color') {
      var cw = el('div', 'color-wrap');
      var ci = el('input'); ci.type = 'color'; ci.value = value || '#1f6bff';
      var tx = el('input'); tx.type = 'text'; tx.value = value || '';
      ci.oninput = function () { tx.value = ci.value; pathSet(state.doc, path, ci.value); mark(); };
      tx.oninput = function () { ci.value = /^#[0-9a-f]{6}$/i.test(tx.value) ? tx.value : ci.value; pathSet(state.doc, path, tx.value); mark(); };
      cw.appendChild(ci); cw.appendChild(tx);
      box.appendChild(cw);
      return box;
    }

    if (f.type === 'link') {
      var lg = el('div');
      lg.style.display = 'grid';
      lg.style.gridTemplateColumns = '1fr 1fr';
      lg.style.gap = '8px';
      var v = value || {};
      var a = el('input'); a.type = 'text'; a.value = v.label || ''; a.placeholder = 'Label';
      var b = el('input'); b.type = 'text'; b.value = v.href || ''; b.placeholder = '/url';
      a.oninput = function () { pathSet(state.doc, path.concat('label'), a.value); mark(); };
      b.oninput = function () { pathSet(state.doc, path.concat('href'), b.value); mark(); };
      lg.appendChild(a); lg.appendChild(b);
      box.appendChild(lg);
      return box;
    }

    if (f.type === 'strings') {
      var ta = el('textarea');
      ta.rows = Math.min(8, Math.max(3, (value || []).length + 1));
      ta.value = (value || []).join('\n');
      ta.oninput = function () {
        pathSet(state.doc, path, ta.value.split('\n').map(function (s) { return s.trim(); }).filter(Boolean));
        mark();
      };
      box.appendChild(ta);
      box.appendChild(el('div', 'hint', f.hint || 'One per line'));
      return box;
    }

    if (f.type === 'number') {
      var ni = el('input'); ni.type = 'number'; ni.value = value == null ? 0 : value;
      ni.oninput = function () { pathSet(state.doc, path, Number(ni.value) || 0); mark(); };
      box.appendChild(ni);
      return box;
    }

    if (f.type === 'date') {
      var di = el('input'); di.type = 'date'; di.value = (value || '').slice(0, 10);
      di.oninput = function () { pathSet(state.doc, path, di.value); mark(); };
      box.appendChild(di);
      return box;
    }

    if (f.type === 'textarea') {
      var t2 = el('textarea');
      t2.rows = f.rows || 3;
      t2.value = value == null ? '' : value;
      t2.oninput = function () { pathSet(state.doc, path, t2.value); mark(); };
      box.appendChild(t2);
      return box;
    }

    // text / html
    var ti = el('input');
    ti.type = 'text';
    ti.value = value == null ? '' : value;
    ti.oninput = function () { pathSet(state.doc, path, ti.value); mark(); };
    box.appendChild(ti);
    return box;
  }

  /* ---------- list editor ---------- */
  function blankItem(f) {
    var o = {};
    (f.fields || []).forEach(function (sf) {
      var t = sf.type || 'text';
      var val = t === 'bool' ? false : t === 'number' ? 0 : t === 'strings' || t === 'list' ? []
        : t === 'link' ? { label: '', href: '' } : '';
      pathSet(o, expand(sf.k), val);
    });
    return o;
  }

  function itemTitle(f, item) {
    var texts = (f.fields || []).filter(function (sf) { var t = sf.type || 'text'; return t === 'text' || t === 'textarea'; });
    var prefer = ['label', 'title', 'name', 'q', 'file', 'date', 'os'];
    for (var p = 0; p < prefer.length; p++) {
      var hit = texts.filter(function (sf) { return sf.k === prefer[p]; })[0];
      if (hit) {
        var pv = pathGet(item, expand(hit.k));
        if (pv) return String(pv);
      }
    }
    if (texts[0]) {
      var v = pathGet(item, expand(texts[0].k));
      if (v) return String(v);
    }
    var sel = (f.fields || []).filter(function (sf) { return sf.type === 'select'; })[0];
    if (sel) {
      var sv = pathGet(item, expand(sel.k));
      if (sv) return String(sv);
    }
    return null;
  }

  function renderListField(f, arr, path) {
    var box = el('div', 'field');
    var top = el('div', 'field-top');
    top.appendChild(el('label', null, f.label || f.k));
    top.appendChild(el('span', 'help', arr.length + ' item' + (arr.length === 1 ? '' : 's')));
    box.appendChild(top);

    if (!Array.isArray(arr)) arr = [];
    var list = el('div', 'list');

    if (!arr.length) {
      list.appendChild(el('div', 'list-empty', 'Nothing here yet — add the first one below.'));
    }

    arr.forEach(function (item, i) {
      var card = el('div', 'item');
      var head = el('div', 'item-head');
      head.appendChild(el('span', 'idx', String(i + 1)));
      var t = itemTitle(f, item);
      head.appendChild(el('span', 'ttl', t || ((f.item || 'item') + ' ' + (i + 1))));

      var tools = el('div', 'item-tools');
      function mini(icon, title, fn, danger) {
        var b = el('button', 'mini' + (danger ? ' danger' : ''));
        b.appendChild(svg(icon));
        b.title = title;
        b.onclick = function (e) { e.stopPropagation(); fn(); };
        return b;
      }
      tools.appendChild(mini('up', 'Move up', function () {
        if (i === 0) return;
        var copyArr = arr.slice();
        copyArr.splice(i - 1, 0, copyArr.splice(i, 1)[0]);
        pathSet(state.doc, path, copyArr);
        setDirty(true); renderSection(state.section);
      }));
      tools.appendChild(mini('down', 'Move down', function () {
        if (i === arr.length - 1) return;
        var copyArr = arr.slice();
        copyArr.splice(i + 1, 0, copyArr.splice(i, 1)[0]);
        pathSet(state.doc, path, copyArr);
        setDirty(true); renderSection(state.section);
      }));
      tools.appendChild(mini('copy', 'Duplicate', function () {
        var copyArr = arr.slice();
        var dup = clone(item);
        if (dup.slug) dup.slug = dup.slug + '-copy';
        copyArr.splice(i + 1, 0, dup);
        pathSet(state.doc, path, copyArr);
        setDirty(true); renderSection(state.section);
      }));
      tools.appendChild(mini('trash', 'Delete', function () {
        if (!confirm('Delete "' + (t || 'this item') + '"?')) return;
        var copyArr = arr.slice();
        copyArr.splice(i, 1);
        pathSet(state.doc, path, copyArr);
        setDirty(true); renderSection(state.section);
      }, true));
      var caret = svg('ar', 'caret');
      head.appendChild(caret);
      head.appendChild(tools);

      head.onclick = function () { card.classList.toggle('collapsed'); };
      card.appendChild(head);

      var body = el('div', 'item-body');
      (f.fields || []).forEach(function (sf) {
        body.appendChild(renderField(sf, pathGet(item, expand(sf.k)), path.concat(i).concat(expand(sf.k))));
      });
      if (f.fields && f.fields.length > 2) card.classList.add('collapsed');
      card.appendChild(body);
      list.appendChild(card);
    });

    var add = el('button', 'add-btn');
    add.appendChild(svg('plus'));
    add.appendChild(document.createTextNode(f.addLabel || ('Add ' + (f.item || 'item'))));
    add.onclick = function () {
      var copyArr = arr.slice();
      copyArr.push(blankItem(f));
      pathSet(state.doc, path, copyArr);
      setDirty(true);
      renderSection(state.section);
    };
    list.appendChild(add);
    box.appendChild(list);
    return box;
  }

  /* ---------- image upload ---------- */
  function pickImage(path, input, setPrev) {
    state.pendingImage = { path: path, input: input, setPrev: setPrev };
    $('#fileInput').click();
  }

  $('#fileInput').addEventListener('change', function (e) {
    var file = e.target.files && e.target.files[0];
    e.target.value = '';
    if (!file || !state.pendingImage) return;
    var pending = state.pendingImage;
    var reader = new FileReader();
    reader.onload = function () {
      api('/api/upload', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: file.name, data: reader.result })
      }).then(function (res) {
        pathSet(state.doc, pending.path, res.path);
        if (pending.input) pending.input.value = res.path;
        if (pending.setPrev) pending.setPrev(res.path);
        setDirty(true);
        toast('Image uploaded — remember to save');
      }).catch(function (err) { toast('Upload failed: ' + err.message, true); });
    };
    reader.readAsDataURL(file);
  });

  /* ============================================================
     actions
     ============================================================ */
  function save() {
    var btn = $('#saveBtn');
    btn.disabled = true;
    api('/api/content', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(state.doc)
    }).then(function () {
      setDirty(false);
      toast('Saved — the site is live');
      if (state.section === 'overview') renderOverview();
    }).catch(function (e) {
      toast('Save failed: ' + e.message, true);
      btn.disabled = false;
    });
  }

  function restorePrev() {
    if (!confirm('Restore the content from the previous save? Current unsaved changes are lost.')) return;
    api('/api/restore-backup', { method: 'POST' }).then(function (doc) {
      state.doc = doc;
      buildSidebar(); render(); setDirty(false);
      toast('Previous version restored');
    }).catch(function (e) { toast(e.message, true); });
  }

  function resetAll() {
    if (!confirm('Reset every section to the shipped default content? This cannot be undone.')) return;
    api('/api/reset', { method: 'POST' }).then(function () {
      return api('/api/content');
    }).then(function (doc) {
      state.doc = doc;
      buildSidebar(); render(); setDirty(false);
      toast('Content reset to defaults');
    }).catch(function (e) { toast(e.message, true); });
  }

  function exportJson() {
    var blob = new Blob([JSON.stringify(state.doc, null, 2)], { type: 'application/json' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'flauncher-content-' + new Date().toISOString().slice(0, 10) + '.json';
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
    toast('Backup downloaded');
  }

  function importJson() {
    var inp = document.createElement('input');
    inp.type = 'file';
    inp.accept = 'application/json,.json';
    inp.onchange = function () {
      var file = inp.files[0];
      if (!file) return;
      var r = new FileReader();
      r.onload = function () {
        try {
          var parsed = JSON.parse(r.result);
          if (typeof parsed !== 'object' || !parsed.site) throw new Error('Not a content backup');
          state.doc = parsed;
          buildSidebar(); render(); setDirty(true);
          toast('Backup loaded — press Save to publish');
        } catch (e) { toast('Import failed: ' + e.message, true); }
      };
      r.readAsText(file);
    };
    inp.click();
  }

  /* ---------- global wiring ---------- */
  $('#saveBtn').addEventListener('click', save);
  $('#exportBtn').addEventListener('click', exportJson);
  $('#menuBtn').addEventListener('click', function () { document.body.classList.toggle('nav-open'); });
  var lo = document.getElementById('logoutBtn');
  if (lo) lo.addEventListener('click', function () {
    if (confirm('Sign out of the admin dashboard?')) signOut();
  });

  document.addEventListener('keydown', function (e) {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 's') {
      e.preventDefault();
      save();
    }
  });

  window.addEventListener('beforeunload', function (e) {
    if (state.dirty) { e.preventDefault(); e.returnValue = ''; }
  });

  boot();
})();

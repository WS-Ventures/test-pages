(function () {
  'use strict';

  var DEFAULT_SHOP_API = 'https://shop-api.wehelpforless.com/api/approve';
  var DEFAULT_SPINE_API = 'https://spine.wehelpforless.com/approve';

  var banner = document.getElementById('status-banner');
  var card = document.getElementById('proof-card');
  var titleEl = document.getElementById('proof-title');
  var versionEl = document.getElementById('proof-version');
  var detailsEl = document.getElementById('proof-details');
  var imgEl = document.getElementById('proof-img');
  var fallbackEl = document.getElementById('proof-img-fallback');
  var sumQty = document.getElementById('sum-qty');
  var sumUnit = document.getElementById('sum-unit');
  var sumTotal = document.getElementById('sum-total');
  var sumTurnaround = document.getElementById('sum-turnaround');
  var sumTerms = document.getElementById('sum-terms');
  var controlsEl = document.getElementById('decision-controls');
  var approveBtn = document.getElementById('btn-approve');
  var requestChangesBtn = document.getElementById('btn-request-changes');
  var changesForm = document.getElementById('changes-form');
  var noteEl = document.getElementById('revision-note');
  var submitChangesBtn = document.getElementById('btn-submit-changes');
  var cancelChangesBtn = document.getElementById('btn-cancel-changes');

  var state = {
    token: '',
    apiBase: DEFAULT_SHOP_API,
    version: null,
    proofSha256: ''
  };

  function showStatus(msg, kind) {
    if (!banner) return;
    banner.textContent = msg;
    banner.className = 'status-box' + (kind ? ' ' + kind : '');
    banner.hidden = false;
  }

  function formatUsd(val) {
    if (val === null || val === undefined || val === '') return 'Confirmed before checkout';
    var n = Number(val);
    if (!Number.isFinite(n)) return 'Confirmed before checkout';
    return '$' + n.toFixed(2);
  }

  function allowedApiBase(candidate) {
    if (!candidate) return '';
    try {
      var u = new URL(candidate, window.location.origin);
      if (u.origin === window.location.origin) return u.href.replace(/\/+$/, '');
      if (u.protocol === 'https:' && (u.hostname === 'shop-api.wehelpforless.com' || u.hostname === 'spine.wehelpforless.com')) {
        return u.href.replace(/\/+$/, '');
      }
      if ((u.hostname === '127.0.0.1' || u.hostname === 'localhost') && u.protocol === 'http:') {
        return u.href.replace(/\/+$/, '');
      }
    } catch (_err) {
      return '';
    }
    return '';
  }

  function readParams() {
    var qs = new URLSearchParams(window.location.search || '');
    var hash = window.location.hash && window.location.hash.length > 1
      ? new URLSearchParams(window.location.hash.slice(1))
      : null;
    var token = (qs.get('t') || qs.get('token') || (hash && (hash.get('t') || hash.get('token'))) || '').trim();
    var apiParam = allowedApiBase((qs.get('api') || (hash && hash.get('api')) || '').trim());
    var laneParam = (qs.get('lane') || (hash && hash.get('lane')) || '').trim();
    if (apiParam) {
      state.apiBase = apiParam;
    } else if (laneParam && laneParam !== 'custom-shop') {
      state.apiBase = DEFAULT_SPINE_API;
    }
    state.token = token;
  }

  function setBusy(busy) {
    if (approveBtn) approveBtn.disabled = busy;
    if (requestChangesBtn) requestChangesBtn.disabled = busy;
    if (submitChangesBtn) submitChangesBtn.disabled = busy;
  }

  function endpoint(suffix) {
    return state.apiBase + '/' + encodeURIComponent(state.token) + (suffix || '');
  }

  function renderProof(data) {
    state.version = Number(data.version);
    state.proofSha256 = String(data.proof_sha256 || '');
    var summary = data.summary && typeof data.summary === 'object' ? data.summary : {};

    if (titleEl) titleEl.textContent = summary.title || 'Custom order proof';
    if (versionEl) versionEl.textContent = 'Version v' + state.version;
    if (detailsEl) detailsEl.textContent = summary.details || 'Check layout, spelling, sizing, and colors before approving.';
    if (sumQty) sumQty.textContent = String(summary.quantity || 1);
    if (sumUnit) sumUnit.textContent = formatUsd(summary.unit_price_usd);
    if (sumTotal) sumTotal.textContent = formatUsd(summary.total_price_usd);
    if (sumTurnaround) sumTurnaround.textContent = summary.turnaround_text || 'Confirmed before checkout';
    if (sumTerms) sumTerms.textContent = summary.terms_text || 'Approving this proof does not charge you. Nothing is finalized or charged until you pay at checkout.';

    if (imgEl && data.content_type && String(data.content_type).indexOf('image/') === 0) {
      imgEl.src = endpoint('/asset');
      imgEl.hidden = false;
      if (fallbackEl) fallbackEl.hidden = true;
    } else {
      if (imgEl) imgEl.hidden = true;
      if (fallbackEl) fallbackEl.hidden = false;
    }

    if (card) card.hidden = false;

    if (data.approved) {
      if (controlsEl) controlsEl.hidden = true;
      if (changesForm) changesForm.hidden = true;
      showStatus('Approved! You approved proof version v' + state.version + '. Next, we will send your private checkout link.', 'ok');
    } else {
      if (controlsEl) controlsEl.hidden = false;
      showStatus('Ready for your review. Click "Approve this proof" when everything looks right, or "Request changes" to tell us what to adjust.', '');
    }
  }

  function handleErrorResponse(status, body) {
    if (status === 409) {
      if (controlsEl) controlsEl.hidden = true;
      if (changesForm) changesForm.hidden = true;
      showStatus((body && body.error) || 'This approval link is outdated because a newer version exists. Please open the newest link we sent you.', 'warn');
      return;
    }
    if (status === 410) {
      if (controlsEl) controlsEl.hidden = true;
      if (changesForm) changesForm.hidden = true;
      showStatus((body && body.error) || 'This approval link has expired. Reply to our email for a fresh link.', 'warn');
      return;
    }
    showStatus((body && body.error) || 'We could not load this approval link. Please use the link from your latest email.', 'warn');
  }

  function loadView() {
    readParams();
    if (!state.token) {
      showStatus('No approval link token was found in this URL. Please open the full link from your email.', 'warn');
      return;
    }
    showStatus('Loading your proof...', '');
    fetch(endpoint(''), { method: 'GET', credentials: 'omit' })
      .then(function (res) {
        return res.json().catch(function () { return {}; }).then(function (body) {
          if (!res.ok) {
            handleErrorResponse(res.status, body);
            return;
          }
          renderProof(body);
        });
      })
      .catch(function () {
        showStatus('Unable to reach the proof review service right now. Please try again in a moment.', 'warn');
      });
  }

  if (approveBtn) {
    approveBtn.addEventListener('click', function () {
      if (!state.token) return;
      setBusy(true);
      showStatus('Recording your approval...', '');
      fetch(endpoint('/approve'), {
        method: 'POST',
        credentials: 'omit',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: 'approve',
          version: state.version,
          proofSha256: state.proofSha256
        })
      })
        .then(function (res) {
          return res.json().catch(function () { return {}; }).then(function (body) {
            setBusy(false);
            if (!res.ok) {
              handleErrorResponse(res.status, body);
              return;
            }
            if (controlsEl) controlsEl.hidden = true;
            if (changesForm) changesForm.hidden = true;
            showStatus('Approved! Proof version v' + state.version + ' is locked in. Next, look for your private checkout link.', 'ok');
          });
        })
        .catch(function () {
          setBusy(false);
          showStatus('Could not record your approval. Please check your connection and try again.', 'warn');
        });
    });
  }

  if (requestChangesBtn) {
    requestChangesBtn.addEventListener('click', function () {
      if (!changesForm) return;
      changesForm.hidden = false;
      if (noteEl) noteEl.focus();
    });
  }

  if (cancelChangesBtn) {
    cancelChangesBtn.addEventListener('click', function () {
      if (!changesForm) return;
      changesForm.hidden = true;
    });
  }

  if (changesForm) {
    changesForm.addEventListener('submit', function (ev) {
      ev.preventDefault();
      if (!state.token) return;
      var note = noteEl ? noteEl.value.trim() : '';
      if (note.length < 3) {
        showStatus('Please tell us what you would like changed before sending.', 'warn');
        if (noteEl) noteEl.focus();
        return;
      }
      setBusy(true);
      showStatus('Sending your change request...', '');
      fetch(endpoint('/request-changes'), {
        method: 'POST',
        credentials: 'omit',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: 'request_changes',
          version: state.version,
          proofSha256: state.proofSha256,
          note: note
        })
      })
        .then(function (res) {
          return res.json().catch(function () { return {}; }).then(function (body) {
            setBusy(false);
            if (!res.ok) {
              handleErrorResponse(res.status, body);
              return;
            }
            if (controlsEl) controlsEl.hidden = true;
            if (changesForm) changesForm.hidden = true;
            showStatus('Change request received for proof version v' + state.version + '. We are preparing version v' + (body.next_version || (state.version + 1)) + ' and will email a new review link.', 'ok');
          });
        })
        .catch(function () {
          setBusy(false);
          showStatus('Could not send your change request right now. Please try again.', 'warn');
        });
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', loadView);
  } else {
    loadView();
  }
})();

// Browser test page for the invite flow. Same rules as the Unity client:
//   - no cookies at all (the token and a random install id live in localStorage),
//   - consent is required and carries a version number,
//   - one friendly message for every failure the player cannot fix.
// The Japanese wording below must stay identical to unity/ConsentTexts.cs (server/test_web_sync.py checks it).
(() => {
  'use strict';

  const CONSENT_VERSION = 1;            // keep equal to CONSENT_VERSION in server/invite_server.py
  const TOKEN_KEY = 'cure.token';
  const INSTALL_KEY = 'cure.install_id';

  const TEXT = {
    ja: {
      banner: '試作品のテストページです。IBMなどの企業・ブランドの公式な企画ではなく、提携もありません。実際のお金や個人情報は扱いません。',
      title: '入場の前に、確認させてください',
      lead: 'このサロンは、あなたの許可がないものを集めません。',
      savedHeading: '保存するもの',
      saved: [
        'あなたが入力した招待コード(使用済みの記録として)',
        'この端末(アプリ・ブラウザ)だけのランダムなID(固有番号ではありません)',
        'あなたの同意の選択(年齢の申告を含む)',
        '接続の記録(IPアドレスと日時。不正アクセスを防ぐため)',
      ],
      notHeading: '集めないもの',
      notCollected: [
        'ほかのアプリやサイトのCookie',
        '広告ID、連絡先、位置情報',
        'あなたの購入履歴(連携を自分で選んだ場合を除く)',
      ],
      cookieNote: 'このページは、Cookieを一切使いません。',
      codeLabel: '招待コード',
      terms: '利用規約とプライバシーの説明に同意します(必須)',
      analytics: '遊びやすさの改善のため、匿名の操作ログを送ってもよい(任意)',
      analyticsNote: '(このテストページは、操作ログを送信しません。選択は記録されるだけです。)',
      age: '18歳以上です',
      rights: 'アカウントは、設定からいつでも削除できます。削除すると、サーバーのデータも消えます。',
      enter: '入場する',
      ver: '同意の版: ',
      working: '確認中...',
      errConsent: '利用規約への同意が必要です。',
      errOutdated: '同意の内容が更新されました。アプリを最新にして、もう一度お試しください。',
      errTooMany: '試行が多すぎます。しばらく待ってください。',
      errNetwork: '通信できませんでした。電波を確認してください。',
      errInvalid: 'コードが無効か、期限が切れています。',
      welcome: 'ようこそ。',
      account: (id, scope) => `アカウントID: ${id}\n範囲: ${scope}`,
      askHeading: 'テストで確認していただきたいこと',
      ask: [
        '同意画面を読んで、「何が保存され、何が保存されないか」を、ご自身の言葉で説明できましたか。',
        'コードを間違えたときの表示で、次に何をすればよいか分かりましたか。',
        '気づいた点を、返信のメールでお知らせください(この画面からは送信されません)。',
      ],
      deleteHeading: 'アカウントの削除',
      openDelete: 'アカウントを削除する',
      confirmTitle: 'アカウントを削除しますか?',
      confirmBody: 'サーバーにあるあなたのアカウント情報が消えます。\n使った招待コードは、もう一度使うことはできません。\nこの操作は元に戻せません。',
      understand: '内容を理解しました',
      doDelete: '削除する',
      cancel: 'やめておく',
      deleting: '削除しています...',
      deleted: '削除しました。ご利用ありがとうございました。',
      noSession: 'この端末には、削除するアカウントがありません。',
      expired: 'ログインの有効期限が切れているため、アプリからは削除できません。\nプライバシーポリシーに記載の窓口へ、削除をご依頼ください。',
      deleteNetwork: '通信できませんでした。何も削除されていません。電波を確認して、もう一度お試しください。',
    },
    en: {
      banner: 'This is a prototype test page. It is not an official project of, and has no partnership with, IBM or any other company or brand. No real money or personal information is involved.',
      title: 'Before you enter, please read this',
      lead: 'This salon does not collect anything you have not allowed.',
      savedHeading: 'What is stored',
      saved: [
        'The invite code you enter (kept only as a record that it was used)',
        'A random ID for this device (app or browser); it is not a hardware serial number',
        'Your consent choices, including any age declaration',
        'Connection records (IP address and time), kept to prevent abuse',
      ],
      notHeading: 'What is not collected',
      notCollected: [
        'Cookies from other apps or sites',
        'Advertising IDs, contacts, location',
        'Your purchase history (unless you choose to link it yourself)',
      ],
      cookieNote: 'This page uses no cookies at all.',
      codeLabel: 'Invite code',
      terms: 'I agree to the Terms of Use and the Privacy explanation (required)',
      analytics: 'You may send anonymous usage logs to help improve playability (optional)',
      analyticsNote: '(This test page sends no usage logs. Your choice is only recorded.)',
      age: 'I am 18 or older',
      rights: 'You can delete your account at any time from settings. Deleting it also removes your data from the server.',
      enter: 'Enter',
      ver: 'Consent version: ',
      working: 'Checking...',
      errConsent: 'Agreement to the Terms of Use is required.',
      errOutdated: 'The consent text has been updated. Please reload this page and try again.',
      errTooMany: 'Too many attempts. Please wait a moment.',
      errNetwork: 'Could not connect. Please check your connection.',
      errInvalid: 'The code is invalid or has expired.',
      welcome: 'Welcome.',
      account: (id, scope) => `Account ID: ${id}\nScope: ${scope}`,
      askHeading: 'What we would like you to check',
      ask: [
        'After reading the consent screen, could you explain in your own words what is stored and what is not?',
        'When you entered a wrong code, was it clear what to do next?',
        'Please send anything else you notice by reply email (nothing is sent from this page).',
      ],
      deleteHeading: 'Delete your account',
      openDelete: 'Delete my account',
      confirmTitle: 'Delete your account?',
      confirmBody: 'Your account information on the server will be erased.\nThe invite code you used can never be used again.\nThis cannot be undone.',
      understand: 'I understand',
      doDelete: 'Delete',
      cancel: 'Never mind',
      deleting: 'Deleting...',
      deleted: 'Deleted. Thank you for trying it.',
      noSession: 'There is no account to delete on this device.',
      expired: 'Your login has expired, so it cannot be deleted from here.\nPlease ask for deletion through the contact point in the privacy policy.',
      deleteNetwork: 'Could not connect. Nothing was deleted. Please check your connection and try again.',
    },
  };

  const params = new URLSearchParams(location.search);
  const adult = params.get('adult') === '1';          // show the age row only for adult-rated tests
  let lang = params.get('lang') === 'en' || params.get('lang') === 'ja'
    ? params.get('lang')
    : ((navigator.language || 'en').toLowerCase().startsWith('ja') ? 'ja' : 'en');

  const $ = (id) => document.getElementById(id);
  const t = (key) => TEXT[lang][key];

  function fillList(el, items) {
    el.replaceChildren(...items.map((s) => { const li = document.createElement('li'); li.textContent = s; return li; }));
  }
  function say(el, text, kind) {
    el.textContent = text || '';
    el.className = 'message' + (kind ? ' ' + kind : '');
  }

  let lastMessage = null;                              // re-rendered on language change
  let lastDeleteMessage = null;
  let account = null;

  function render() {
    document.documentElement.lang = lang;
    for (const b of document.querySelectorAll('.langs button')) b.setAttribute('aria-pressed', String(b.dataset.lang === lang));
    const text = {
      banner: 'banner', title: 'title', lead: 'lead', savedHeading: 'savedHeading', notHeading: 'notHeading',
      cookieNote: 'cookieNote', codeLabel: 'codeLabel', termsLabel: 'terms', analyticsLabel: 'analytics',
      analyticsNote: 'analyticsNote', ageLabel: 'age', rights: 'rights', enter: 'enter',
      welcome: 'welcome', askHeading: 'askHeading', deleteHeading: 'deleteHeading', openDelete: 'openDelete',
      confirmTitle: 'confirmTitle', confirmBody: 'confirmBody', understandLabel: 'understand',
      doDelete: 'doDelete', cancelDelete: 'cancel',
    };
    for (const [id, key] of Object.entries(text)) $(id).textContent = t(key);
    fillList($('savedList'), t('saved'));
    fillList($('notList'), t('notCollected'));
    fillList($('askList'), t('ask'));
    $('ver').textContent = t('ver') + CONSENT_VERSION;
    if (account) $('account').textContent = t('account')(account.user_id, account.scope);
    if (lastMessage) say($('message'), t(lastMessage.key), lastMessage.kind);
    if (lastDeleteMessage) say($('deleteMessage'), t(lastDeleteMessage.key), lastDeleteMessage.kind);
  }
  function showMessage(key, kind) { lastMessage = key ? { key, kind } : null; say($('message'), key ? t(key) : '', kind); }
  function showDeleteMessage(key, kind) { lastDeleteMessage = key ? { key, kind } : null; say($('deleteMessage'), key ? t(key) : '', kind); }

  // ---- storage and API ---------------------------------------------------------------------------
  function installId() {
    let id = localStorage.getItem(INSTALL_KEY);
    if (!id) {
      const bytes = new Uint8Array(16);
      crypto.getRandomValues(bytes);
      id = Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
      localStorage.setItem(INSTALL_KEY, id);
    }
    return id;
  }

  async function api(method, path, body, token) {
    const headers = {};
    if (body) headers['Content-Type'] = 'application/json';
    if (token) headers.Authorization = 'Bearer ' + token;
    try {
      const res = await fetch(path, { method, headers, body: body ? JSON.stringify(body) : undefined, cache: 'no-store', credentials: 'omit' });
      let data = null;
      try { data = await res.json(); } catch (_) { /* empty body */ }
      return { status: res.status, data };
    } catch (_) {
      return { status: 0, data: null };                // network error
    }
  }

  // ---- views -------------------------------------------------------------------------------------
  function showEntry() { $('inside').hidden = true; $('entry').hidden = false; syncEnter(); }
  function showInside(me) {
    account = me;
    $('entry').hidden = true; $('inside').hidden = false;
    $('deletePanel').hidden = true; showDeleteMessage(null);
    render();
  }
  function syncEnter() { $('enter').disabled = !($('terms').checked && (!adult || $('age').checked)); }

  // ---- entering ----------------------------------------------------------------------------------
  async function enter() {
    $('enter').disabled = true;
    showMessage('working');
    const code = $('code').value.replace(/\s+/g, '').toUpperCase();
    const { status, data } = await api('POST', '/redeem', {
      code,
      install_id: installId(),
      age_confirmed: adult && $('age').checked,
      consent: { terms: true, analytics: $('analytics').checked, version: CONSENT_VERSION },
    });
    if (status === 200) {
      localStorage.setItem(TOKEN_KEY, data.token);
      showMessage(null);
      return showInside({ user_id: data.user_id, scope: data.scope });
    }
    const err = data && data.error;
    showMessage(status === 0 ? 'errNetwork'
      : status === 429 ? 'errTooMany'
      : err === 'consent_required' ? 'errConsent'
      : err === 'consent_outdated' ? 'errOutdated'
      : 'errInvalid', 'err');                          // one message for every other failure
    syncEnter();
  }

  // ---- deleting ----------------------------------------------------------------------------------
  function openDelete() {
    $('understand').checked = false; $('understand').disabled = false;
    $('doDelete').disabled = true; $('cancelDelete').disabled = false;
    showDeleteMessage(null);
    $('deletePanel').hidden = false;
  }
  async function doDelete() {
    const token = localStorage.getItem(TOKEN_KEY);
    if (!token) return showDeleteMessage('noSession', 'err');
    $('doDelete').disabled = true; $('cancelDelete').disabled = true; $('understand').disabled = true;   // no double tap
    showDeleteMessage('deleting');
    const { status } = await api('DELETE', '/me', null, token);
    if (status === 200) {
      localStorage.removeItem(TOKEN_KEY); localStorage.removeItem(INSTALL_KEY);
      showDeleteMessage('deleted', 'ok');
      $('cancelDelete').disabled = true;
      setTimeout(() => { account = null; $('code').value = ''; $('terms').checked = false; $('analytics').checked = false; $('age').checked = false; showMessage(null); showEntry(); }, 1500);
    } else if (status === 401) {                       // the server no longer accepts the token
      localStorage.removeItem(TOKEN_KEY);
      showDeleteMessage('expired', 'err'); $('cancelDelete').disabled = false;
    } else {                                           // nothing changed: allow another try
      showDeleteMessage('deleteNetwork', 'err');
      $('cancelDelete').disabled = false; $('understand').disabled = false; $('doDelete').disabled = !$('understand').checked;
    }
  }

  // ---- start -------------------------------------------------------------------------------------
  async function start() {
    $('ageRow').hidden = !adult;
    for (const b of document.querySelectorAll('.langs button')) b.addEventListener('click', () => { lang = b.dataset.lang; render(); });
    $('terms').addEventListener('change', syncEnter);
    $('age').addEventListener('change', syncEnter);
    $('enter').addEventListener('click', enter);
    $('code').addEventListener('keydown', (e) => { if (e.key === 'Enter' && !$('enter').disabled) enter(); });
    $('openDelete').addEventListener('click', openDelete);
    $('cancelDelete').addEventListener('click', () => { $('deletePanel').hidden = true; showDeleteMessage(null); });
    $('understand').addEventListener('change', () => { $('doDelete').disabled = !$('understand').checked; });
    $('doDelete').addEventListener('click', doDelete);
    render();
    showEntry();

    const token = localStorage.getItem(TOKEN_KEY);    // a saved session skips the entrance (sliding renewal)
    if (token) {
      const { status, data } = await api('GET', '/me', null, token);
      if (status === 200) { if (data.token) localStorage.setItem(TOKEN_KEY, data.token); showInside(data); }
      else if (status === 401) localStorage.removeItem(TOKEN_KEY);
    }
  }
  start();
})();

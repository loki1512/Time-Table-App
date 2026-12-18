/* ─── Shared PWA Install Banner & Service Worker Registration ─────────────── */
(function () {
  'use strict';

  const DISMISS_KEY = 'iim_pwa_install_dismissed_v1';
  const SHARE_URL = 'https://time-table-app-1-gbon.onrender.com/';
  const SHARE_TITLE = 'IIM Sambalpur \u2013 Timetable';

  let deferredInstallPrompt = null;
  let bannerEl = null;

  function isStandaloneMode() {
    return (
      window.matchMedia('(display-mode: standalone)').matches ||
      window.navigator.standalone === true
    );
  }

  function isIosDevice() {
    return /iphone|ipad|ipod/i.test(window.navigator.userAgent || '');
  }

  function shouldForceInstallBanner() {
    try {
      return new URLSearchParams(window.location.search).get('install') === '1';
    } catch (e) {
      return false;
    }
  }

  function ensureBannerElement() {
    if (bannerEl) return bannerEl;
    const existing = document.getElementById('pwaInstallBanner');
    if (existing) {
      bannerEl = existing;
      return bannerEl;
    }

    const el = document.createElement('div');
    el.id = 'pwaInstallBanner';
    el.className = 'pwa-install-banner';
    el.setAttribute('role', 'region');
    el.setAttribute('aria-label', 'Install app');
    el.innerHTML = `
      <div class="pwa-install-left">
        <img src="/static/icons/icon-72.png" alt="App icon" class="pwa-install-icon" width="38" height="38" />
        <div class="pwa-install-text">
          <div class="pwa-install-title">Install IIM Sambalpur Timetable</div>
          <div class="pwa-install-sub" id="pwaInstallSub">Add to your home screen for quick offline access.</div>
        </div>
      </div>
      <div class="pwa-install-actions">
        <button type="button" class="pwa-install-btn" id="pwaInstallActionBtn">Install App</button>
        <button type="button" class="pwa-install-close" id="pwaInstallCloseBtn" aria-label="Dismiss install banner">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M18 6L6 18M6 6l12 12"/></svg>
        </button>
      </div>
    `;
    document.body.appendChild(el);

    el.querySelector('#pwaInstallActionBtn').addEventListener('click', triggerPwaInstall);
    el.querySelector('#pwaInstallCloseBtn').addEventListener('click', dismissPwaInstallBanner);
    bannerEl = el;
    return bannerEl;
  }

  function updateBannerCopy() {
    const sub = document.getElementById('pwaInstallSub');
    const btn = document.getElementById('pwaInstallActionBtn');
    if (!sub || !btn) return;

    if (deferredInstallPrompt) {
      sub.textContent = 'Install as an app for one-tap schedule access.';
      btn.style.display = '';
      btn.textContent = 'Install App';
    } else if (isIosDevice()) {
      sub.innerHTML = 'Tap <strong>Share</strong> in Safari, then choose <strong>Add to Home Screen</strong>.';
      btn.style.display = 'none';
    } else {
      sub.textContent = 'Install as an app for one-tap schedule access.';
      btn.style.display = '';
      btn.textContent = 'Install App';
    }
  }

  function showPwaInstallBanner() {
    if (isStandaloneMode()) return;
    if (!shouldForceInstallBanner() && localStorage.getItem(DISMISS_KEY) === '1') return;
    const el = ensureBannerElement();
    updateBannerCopy();
    requestAnimationFrame(() => el.classList.add('show'));
  }

  function dismissPwaInstallBanner() {
    try {
      localStorage.setItem(DISMISS_KEY, '1');
    } catch (e) {}
    if (bannerEl) bannerEl.classList.remove('show');
  }

  async function triggerPwaInstall() {
    if (deferredInstallPrompt) {
      deferredInstallPrompt.prompt();
      try {
        const choice = await deferredInstallPrompt.userChoice;
        if (choice && choice.outcome === 'accepted') {
          deferredInstallPrompt = null;
          if (bannerEl) bannerEl.classList.remove('show');
          return;
        }
      } catch (e) {}
      deferredInstallPrompt = null;
      return;
    }

    const sub = document.getElementById('pwaInstallSub');
    if (isIosDevice()) {
      if (sub) sub.innerHTML = 'Tap <strong>Share</strong> in Safari, then choose <strong>Add to Home Screen</strong>.';
    } else {
      if (sub) sub.innerHTML = 'Open your browser menu (<strong>⋮</strong>) or click the <strong>Install</strong> icon in the address bar.';
    }
  }

  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    deferredInstallPrompt = e;
    showPwaInstallBanner();
  });

  window.addEventListener('appinstalled', () => {
    deferredInstallPrompt = null;
    if (bannerEl) bannerEl.classList.remove('show');
    if (typeof window.showToast === 'function') {
      window.showToast('Timetable app installed!', 'success');
    }
  });

  window.shareTimetableApp = async function shareTimetableApp() {
    const shareData = {
      title: SHARE_TITLE,
      text: SHARE_TITLE,
      url: SHARE_URL,
    };

    if (navigator.share) {
      try {
        await navigator.share(shareData);
        return;
      } catch (err) {
        if (err && err.name === 'AbortError') return;
      }
    }

    let copied = false;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      try {
        await navigator.clipboard.writeText(SHARE_URL);
        copied = true;
      } catch (e) {}
    }
    if (!copied) {
      try {
        const ta = document.createElement('textarea');
        ta.value = SHARE_URL;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        copied = document.execCommand('copy');
        ta.remove();
      } catch (e) {}
    }

    if (typeof window.showToast === 'function') {
      window.showToast(
        copied ? `Share link copied: ${SHARE_URL}` : SHARE_URL,
        copied ? 'success' : 'info'
      );
    }
  };

  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js').catch((err) => {
      console.warn('SW registration failed:', err);
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    if (isStandaloneMode()) return;
    // Show install banner shortly after load so visitors opening the shared link
    // see the PWA install prompt even before/without beforeinstallprompt (e.g. iOS Safari)
    setTimeout(() => {
      showPwaInstallBanner();
    }, 600);
  });
})();

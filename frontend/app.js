/* ==========================================================================
   Anno 1800 · Map Seed Explorer — Frontend Application
   ========================================================================== */
'use strict';

const $ = (id) => document.getElementById(id);
const fmt = (n) => Number(n || 0).toLocaleString(getLocale());
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

const DEFAULT_FILTERS = Object.freeze({
  maptype: 'Corners', mapsize: 'Large', islandsize: 'Large', difficulty: 'Normal',
  gamemode: 'SandboxSingleplayer', dlc12: true, oldworldnpcs: 2, oldworldpirate: 1,
  newworldnpcs: 1, newworldpirate: 1,
});

const state = {
  tab: 'gallery',
  mode: 'top',
  filters: { ...DEFAULT_FILTERS },
  noRiversOld: true,
  noRiversNew: true,
  limit: 12,
  page: 1,
  salt: null,
  view: 'diamond',
  labels: true,
  loading: false,
  reqSeq: 0,
  items: [],
  source: '',
  total: 0,
  collection: [],
  collectionSearch: '',
  // Modal / detail state
  detail: null,            // analysis response for current seed
  modalSeed: null,
  modalConfig: null,
  modalRegion: 'triptych',
  modalView: 'diamond',
  modalLabels: true,
  modalChipRegion: 'old',
  entryId: null,
  entryScreenshots: [],
  rating: 5,
};

const REGION_COLORS = { old: '#e7c37d', cape: '#7ec9ef', new: '#66d4ab' };
const SIZE_COLORS = { 2: '#f4d696', 1: '#63d4b1', 0: '#9db8cc' };

/* Localized helpers (i18n.js is loaded before app.js) */
const regionShort = (key) => t(`region.${key}.short`);
const regionFull = (key) => t(`region.${key}.full`);
const sizeName = (sz) => t(`size.${[0, 1, 2].includes(Number(sz)) ? Number(sz) : 0}`);
const gamemodeLabel = (gm) => (gm in { SandboxSingleplayer: 1, SandboxMultilayer: 1, CampaignMode: 1 } ? t(`opt.gm.${gm}`) : gm);

function riverWord(n, short = false) {
  n = Number(n) || 0;
  if (n === 0) return t(short ? 'river.short0' : 'river.zero');
  if (n === 1) return t('river.one');
  return t('river.many', { n });
}

function riverBadgeHtml(n, short = false) {
  n = Number(n) || 0;
  if (n === 0) return `<span class="badge badge-teal">${esc(short ? t('card.riverlessShort') : t('card.riverlessFull'))}</span>`;
  return `<span class="badge badge-river">🌊 ${esc(riverWord(n))}</span>`;
}

/* ---------------- API helpers ---------------- */
async function api(url, options = {}) {
  const res = await fetch(url, options);
  let data = null;
  try { data = await res.json(); } catch (_) { /* ignore */ }
  if (!res.ok) throw new Error((data && (data.detail || data.message)) || t('api.serverError', { status: res.status }));
  return data;
}

function normalizeConfig(cfg = {}) {
  const gamemode = cfg.gamemode || 'SandboxSingleplayer';
  const isCampaign = gamemode === 'CampaignMode';
  return {
    maptype: isCampaign ? 'Archipelago' : (cfg.maptype || 'Corners'),
    mapsize: isCampaign ? 'Large' : (cfg.mapsize || 'Large'),
    islandsize: cfg.islandsize || 'Large',
    difficulty: cfg.difficulty || 'Normal',
    gamemode,
    dlc12: cfg.dlc12 !== false,
    oldworldnpcs: Number(cfg.oldworldnpcs ?? 2),
    oldworldpirate: Number(cfg.oldworldpirate ?? 1),
    newworldnpcs: Number(cfg.newworldnpcs ?? 1),
    newworldpirate: Number(cfg.newworldpirate ?? 1),
  };
}

function configParams(cfg) {
  const c = normalizeConfig(cfg);
  const p = new URLSearchParams();
  p.set('maptype', c.maptype);
  p.set('mapsize', c.mapsize);
  p.set('islandsize', c.islandsize);
  p.set('difficulty', c.difficulty);
  p.set('gamemode', c.gamemode);
  p.set('dlc12', String(c.dlc12));
  p.set('oldworldnpcs', String(c.oldworldnpcs));
  p.set('oldworldpirate', String(c.oldworldpirate));
  p.set('newworldnpcs', String(c.newworldnpcs));
  p.set('newworldpirate', String(c.newworldpirate));
  p.set('lang', getLang());
  return p;
}

function renderUrl(seed, region, size, view, labels, cfg) {
  const p = configParams(cfg);
  p.set('size', String(size));
  p.set('view', view);
  p.set('labels', labels ? 'true' : 'false');
  return `/api/render/${region}/${seed}.png?${p.toString()}`;
}

function entryIdFor(seed, cfg) {
  return `seed_${seed}_${String(normalizeConfig(cfg).maptype).toLowerCase()}`;
}

function findSaved(seed, cfgOrMaptype) {
  const maptype = typeof cfgOrMaptype === 'string' ? cfgOrMaptype : (cfgOrMaptype && cfgOrMaptype.maptype) || 'Corners';
  const id = `seed_${seed}_${String(maptype).toLowerCase()}`;
  return state.collection.find((x) => x.id === id) || state.collection.find((x) => Number(x.seed) === Number(seed) && (!x.config || x.config.maptype === maptype)) || null;
}

function showToast(msg, isError = false) {
  const el = document.createElement('div');
  el.className = 'toast' + (isError ? ' err' : '');
  el.textContent = msg;
  $('toastStack').appendChild(el);
  setTimeout(() => {
    el.style.transition = 'opacity .3s ease, transform .3s ease';
    el.style.opacity = '0';
    el.style.transform = 'translateX(20px)';
    setTimeout(() => el.remove(), 320);
  }, 3400);
}

async function copyText(text, okMsg = null) {
  const successMsg = okMsg || t('toast.copied');
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(String(text));
    } else {
      const ta = document.createElement('textarea');
      ta.value = String(text);
      ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      document.execCommand('copy'); ta.remove();
    }
    showToast(successMsg);
  } catch (_) {
    showToast(t('toast.copyFail', { seed: text }), true);
  }
}

function attachCardImageHandlers(root = document) {
  root.querySelectorAll('.card-media img').forEach((img) => {
    const media = img.closest('.card-media');
    const done = () => media && media.classList.remove('is-loading');
    const fail = () => {
      if (!media) return;
      media.classList.remove('is-loading');
      if (!media.querySelector('.img-fail-note')) {
        const note = document.createElement('div');
        note.className = 'img-fail-note';
        note.textContent = t('img.fail');
        media.appendChild(note);
      }
    };
    if (img.complete) { if (img.naturalWidth > 0) done(); else fail(); }
    else { img.addEventListener('load', done, { once: true }); img.addEventListener('error', fail, { once: true }); }
  });
}

/* ---------------- Tabs ---------------- */
function switchTab(tab) {
  state.tab = tab;
  document.querySelectorAll('.nav-tab').forEach((b) => {
    const on = b.dataset.tab === tab;
    b.classList.toggle('active', on);
    b.setAttribute('aria-selected', on ? 'true' : 'false');
  });
  $('viewGallery').classList.toggle('active', tab === 'gallery');
  $('viewCollection').classList.toggle('active', tab === 'collection');
  $('controlsShell').classList.toggle('hidden', tab === 'collection');
  if (tab === 'collection') { refreshCollection(); }
}

/* ---------------- Gallery rendering ---------------- */
function skeletonHtml(n) {
  let out = '';
  for (let i = 0; i < n; i++) {
    out += `<div class="skeleton-card"><div class="skeleton-media"></div><div class="skeleton-body">
      <div class="skeleton-line w60"></div><div class="skeleton-line w80"></div>
      <div class="skeleton-line"></div><div class="skeleton-line w40"></div></div></div>`;
  }
  return out;
}

function regionBarHtml(key, region) {
  const rivers = region.rivers || 0;
  const sub = t('river.regionSub', { river: riverWord(rivers, true), n: region.counts.total });
  return `<div class="rbar ${rivers > 0 ? 'river-warn' : ''}">
    <div class="rbar-top"><span><span class="rbar-dot" style="background:${REGION_COLORS[key]}"></span>${esc(regionShort(key))}</span><span class="rbar-val">${fmt(region.tiles)}</span></div>
    <div class="rbar-sub">${esc(sub)}</div>
  </div>`;
}

function galleryCardHtml(item, index) {
  const s = item.summary;
  const cfg = normalizeConfig(item.config);
  const seed = item.seed;
  const saved = !!findSaved(seed, cfg.maptype);
  const imgSrc = renderUrl(seed, 'triptych', 380, state.view, false, cfg);
  const rank = state.mode === 'top' ? `<span class="badge">#${(state.page - 1) * state.limit + index + 1}</span>` : '';
  const riverBadge = riverBadgeHtml(s.total_rivers, false);
  const famousBadge = item.famous_label ? `<span class="badge badge-famous">${esc(t('card.famous'))}</span>` : '';
  const savedBadge = saved ? `<span class="badge badge-saved">${esc(t('card.saved'))}</span>` : '';
  const dlcBadge = cfg.dlc12 ? '<span class="badge">DLC 12</span>' : '';
  const eager = index < 4 ? 'eager' : 'lazy';

  return `<article class="seed-card" data-seed="${seed}">
    <div class="card-media is-loading" data-action="open-detail" data-seed="${seed}" title="${esc(t('card.openTitle'))}">
      <img src="${imgSrc}" alt="${esc(t('card.imgAlt', { seed }))}" loading="${eager}" decoding="async" />
      <div class="card-badges">${rank}</div>
      <button class="card-bookmark ${saved ? 'saved' : ''}" data-action="quick-save" data-seed="${seed}" data-maptype="${esc(cfg.maptype)}" data-role="bookmark" title="${esc(saved ? t('card.bmOpen') : t('card.bmSave'))}">${saved ? '★' : '☆'}</button>
      <span class="card-zoom-hint">${esc(t('card.zoomHint'))}</span>
    </div>
    <div class="card-body">
      <div class="card-head">
        <button class="seed-number-btn" data-action="open-detail" data-seed="${seed}" title="${esc(t('card.openDetails'))}">${seed}
          <span class="copy-mini" data-action="copy-seed" data-seed="${seed}" title="${esc(t('modal.copyTitle'))}">${esc(t('card.copy'))}</span>
        </button>
        <span style="font-size:.76rem;color:var(--ink-muted);text-align:right">${esc(cfg.maptype)} · ${esc(cfg.mapsize)}</span>
      </div>
      <div class="card-badge-row">${riverBadge}${famousBadge}${savedBadge}${dlcBadge}</div>
      ${item.famous_label ? `<div class="card-famous-label">⭐ ${esc(item.famous_label)}</div><div class="card-famous-note">${esc(item.famous_note || '')}</div>` : ''}
      <div class="tiles-row"><span class="tiles-big">${fmt(s.total_tiles)}</span><span class="tiles-label">${esc(t('card.tilesLabel'))}</span></div>
      <div class="region-bars">${regionBarHtml('old', item.regions.old)}${regionBarHtml('cape', item.regions.cape)}${regionBarHtml('new', item.regions.new)}</div>
      <div class="card-stats-line">
        <span class="isl-counts"><span>🏝 <b>${s.large_islands}</b> ${esc(t('sizeWord.large'))}</span><span><b>${s.medium_islands}</b> ${esc(t('sizeWord.medium'))}</span><span><b>${s.small_islands}</b> ${esc(t('sizeWord.small'))}</span></span>
        <span title="${esc(t('card.scoreTitle'))}">${esc(t('card.score', { score: fmt(s.weighted_score) }))}</span>
      </div>
      <div class="card-actions">
        <button class="btn-outline" data-action="open-detail" data-seed="${seed}">${esc(t('card.openMap'))}</button>
        <button class="btn-brass" data-action="quick-save" data-seed="${seed}" data-maptype="${esc(cfg.maptype)}" data-role="cta">${esc(saved ? t('card.inColl') : t('card.ctaSave'))}</button>
      </div>
    </div>
  </article>`;
}

function updateGalleryHeading() {
  const h = $('galleryHeading');
  if (state.mode === 'random') h.textContent = t('gallery.heading.random');
  else if (state.mode === 'famous') h.textContent = t('gallery.heading.famous');
  else h.textContent = (state.noRiversOld && state.noRiversNew)
    ? t('gallery.heading.topRiverless')
    : t('gallery.heading.topAll');

  $('galleryMeta').textContent = state.loading
    ? t('gallery.loading')
    : t('gallery.meta', { shown: fmt(state.items.length), total: fmt(state.total), source: state.source || t('common.ready') });
  $('gallerySourcePill').textContent = state.loading ? t('gallery.pillLoading') : `📡 ${state.source || t('common.readyCap')}`;

  const pag = $('paginationBar');
  pag.classList.toggle('hidden', state.mode !== 'top');
  const pages = Math.max(1, Math.ceil(Number(state.total || 0) / state.limit));
  $('pageIndicator').textContent = t('page.indicator', { page: state.page, pages });
  $('btnPrevPage').disabled = state.loading || state.page <= 1;
  $('btnNextPage').disabled = state.loading || state.page >= pages;
  const shuffleBtn = $('btnShuffleNow');
  shuffleBtn.disabled = state.loading;
  shuffleBtn.textContent = state.mode === 'random' ? t('shuffle.again') : t('shuffle.new');
  document.querySelectorAll('.mode-btn').forEach((b) => b.classList.toggle('active', b.dataset.mode === state.mode));
}

function renderGallery() {
  const grid = $('galleryGrid');
  const empty = $('galleryEmpty');
  grid.innerHTML = state.items.map((it, i) => galleryCardHtml(it, i)).join('');
  empty.classList.toggle('hidden', state.items.length > 0 || state.loading);
  attachCardImageHandlers(grid);
  updateGalleryHeading();
}

function buildGalleryUrl() {
  const p = configParams(state.filters);
  p.set('mode', state.mode);
  p.set('no_rivers_old', String(state.noRiversOld));
  p.set('no_rivers_new', String(state.noRiversNew));
  p.set('limit', String(state.limit));
  p.set('page', String(state.page));
  if (state.mode === 'random') {
    if (state.salt == null) state.salt = Math.floor(Math.random() * 2000000000);
    p.set('salt', String(state.salt));
  }
  return `/api/gallery?${p.toString()}`;
}

async function loadGallery() {
  cancelFilterDebounce();
  const seq = ++state.reqSeq;
  state.loading = true;
  state.items = [];
  $('galleryEmpty').classList.add('hidden');
  $('galleryGrid').innerHTML = skeletonHtml(Math.min(state.limit, 9));
  $('galleryGrid').setAttribute('aria-busy', 'true');
  updateGalleryHeading();
  try {
    const data = await api(buildGalleryUrl());
    if (seq !== state.reqSeq) return;
    state.items = data.items || [];
    state.source = data.source || '';
    state.total = data.total_available || state.items.length;
    state.loading = false;
    $('galleryGrid').removeAttribute('aria-busy');
    renderGallery();
  } catch (err) {
    if (seq !== state.reqSeq) return;
    state.loading = false;
    state.items = [];
    $('galleryGrid').removeAttribute('aria-busy');
    $('galleryGrid').innerHTML = '';
    $('galleryEmpty').classList.remove('hidden');
    updateGalleryHeading();
    showToast(t('toast.galleryErr', { err: err.message }), true);
  }
}

/* ---------------- Collection (Min Samling) ---------------- */
async function refreshCollection() {
  try {
    const data = await api(`/api/collection?lang=${encodeURIComponent(getLang())}`);
    state.collection = data.items || [];
  } catch (err) {
    showToast(t('toast.collectionErr', { err: err.message }), true);
  }
  $('collectionCount').textContent = String(state.collection.length);
  updateSavedIndicators();
  if (state.tab === 'collection') renderCollection();
  return state.collection;
}

function updateSavedIndicators() {
  document.querySelectorAll('[data-action="quick-save"]').forEach((btn) => {
    const saved = !!findSaved(btn.dataset.seed, btn.dataset.maptype || (state.filters && state.filters.maptype));
    if (btn.dataset.role === 'bookmark') {
      btn.classList.toggle('saved', saved);
      btn.textContent = saved ? '★' : '☆';
      btn.title = saved ? t('card.bmOpen') : t('card.bmSave');
    } else if (btn.dataset.role === 'cta') {
      btn.textContent = saved ? t('card.inColl') : t('card.ctaSave');
    }
  });
  // Update gallery card "I samlingen" badge visibility
  document.querySelectorAll('.seed-card[data-seed]').forEach((card) => {
    const seed = card.dataset.seed;
    const cta = card.querySelector('[data-role="cta"]');
    if (!cta) return;
    const saved = !!findSaved(seed, cta.dataset.maptype || 'Corners');
    const row = card.querySelector('.card-badge-row');
    const existing = row && row.querySelector('.badge-saved');
    if (saved && row && !existing) {
      const b = document.createElement('span');
      b.className = 'badge badge-saved'; b.textContent = t('card.saved');
      row.appendChild(b);
    } else if (!saved && existing) existing.remove();
  });
}

function collectionCardHtml(item) {
  const a = item.analysis || {};
  const s = a.summary || { total_tiles: 0, large_islands: 0, medium_islands: 0, small_islands: 0, total_rivers: 0 };
  const cfg = normalizeConfig(item.config || (a.config || {}));
  const seed = item.seed;
  const shots = item.screenshots || [];
  const stars = Array.from({ length: 5 }, (_, i) => `<span class="${i < (item.rating || 0) ? '' : 'off'}">★</span>`).join('');
  const tags = (item.tags || []).map((t) => `<span class="tag-chip">${esc(t)}</span>`).join('');
  const shotStrip = shots.slice(0, 5).map((fn) => `<span class="mini-shot" data-action="lightbox" data-src="/screenshots/${encodeURIComponent(fn)}" title="${esc(t('coll.shotView'))}"><img src="/screenshots/${encodeURIComponent(fn)}" alt="${esc(t('coll.shotAlt'))}" loading="lazy" /></span>`).join('')
    + (shots.length > 5 ? `<span class="more-shots">${esc(t('coll.moreShots', { n: shots.length - 5 }))}</span>` : '');
  const imgSrc = renderUrl(seed, 'triptych', 380, 'diamond', false, cfg);
  const riverBadge = riverBadgeHtml(s.total_rivers, true);

  return `<article class="seed-card coll-card" data-coll-id="${esc(item.id)}">
    <div class="card-media is-loading" data-action="open-coll" data-id="${esc(item.id)}" title="${esc(t('coll.openTitle'))}">
      <img src="${imgSrc}" alt="${esc(t('card.imgAlt', { seed }))}" loading="lazy" decoding="async" />
      <span class="card-zoom-hint">${esc(t('coll.zoomHint'))}</span>
    </div>
    <div class="coll-body">
      <div class="coll-title-row"><h3 class="coll-title">${esc(item.title || `Seed ${seed}`)}</h3><span class="coll-stars" title="${esc(t('coll.starsTitle', { rating: item.rating || 0 }))}">${stars}</span></div>
      <div class="card-badge-row"><span class="badge">🗺 ${esc(cfg.maptype)} · ${esc(cfg.mapsize)}</span>${riverBadge}${cfg.dlc12 ? '<span class="badge">DLC 12</span>' : ''}</div>
      <div class="coll-seed-line"><b>${seed}</b><span>·</span><span>${esc(t('coll.tiles', { tiles: fmt(s.total_tiles) }))}</span><span>·</span><span>${esc(t('coll.islandCounts', { l: s.large_islands, m: s.medium_islands, s: s.small_islands }))}</span></div>
      ${tags ? `<div class="coll-tags">${tags}</div>` : ''}
      ${item.notes ? `<p class="coll-notes">${esc(item.notes)}</p>` : ''}
      ${shots.length ? `<div class="coll-shots-strip">${shotStrip}</div>` : ''}
      <div class="card-actions">
        <button class="btn-outline" data-action="open-coll" data-id="${esc(item.id)}">${esc(t('coll.openEdit'))}</button>
        <button class="btn-brass" data-action="copy-seed" data-seed="${seed}">${esc(t('modal.copyBtn'))}</button>
      </div>
    </div>
  </article>`;
}

function renderCollection() {
  const q = state.collectionSearch.trim().toLowerCase();
  const items = state.collection.filter((it) => {
    if (!q) return true;
    const hay = [it.title, it.seed, it.notes, ...(it.tags || []), it.config && it.config.maptype].join(' ').toLowerCase();
    return hay.includes(q);
  });
  const grid = $('collectionGrid');
  const empty = $('collectionEmpty');
  if (!state.collection.length) {
    grid.innerHTML = '';
    empty.classList.remove('hidden');
    empty.querySelector('h3').textContent = t('coll.empty.h3');
    return;
  }
  if (!items.length) {
    grid.innerHTML = '';
    empty.classList.remove('hidden');
    empty.querySelector('h3').textContent = t('coll.emptySearch');
    return;
  }
  empty.classList.add('hidden');
  grid.innerHTML = items.map((it) => collectionCardHtml(it)).join('');
  attachCardImageHandlers(grid);
}

/* ---------------- Detail Modal ---------------- */
let modalReqSeq = 0;

function updateStarPicker() {
  const picker = $('bmStarPicker');
  picker.dataset.rating = String(state.rating);
  picker.querySelectorAll('button').forEach((b) => {
    b.classList.toggle('on', Number(b.dataset.star) <= state.rating);
  });
}

function renderBookmarkForm(entry) {
  state.rating = entry && entry.rating ? Number(entry.rating) : 5;
  updateStarPicker();
  $('bmTitle').value = entry ? (entry.title || '') : '';
  $('bmTags').value = entry ? (entry.tags || []).join(', ') : '';
  $('bmNotes').value = entry ? (entry.notes || '') : '';
  $('bmDeleteBtn').classList.toggle('hidden', !state.entryId);
  $('bmSaveBtn').textContent = state.entryId ? t('bm.update') : t('bm.saveNew');
  renderBookmarkShots();
}

function renderBookmarkShots() {
  const grid = $('bmScreenshotsGrid');
  if (!state.entryScreenshots.length) {
    grid.innerHTML = `<div class="shots-empty">${esc(t('shots.empty'))}</div>`;
    return;
  }
  grid.innerHTML = state.entryScreenshots.map((fn) => {
    const url = `/screenshots/${encodeURIComponent(fn)}`;
    return `<div class="shot-thumb" data-action="lightbox" data-src="${url}" title="${esc(t('shots.thumbTitle'))}">
      <img src="${url}" alt="${esc(t('shots.thumbAlt'))}" loading="lazy" />
      <button class="shot-del" data-action="delete-shot" data-filename="${esc(fn)}" title="${esc(t('shots.delTitle'))}">✕</button>
    </div>`;
  }).join('');
}

function modalImageSet(region) {
  const img = $('modalMapImage');
  const size = region === 'triptych' ? 480 : 900;
  img.classList.add('loading');
  img.onload = () => img.classList.remove('loading');
  img.onerror = () => { img.classList.remove('loading'); showToast(t('toast.mapErr'), true); };
  img.src = renderUrl(state.modalSeed, region, size, state.modalView, state.modalLabels, state.modalConfig);
  img.alt = region === 'triptych'
    ? t('modal.triptychAlt', { seed: state.modalSeed })
    : t('modal.regionAlt', { region: regionFull(region), seed: state.modalSeed });
}

function renderModalHeader() {
  const d = state.detail;
  const s = d.summary;
  const c = normalizeConfig(d.config || state.modalConfig);
  $('modalSeedTitle').textContent = String(d.seed);
  $('modalKicker').textContent = `ANNO 1800 MAP SEED · ${c.maptype.toUpperCase()} · ${c.mapsize.toUpperCase()}`;

  const badges = [
    `<span class="badge">🗺 ${esc(c.maptype)}</span>`,
    `<span class="badge">${esc(t('modal.badge.map', { v: c.mapsize }))}</span>`,
    `<span class="badge">${esc(t('modal.badge.islands', { v: c.islandsize }))}</span>`,
    `<span class="badge">⚔ ${esc(c.difficulty === 'Hard' ? t('modal.diffHard') : t('opt.diff.Normal'))}</span>`,
    `<span class="badge">${esc(gamemodeLabel(c.gamemode))}</span>`,
    c.dlc12 ? `<span class="badge badge-teal">${esc(t('modal.badge.dlcOn'))}</span>` : `<span class="badge">${esc(t('modal.badge.dlcOff'))}</span>`,
    riverBadgeHtml(s.total_rivers, false),
  ];
  $('modalBadges').innerHTML = badges.join('');

  $('modalScoreBlock').innerHTML = `
    <div class="score-tile"><div class="st-val">${fmt(s.total_tiles)}</div><div class="st-lbl">${esc(t('score.tiles'))}</div></div>
    <div class="score-tile"><div class="st-val">${fmt(s.weighted_score)}</div><div class="st-lbl">${esc(t('score.weighted'))}</div></div>
    <div class="score-tile ${s.total_rivers === 0 ? 'teal' : ''}"><div class="st-val">${s.large_islands}</div><div class="st-lbl">${esc(t('score.large'))}</div></div>
    <div class="score-tile ${s.total_rivers === 0 ? 'teal' : ''}"><div class="st-val">${s.total_rivers === 0 ? '0' : s.total_rivers}</div><div class="st-lbl">${esc(s.total_rivers === 0 ? t('score.riversZero') : t('score.riversAll'))}</div></div>`;
}

function renderRegionStats() {
  const d = state.detail;
  const cont = { old: null, cape: 'Crown Falls', new: d.config && d.config.dlc12 ? 'Manola' : null };
  $('modalRegionStats').innerHTML = ['old', 'cape', 'new'].map((key) => {
    const r = d.regions[key];
    const rTitle = regionFull(key);
    const riverTxt = r.rivers === 0
      ? `<span class="ok">${esc(t('card.riverlessShort'))}</span>`
      : `<span class="river">🌊 ${esc(riverWord(r.rivers))}</span>`;
    return `<div class="rstat-card ${state.modalRegion === key ? 'active' : ''}" data-action="pick-region" data-region="${key}" title="${esc(t('rstat.tooltip', { title: rTitle }))}">
      <div class="rstat-head"><span class="rstat-title"><span class="rbar-dot" style="background:${REGION_COLORS[key]}"></span>${esc(rTitle)}</span><span class="rstat-tiles">${fmt(r.tiles)}</span></div>
      <div class="rstat-sub"><span>🏝 ${r.counts.large} ${esc(t('sizeWord.large'))} · ${r.counts.medium} ${esc(t('sizeWord.medium'))} · ${r.counts.small} ${esc(t('sizeWord.small'))}</span>${riverTxt}${cont[key] ? `<span>${esc(t('rstat.cont', { name: cont[key] }))}</span>` : ''}</div>
    </div>`;
  }).join('');
}

function renderNpcList() {
  const d = state.detail;
  const cards = [];
  ['old', 'cape', 'new'].forEach((key) => {
    (d.regions[key].npcs || []).forEach((n) => {
      const role = n.kind === 'pirate' ? t('npc.role.pirate') : t('npc.role.trader');
      const regionName = regionFull(key);
      cards.push(`<div class="npc-card" title="${esc(t('npc.tooltip', { name: n.name, role, region: regionName }))}">
        <img src="/pics/${encodeURIComponent(n.portrait)}" alt="${esc(n.name)}" loading="lazy" onerror="this.style.visibility='hidden'" />
        <div><div class="npc-name">${esc(n.name)}</div><div class="npc-role ${n.kind === 'pirate' ? 'pirate' : ''}">${esc(t('npc.roleLine', { role, region: regionName }))}</div></div>
      </div>`);
    });
  });
  $('modalNpcList').innerHTML = cards.length ? cards.join('') : `<div class="shots-empty">${esc(t('npc.empty'))}</div>`;
}

function renderIslandChips() {
  const regionKey = state.modalChipRegion;
  const region = state.detail.regions[regionKey];
  document.querySelectorAll('#modalIslandRegionFilter .chip').forEach((b) => {
    b.classList.toggle('active', b.dataset.chipreg === regionKey);
  });
  // If viewing triptych and chip region differs, switching chips also focuses that region on the map
  if (state.modalRegion !== 'triptych' && state.modalRegion !== regionKey) {
    state.modalRegion = regionKey;
    document.querySelectorAll('.region-tab').forEach((b) => b.classList.toggle('active', b.dataset.region === regionKey));
    document.querySelectorAll('.rstat-card').forEach((c) => c.classList.toggle('active', c.dataset.region === regionKey));
    modalImageSet(regionKey);
  }
  const islands = region.islands || [];
  $('modalIslandChips').innerHTML = islands.map((i) => {
    const sz = Number(i.sz);
    const cls = [i.has_river ? 'river' : '', i.is_starter ? 'starter' : ''].join(' ');
    const title = t('chips.tooltip', {
      size: [0, 1, 2].includes(sz) ? sizeName(sz) : t('sizeFallback'),
      tiles: fmt(i.tiles),
      starter: i.is_starter ? t('chips.starter') : '',
      river: i.has_river ? t('chips.hasRiver') : t('chips.riverless'),
    });
    return `<span class="isl-chip ${cls}" title="${esc(title)}">
      <span class="sz-dot" style="background:${SIZE_COLORS[sz] || SIZE_COLORS[0]}"></span>
      <span class="code">${esc(i.code)}</span>
      ${i.is_starter ? `<span class="mini-star" title="${esc(t('chips.starterTitle'))}">${esc(t('chips.starterBadge'))}</span>` : ''}
      <span>${fmt(i.tiles)}</span>${i.has_river ? `<span title="${esc(t('chips.hasRiverTitle'))}">〰</span>` : ''}
    </span>`;
  }).join('') || `<div class="shots-empty">${esc(t('chips.empty'))}</div>`;
}

function renderModalContent() {
  if (!state.detail) return;
  renderModalHeader();
  renderRegionStats();
  renderNpcList();
  renderIslandChips();
  applyModalTabsUI();
}

function applyModalTabsUI() {
  document.querySelectorAll('.region-tab').forEach((b) => b.classList.toggle('active', b.dataset.region === state.modalRegion));
  document.querySelectorAll('.rstat-card').forEach((c) => c.classList.toggle('active', c.dataset.region === state.modalRegion));
  document.querySelectorAll('[data-mview]').forEach((b) => b.classList.toggle('active', b.dataset.mview === state.modalView));
}

function setModalRegion(region) {
  state.modalRegion = region;
  if (region !== 'triptych') state.modalChipRegion = region;
  applyModalTabsUI();
  modalImageSet(region);
  renderRegionStats();
  renderIslandChips();
}

async function openDetail(seed, cfg, opts = {}) {
  seed = Number(seed);
  if (!Number.isInteger(seed) || seed < 0 || seed > 2147483647) {
    showToast(t('toast.seedRange'), true);
    return;
  }
  const c = normalizeConfig(cfg || state.filters);
  const seq = ++modalReqSeq;
  state.modalSeed = seed;
  state.modalConfig = c;
  state.detail = null;
  state.modalRegion = 'triptych';
  state.modalChipRegion = 'old';
  state.modalView = state.view;
  state.modalLabels = state.labels;

  const entry = opts.entry || findSaved(seed, c.maptype);
  state.entryId = entry ? entry.id : null;
  state.entryScreenshots = entry && entry.screenshots ? [...entry.screenshots] : [];
  renderBookmarkForm(entry);

  $('modalSeedTitle').textContent = String(seed);
  $('modalKicker').textContent = 'ANNO 1800 MAP SEED';
  $('modalBadges').innerHTML = `<span class="badge">${esc(t('modal.analyzing'))}</span>`;
  $('modalScoreBlock').innerHTML = '';
  $('modalRegionStats').innerHTML = `<div class="shots-empty">${esc(t('modal.analyzingRegions'))}</div>`;
  $('modalNpcList').innerHTML = '';
  $('modalIslandChips').innerHTML = '';
  applyModalTabsUI();
  modalImageSet('triptych');

  const modal = $('detailModal');
  modal.classList.remove('hidden');
  document.body.style.overflow = 'hidden';
  modal.querySelector('.modal-shell').scrollTop = 0;

  try {
    const data = await api(`/api/seed/${seed}?${configParams(c).toString()}`);
    if (seq !== modalReqSeq) return;
    state.detail = data;
    renderModalContent();
  } catch (err) {
    if (seq !== modalReqSeq) return;
    $('modalBadges').innerHTML = '';
    $('modalRegionStats').innerHTML = `<div class="shots-empty">${esc(t('modal.analyzeFail', { err: err.message }))}</div>`;
    showToast(t('toast.analyzeErr', { err: err.message }), true);
  }
}

function closeDetail() {
  modalReqSeq++;
  $('detailModal').classList.add('hidden');
  state.modalSeed = null;
  state.detail = null;
  document.body.style.overflow = '';
}

function collectBookmarkPayload() {
  return {
    ...(state.entryId ? { id: state.entryId } : {}),
    seed: Number(state.modalSeed),
    title: $('bmTitle').value.trim(),
    rating: state.rating,
    tags: $('bmTags').value.split(',').map((t) => t.trim()).filter(Boolean),
    notes: $('bmNotes').value,
    config: normalizeConfig(state.modalConfig),
  };
}

async function saveBookmark(silent = false) {
  if (state.modalSeed == null) return null;
  try {
    const res = await api(`/api/collection?lang=${encodeURIComponent(getLang())}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(collectBookmarkPayload()),
    });
    const item = res.item;
    state.entryId = item.id;
    $('bmTitle').value = item.title || '';
    $('bmDeleteBtn').classList.remove('hidden');
    $('bmSaveBtn').textContent = t('bm.update');
    await refreshCollection();
    if (!silent) showToast(state.tab === 'collection' ? t('toast.seedUpdated') : t('toast.seedSaved', { seed: state.modalSeed }));
    return item;
  } catch (err) {
    showToast(t('toast.saveErr', { err: err.message }), true);
    throw err;
  }
}

async function quickSave(seed, maptype) {
  const item = state.items.find((x) => Number(x.seed) === Number(seed) && normalizeConfig(x.config).maptype === maptype);
  const cfg = normalizeConfig(item ? item.config : { ...state.filters, maptype });
  const isRiverless = item ? item.summary.total_rivers === 0 : (state.noRiversOld && state.noRiversNew);
  const tags = [cfg.maptype, ...(isRiverless ? [t('tag.riverless')] : [])];
  try {
    await api(`/api/collection?lang=${encodeURIComponent(getLang())}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        seed: Number(seed),
        title: item && item.famous_label ? item.famous_label : `Seed ${seed} (${cfg.maptype})`,
        rating: 5,
        tags,
        notes: item && item.famous_note ? item.famous_note : '',
        config: cfg,
      }),
    });
    await refreshCollection();
    showToast(t('toast.quickSaved', { seed }));
  } catch (err) {
    showToast(t('toast.quickSaveErr', { err: err.message }), true);
  }
}

async function deleteFromModal() {
  if (!state.entryId) return;
  if (!window.confirm(t('confirm.deleteSeed', { seed: state.modalSeed }))) return;
  try {
    await api(`/api/collection/${encodeURIComponent(state.entryId)}?lang=${encodeURIComponent(getLang())}`, { method: 'DELETE' });
    state.entryId = null;
    state.entryScreenshots = [];
    renderBookmarkForm(null);
    await refreshCollection();
    showToast(t('toast.removed'));
  } catch (err) {
    showToast(t('toast.removeErr', { err: err.message }), true);
  }
}

async function uploadScreenshot(file) {
  if (!file) return;
  if (!file.type || !file.type.startsWith('image/')) { showToast(t('toast.imgOnly'), true); return; }
  if (file.size > 20 * 1024 * 1024) { showToast(t('toast.imgTooBig'), true); return; }
  try {
    if (!state.entryId) await saveBookmark(true);
    const fd = new FormData();
    const fname = file.name && file.name !== 'image.png' ? file.name : `screenshot_${Date.now()}.png`;
    fd.append('file', file, fname);
    const res = await api(`/api/collection/${encodeURIComponent(state.entryId)}/screenshots?lang=${encodeURIComponent(getLang())}`, { method: 'POST', body: fd });
    state.entryScreenshots = res.item.screenshots || [];
    renderBookmarkShots();
    await refreshCollection();
    showToast(t('toast.shotAdded'));
  } catch (err) {
    showToast(t('toast.shotUploadErr', { err: err.message }), true);
  }
}

async function deleteShot(filename) {
  if (!state.entryId || !filename) return;
  if (!window.confirm(t('confirm.deleteShot'))) return;
  try {
    const res = await api(`/api/collection/${encodeURIComponent(state.entryId)}/screenshots/${encodeURIComponent(filename)}?lang=${encodeURIComponent(getLang())}`, { method: 'DELETE' });
    state.entryScreenshots = res.item.screenshots || [];
    renderBookmarkShots();
    await refreshCollection();
    showToast(t('toast.shotRemoved'));
  } catch (err) {
    showToast(t('toast.shotRemoveErr', { err: err.message }), true);
  }
}

/* ---------------- Lightbox ---------------- */
function showLightbox(src) {
  $('lightboxImg').src = src;
  $('lightbox').classList.remove('hidden');
}
function closeLightbox() {
  $('lightbox').classList.add('hidden');
  $('lightboxImg').src = '';
}

/* ---------------- Controls / Filter plumbing ---------------- */
function readFiltersFromControls() {
  const gm = $('selGamemode').value;
  const camp = gm === 'CampaignMode';
  if (camp) { $('selMaptype').value = 'Archipelago'; $('selMapsize').value = 'Large'; }
  $('selMaptype').disabled = camp;
  $('selMapsize').disabled = camp;
  state.filters = normalizeConfig({
    maptype: $('selMaptype').value,
    mapsize: $('selMapsize').value,
    islandsize: $('selIslandsize').value,
    difficulty: $('selDifficulty').value,
    gamemode: gm,
    dlc12: $('chkDlc12').checked,
    oldworldnpcs: Number($('selOldNpcs').value),
    oldworldpirate: Number($('selOldPirate').value),
    newworldnpcs: Number($('selNewNpcs').value),
    newworldpirate: Number($('selNewPirate').value),
  });
  state.noRiversOld = $('chkNoRiversOld').checked;
  state.noRiversNew = $('chkNoRiversNew').checked;
  state.limit = Number($('selPerPage').value) || 12;
}

function syncControlsFromState() {
  const f = normalizeConfig(state.filters);
  $('selMaptype').value = f.maptype;
  $('selMapsize').value = f.mapsize;
  $('selIslandsize').value = f.islandsize;
  $('selDifficulty').value = f.difficulty;
  $('selGamemode').value = f.gamemode;
  $('selMaptype').disabled = f.gamemode === 'CampaignMode';
  $('selMapsize').disabled = f.gamemode === 'CampaignMode';
  $('selOldNpcs').value = String(f.oldworldnpcs);
  $('selOldPirate').value = String(f.oldworldpirate);
  $('selNewNpcs').value = String(f.newworldnpcs);
  $('selNewPirate').value = String(f.newworldpirate);
  $('chkDlc12').checked = f.dlc12;
  $('chkNoRiversOld').checked = state.noRiversOld;
  $('chkNoRiversNew').checked = state.noRiversNew;
  $('selPerPage').value = String(state.limit);
  $('toggleViewBtn').textContent = state.view === 'diamond' ? t('view.diamond') : t('view.square');
  $('toggleLabelsBtn').classList.toggle('active', state.labels);
  $('toggleLabelsBtn').textContent = state.labels ? t('labels.on') : t('labels.off');
}

let filterDebounce = null;
function cancelFilterDebounce() {
  if (filterDebounce) { clearTimeout(filterDebounce); filterDebounce = null; }
}

function onFiltersChanged() {
  readFiltersFromControls();
  state.page = 1;
  if (state.mode === 'random') state.salt = null;
  syncControlsFromState();
  // Debounce so changing several dropdowns in a row only triggers one backend search
  if (filterDebounce) clearTimeout(filterDebounce);
  filterDebounce = setTimeout(() => {
    filterDebounce = null;
    loadGallery();
  }, 280);
}

function resetFilters() {
  cancelFilterDebounce();
  state.filters = { ...DEFAULT_FILTERS };
  state.noRiversOld = true;
  state.noRiversNew = true;
  state.limit = 12;
  state.page = 1;
  state.salt = null;
  state.view = 'diamond';
  state.labels = true;
  state.mode = 'top';
  syncControlsFromState();
  if (state.modalSeed != null) { state.modalView = state.view; state.modalLabels = state.labels; applyModalTabsUI(); modalImageSet(state.modalRegion); }
  loadGallery();
}

function refreshGalleryImages() {
  if (state.loading) return;
  if (state.items.length) renderGallery();
}

function bindEvents() {
  // Top navigation tabs
  document.querySelectorAll('.nav-tab').forEach((b) => b.addEventListener('click', () => switchTab(b.dataset.tab)));

  // Gallery modes
  document.querySelectorAll('.mode-btn').forEach((b) => b.addEventListener('click', () => {
    state.mode = b.dataset.mode;
    state.page = 1;
    if (state.mode === 'random') state.salt = null;
    loadGallery();
  }));

  // Lookup
  const doLookup = () => {
    const raw = $('seedLookupInput').value.trim();
    if (!/^\d+$/.test(raw)) { showToast(t('toast.invalidSeedNum'), true); return; }
    const seed = Number(raw);
    if (seed < 0 || seed > 2147483647) { showToast(t('toast.seedRange2'), true); return; }
    openDetail(seed, state.filters);
  };
  $('seedLookupBtn').addEventListener('click', doLookup);
  $('seedLookupInput').addEventListener('keydown', (e) => { if (e.key === 'Enter') doLookup(); });

  // View & label toggles
  $('toggleViewBtn').addEventListener('click', () => {
    state.view = state.view === 'diamond' ? 'square' : 'diamond';
    syncControlsFromState();
    refreshGalleryImages();
    if (state.modalSeed != null) {
      state.modalView = state.view;
      applyModalTabsUI();
      modalImageSet(state.modalRegion);
    }
  });
  $('toggleLabelsBtn').addEventListener('click', () => {
    state.labels = !state.labels;
    syncControlsFromState();
    refreshGalleryImages();
    if (state.modalSeed != null) {
      state.modalLabels = state.labels;
      modalImageSet(state.modalRegion);
    }
  });
  $('toggleFiltersBtn').addEventListener('click', () => {
    const drawer = $('advancedDrawer');
    const open = drawer.classList.toggle('collapsed') === false;
    $('toggleFiltersBtn').classList.toggle('active', open);
  });

  // Filter controls
  ['selMaptype', 'selMapsize', 'selIslandsize', 'selDifficulty', 'selGamemode', 'selOldNpcs', 'selOldPirate', 'selNewNpcs', 'selNewPirate', 'selPerPage', 'chkDlc12', 'chkNoRiversOld', 'chkNoRiversNew']
    .forEach((id) => $(id).addEventListener('change', onFiltersChanged));
  $('btnResetFilters').addEventListener('click', resetFilters);
  $('btnEmptyReset').addEventListener('click', resetFilters);

  // Pagination & shuffle
  $('btnPrevPage').addEventListener('click', () => { if (state.page > 1) { state.page--; loadGallery(); window.scrollTo({ top: 0, behavior: 'smooth' }); } });
  $('btnNextPage').addEventListener('click', () => {
    const pages = Math.max(1, Math.ceil(Number(state.total || 0) / state.limit));
    if (state.page < pages) { state.page++; loadGallery(); window.scrollTo({ top: 0, behavior: 'smooth' }); }
  });
  $('btnShuffleNow').addEventListener('click', () => {
    state.mode = 'random';
    state.page = 1;
    state.salt = null;
    loadGallery();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  // Collection view
  $('btnGoExplore').addEventListener('click', () => switchTab('gallery'));
  $('collectionSearch').addEventListener('input', (e) => { state.collectionSearch = e.target.value; renderCollection(); });

  // Detail modal controls
  $('modalCloseBtn').addEventListener('click', closeDetail);
  $('detailModal').addEventListener('click', (e) => { if (e.target === $('detailModal')) closeDetail(); });
  $('modalCopySeedBtn').addEventListener('click', () => { if (state.modalSeed != null) copyText(state.modalSeed, t('toast.seedCopied', { seed: state.modalSeed })); });
  document.querySelectorAll('.region-tab').forEach((b) => b.addEventListener('click', () => setModalRegion(b.dataset.region)));
  document.querySelectorAll('[data-mview]').forEach((b) => b.addEventListener('click', () => {
    state.modalView = b.dataset.mview;
    applyModalTabsUI();
    modalImageSet(state.modalRegion);
  }));
  document.querySelectorAll('#modalIslandRegionFilter .chip').forEach((b) => b.addEventListener('click', () => {
    state.modalChipRegion = b.dataset.chipreg;
    renderIslandChips();
  }));

  // Star picker
  $('bmStarPicker').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-star]');
    if (!b) return;
    state.rating = Number(b.dataset.star);
    updateStarPicker();
  });

  // Bookmark actions
  $('bmSaveBtn').addEventListener('click', async () => { try { await saveBookmark(false); } catch (_) { /* toast already shown */ } });
  $('bmDeleteBtn').addEventListener('click', deleteFromModal);

  // Screenshot upload / dropzone / paste
  const fileInput = $('shotFileInput');
  const dropzone = $('shotDropzone');
  dropzone.addEventListener('click', () => fileInput.click());
  dropzone.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileInput.click(); } });
  fileInput.addEventListener('change', async () => {
    const f = fileInput.files && fileInput.files[0];
    fileInput.value = '';
    if (f) await uploadScreenshot(f);
  });
  dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('dragover'); });
  dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
  dropzone.addEventListener('drop', async (e) => {
    e.preventDefault();
    dropzone.classList.remove('dragover');
    const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
    if (f) await uploadScreenshot(f);
  });
  document.addEventListener('paste', async (e) => {
    if ($('detailModal').classList.contains('hidden')) return;
    const items = e.clipboardData && e.clipboardData.items ? Array.from(e.clipboardData.items) : [];
    const imgItem = items.find((it) => it.type && it.type.startsWith('image/'));
    if (!imgItem) return;
    e.preventDefault();
    const file = imgItem.getAsFile();
    if (file) await uploadScreenshot(file);
  });

  // Lightbox
  $('lightboxClose').addEventListener('click', closeLightbox);
  $('lightbox').addEventListener('click', (e) => { if (e.target === $('lightbox')) closeLightbox(); });

  // Global keyboard
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (!$('lightbox').classList.contains('hidden')) closeLightbox();
      else if (!$('detailModal').classList.contains('hidden')) closeDetail();
    }
  });

  // Delegated action clicks (cards, modal sidebar, collection)
  document.addEventListener('click', async (e) => {
    const el = e.target.closest('[data-action]');
    if (!el) return;
    const action = el.dataset.action;
    if (action === 'copy-seed') {
      e.stopPropagation();
      await copyText(el.dataset.seed, t('toast.seedCopied', { seed: el.dataset.seed }));
      return;
    }
    if (action === 'open-detail') {
      await openDetail(Number(el.dataset.seed), state.filters);
      return;
    }
    if (action === 'quick-save') {
      e.stopPropagation();
      const seed = Number(el.dataset.seed);
      const mt = el.dataset.maptype || state.filters.maptype;
      const saved = findSaved(seed, mt);
      if (saved) await openDetail(seed, saved.config || { ...state.filters, maptype: mt }, { entry: saved });
      else await quickSave(seed, mt);
      return;
    }
    if (action === 'open-coll') {
      const entry = state.collection.find((x) => x.id === el.dataset.id);
      if (entry) await openDetail(entry.seed, entry.config, { entry });
      return;
    }
    if (action === 'lightbox') {
      e.stopPropagation();
      showLightbox(el.dataset.src);
      return;
    }
    if (action === 'delete-shot') {
      e.stopPropagation();
      await deleteShot(el.dataset.filename);
      return;
    }
    if (action === 'pick-region') {
      setModalRegion(el.dataset.region);
      return;
    }
  });
}

/* ---------------- Language switching ---------------- */
function onLanguageChanged() {
  // Static DOM is already translated by i18n.js; refresh everything dynamic.
  syncControlsFromState();
  updateGalleryHeading();
  // Re-fetch gallery so backend-provided text (source pill, famous seed labels/notes) follows the language
  loadGallery();
  if (state.tab === 'collection') renderCollection();
  if (state.modalSeed != null) {
    $('bmSaveBtn').textContent = state.entryId ? t('bm.update') : t('bm.saveNew');
    if (state.detail) {
      renderModalContent();
    } else {
      $('modalBadges').innerHTML = `<span class="badge">${esc(t('modal.analyzing'))}</span>`;
      $('modalRegionStats').innerHTML = `<div class="shots-empty">${esc(t('modal.analyzingRegions'))}</div>`;
    }
    modalImageSet(state.modalRegion);
  }
}

/* ---------------- Boot ---------------- */
async function init() {
  initLang();
  syncControlsFromState();
  bindEvents();
  await refreshCollection();
  renderCollection();
  await loadGallery();
}

document.addEventListener('DOMContentLoaded', init);



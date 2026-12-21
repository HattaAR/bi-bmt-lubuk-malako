// Referensi desain UI: local zero-flicker cross-filtering for Jatuh Tempo Pembiayaan.
export function activateGroup(root, groupKey) {
  if (!root) return null;
  const columns = [...root.querySelectorAll('.mt-column[data-group]')];
  const views = [...root.querySelectorAll('.mt-panel-view[data-panel-group]')];
  if (!columns.length) return null;

  const keys = columns.map(col => col.dataset.group);
  const target = groupKey && keys.includes(groupKey) ? groupKey : null;

  const series = root.querySelector('.mt-column-series');
  if (series) series.classList.toggle('has-selection', target !== null);

  for (const col of columns) {
    const active = target !== null && col.dataset.group === target;
    col.classList.toggle('is-active', active);
    col.setAttribute('aria-pressed', active ? 'true' : 'false');
  }

  const panelTarget = target ?? (keys.includes('overdue') ? 'overdue' : keys[0]);
  const reduced = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  for (const view of views) {
    const isShown = view.dataset.panelGroup === panelTarget;
    const wasHidden = view.hidden;
    view.hidden = !isShown;
    if (view.dataset.panelGroup === 'overdue') {
      const heading = view.querySelector('h2');
      if (heading) {
        if (target === 'overdue' && view.dataset.activeTitle) {
          heading.textContent = view.dataset.activeTitle;
        } else if (target === null && view.dataset.defaultTitle) {
          heading.textContent = view.dataset.defaultTitle;
        }
      }
    }
    if (isShown && wasHidden && !reduced) {
      view.classList.remove('is-switching');
      void view.offsetWidth;
      view.classList.add('is-switching');
      const clear = () => view.classList.remove('is-switching');
      view.addEventListener('animationend', clear, { once: true });
      if (typeof view.querySelectorAll === 'function') {
        for (const track of view.querySelectorAll('.mt-track')) {
          if (typeof track.animate === 'function') {
            track.style.transformOrigin = 'left center';
            track.animate([{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], {
              duration: 280,
              easing: 'cubic-bezier(0.16, 1, 0.3, 1)',
            });
          }
        }
      }
    } else if (!isShown) {
      view.classList.remove('is-switching');
    }
  }

  root._activeGroup = target;
  return target;
}

export function bindMaturityCharts(root, { onSelect } = {}) {
  if (!root) return;
  for (const col of root.querySelectorAll('.mt-column[data-group]')) {
    const toggle = () => {
      const next = root._activeGroup === col.dataset.group ? null : col.dataset.group;
      const target = activateGroup(root, next);
      if (typeof onSelect === 'function') onSelect(target ?? '');
    };
    col.onclick = toggle;
    col.onkeydown = event => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        toggle();
      }
    };
  }
}

export default function ({ parentElement, data, setTriggerValue }) {
  const root = parentElement.querySelector('.mt-charts-mount');
  if (!root || !data) return;
  const defaultGroup = data.defaultGroup ?? null;
  const resetChanged = root._reset !== undefined && data.reset !== root._reset;
  const syncChanged = root._syncToken !== undefined
    ? data.syncToken !== root._syncToken
    : Boolean(data.syncToken && data.syncGroup);

  if (root._html !== data.html) {
    let preferred = root._activeGroup !== undefined
      ? root._activeGroup
      : (data.initialGroup ?? defaultGroup);
    if (resetChanged) preferred = null;
    else if (syncChanged) preferred = data.syncGroup ?? null;

    root.innerHTML = data.html; // Constructed and escaped by Python.
    root._html = data.html;
    root._scope = data.scope;
    root._reset = data.reset;
    root._syncToken = data.syncToken;
    bindMaturityCharts(root, { onSelect: key => setTriggerValue('selected', key) });
    activateGroup(root, preferred);
  } else if (resetChanged) {
    root._reset = data.reset;
    activateGroup(root, null);
  } else if (syncChanged) {
    root._syncToken = data.syncToken;
    activateGroup(root, data.syncGroup ?? null);
  }
}

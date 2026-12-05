import assert from 'node:assert/strict';
import mountCharts, { activateGroup, bindMaturityCharts } from '../assets/js/maturity_charts.js';

function makeEl({ tag = 'div', group = null, panelGroup = null, hidden = false } = {}) {
  const classes = new Set();
  const attrs = {};
  const listeners = {};
  let heading = null;
  const el = {
    tagName: tag.toUpperCase(),
    dataset: {},
    hidden,
    offsetWidth: 100,
    style: {},
    classList: {
      add(...names) { names.forEach(n => classes.add(n)); },
      remove(...names) { names.forEach(n => classes.delete(n)); },
      toggle(name, force) {
        const next = force === undefined ? !classes.has(name) : Boolean(force);
        if (next) classes.add(name);
        else classes.delete(name);
        return next;
      },
      contains(name) { return classes.has(name); },
    },
    setAttribute(k, v) { attrs[k] = String(v); },
    getAttribute(k) { return attrs[k]; },
    addEventListener(type, fn) { (listeners[type] ||= []).push(fn); },
    querySelector(sel) {
      if (sel === 'h2') return heading;
      return null;
    },
    setHeading(node) { heading = node; },
  };
  if (group) el.dataset.group = group;
  if (panelGroup) el.dataset.panelGroup = panelGroup;
  return el;
}

function makeChartDom(groups = ['overdue', 'next30', 'next60', 'next90', 'later']) {
  const series = makeEl({ tag: 'ol' });
  const columns = groups.map(g => makeEl({ tag: 'li', group: g }));
  const views = groups.map(g => {
    const view = makeEl({ tag: 'div', panelGroup: g, hidden: g !== 'overdue' });
    const heading = { textContent: g === 'overdue' ? 'Kolektibilitas kontrak yang sudah lewat jatuh tempo' : `Panel ${g}` };
    view.setHeading(heading);
    if (g === 'overdue') {
      view.dataset.defaultTitle = 'Kolektibilitas kontrak yang sudah lewat jatuh tempo';
      view.dataset.activeTitle = 'Kolektibilitas — Lewat jatuh tempo';
    }
    return view;
  });
  const root = {
    innerHTML: '',
    querySelector(sel) {
      if (sel === '.mt-column-series') return series;
      return null;
    },
    querySelectorAll(sel) {
      if (sel === '.mt-column[data-group]') return columns;
      if (sel === '.mt-panel-view[data-panel-group]') return views;
      return [];
    },
  };
  const parentElement = {
    querySelector(sel) {
      return sel === '.mt-charts-mount' ? root : null;
    },
  };
  return { parentElement, root, series, columns, views };
}

// 1. Default state: normal bars, NO selection/dimming, default overdue title
const dom = makeChartDom();
const selectedLog = [];
mountCharts({
  parentElement: dom.parentElement,
  data: { html: '<v1>', scope: '1|None|None', reset: 0, defaultGroup: null, initialGroup: null, syncToken: 0, syncGroup: null },
  setTriggerValue: (_name, val) => selectedLog.push(val),
});

assert.equal(dom.root._activeGroup, null);
assert.equal(dom.series.classList.contains('has-selection'), false);
assert.equal(dom.views[0].hidden, false);
assert.equal(dom.views[0].querySelector('h2').textContent, 'Kolektibilitas kontrak yang sudah lewat jatuh tempo');
for (const col of dom.columns) {
  assert.equal(col.classList.contains('is-active'), false);
  assert.equal(col.getAttribute('aria-pressed'), 'false');
}

// 2. Click overdue -> highlights overdue & updates title; click overdue again -> back to normal default!
dom.columns[0].onclick();
assert.equal(dom.root._activeGroup, 'overdue');
assert.equal(selectedLog.at(-1), 'overdue');
assert.equal(dom.series.classList.contains('has-selection'), true);
assert.equal(dom.columns[0].classList.contains('is-active'), true);
assert.equal(dom.columns[0].getAttribute('aria-pressed'), 'true');
assert.equal(dom.views[0].querySelector('h2').textContent, 'Kolektibilitas — Lewat jatuh tempo');

dom.columns[0].onclick();
assert.equal(dom.root._activeGroup, null);
assert.equal(selectedLog.at(-1), '');
assert.equal(dom.series.classList.contains('has-selection'), false);
assert.equal(dom.columns[0].classList.contains('is-active'), false);
assert.equal(dom.views[0].querySelector('h2').textContent, 'Kolektibilitas kontrak yang sudah lewat jatuh tempo');

// 3. Click across next30..later and toggle active off
for (let i = 1; i < dom.columns.length; i++) {
  dom.columns[i].onclick();
  const activeKey = dom.columns[i].dataset.group;
  assert.equal(dom.root._activeGroup, activeKey);
  assert.equal(selectedLog.at(-1), activeKey);
  assert.equal(dom.views[i].hidden, false);
  for (let j = 0; j < dom.columns.length; j++) {
    assert.equal(dom.columns[j].classList.contains('is-active'), j === i);
    assert.equal(dom.columns[j].getAttribute('aria-pressed'), j === i ? 'true' : 'false');
    assert.equal(dom.views[j].hidden, j !== i);
  }
}
dom.columns[4].onclick(); // toggle later off -> default null
assert.equal(dom.root._activeGroup, null);
assert.equal(dom.views[0].hidden, false);

// 4. Keyboard Enter & Space toggle
let prevented = 0;
dom.columns[2].onkeydown({ key: 'Enter', preventDefault() { prevented += 1; } });
assert.equal(prevented, 1);
assert.equal(dom.root._activeGroup, 'next60');
dom.columns[2].onkeydown({ key: ' ', preventDefault() { prevented += 1; } });
assert.equal(prevented, 2);
assert.equal(dom.root._activeGroup, null);

// 5. Filter change preserves selected group when present, falls back to null when absent
dom.columns[3].onclick(); // 'next90'
mountCharts({
  parentElement: dom.parentElement,
  data: { html: '<v2-still-has-next90>', scope: '1|2|None', reset: 0, defaultGroup: null, initialGroup: null, syncToken: 0, syncGroup: null },
  setTriggerValue: () => {},
});
assert.equal(dom.root._activeGroup, 'next90');

const fallbackResult = activateGroup(dom.root, 'due');
assert.equal(fallbackResult, null);
assert.equal(dom.series.classList.contains('has-selection'), false);
assert.equal(dom.views[0].hidden, false);

// 6. Sync token from dropdown & reset token from Reset filter
mountCharts({
  parentElement: dom.parentElement,
  data: { html: '<v2-still-has-next90>', scope: '1|2|None', reset: 0, defaultGroup: null, initialGroup: null, syncToken: 1, syncGroup: 'later' },
  setTriggerValue: () => {},
});
assert.equal(dom.root._activeGroup, 'later');

mountCharts({
  parentElement: dom.parentElement,
  data: { html: '<v2-still-has-next90>', scope: '1|2|None', reset: 1, defaultGroup: null, initialGroup: null, syncToken: 1, syncGroup: 'later' },
  setTriggerValue: () => {},
});
assert.equal(dom.root._activeGroup, null);
assert.equal(dom.series.classList.contains('has-selection'), false);

bindMaturityCharts(null);
console.log('MATURITY_CHARTS_JS_PASS');

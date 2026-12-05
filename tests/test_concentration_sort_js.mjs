import assert from 'node:assert/strict';
import { bindConcentrationTable, sortConcentrationTable } from '../assets/js/concentration_sort.js';

function makeTh(col, active, dir = 'desc') {
  const classes = new Set(active ? ['ca-sortable', 'ca-col-sorted'] : ['ca-sortable']);
  const attrs = { 'aria-sort': active ? (dir === 'asc' ? 'ascending' : 'descending') : 'none' };
  const arrow = { textContent: active ? (dir === 'asc' ? '↑' : '↓') : '↕' };
  return {
    dataset: { sortCol: col },
    classList: {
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
    querySelector(sel) { return sel === '.ca-sort-arrow' ? arrow : null; },
  };
}

function makeRow({ group, outNull, outCents, arrNull, arrCents, labelKey }) {
  return {
    dataset: { group, outNull, outCents, arrNull, arrCents, labelKey },
  };
}

function makeTableDom() {
  const rows = [
    makeRow({ group: '2', outNull: '0', outCents: '25000', arrNull: '0', arrCents: '3000', labelKey: 'sektor b' }),
    makeRow({ group: '1', outNull: '0', outCents: '75000', arrNull: '0', arrCents: '1500', labelKey: 'sektor a' }),
    makeRow({ group: '3', outNull: '0', outCents: '50000', arrNull: '1', arrCents: '', labelKey: 'sektor c' }),
  ];
  const tbody = {
    children: rows,
    querySelectorAll(sel) { return sel === 'tr.ca-row' ? [...this.children] : []; },
    appendChild(row) {
      const idx = this.children.indexOf(row);
      if (idx !== -1) this.children.splice(idx, 1);
      this.children.push(row);
    },
  };
  const headers = [makeTh('outstanding', false), makeTh('arrears', true, 'desc')];
  const section = {
    dataset: { sortMetric: 'arrears', sortDir: 'desc' },
    querySelector(sel) { return sel === 'tbody' ? tbody : null; },
    querySelectorAll(sel) {
      return sel === 'thead th.ca-sortable[data-sort-col]' ? headers : [];
    },
  };
  return { section, tbody, headers };
}

const { section, tbody, headers } = makeTableDom();
bindConcentrationTable(section);

// Default: 2, 1, 3
assert.deepEqual(tbody.children.map(r => r.dataset.group), ['2', '1', '3']);

// 1. Click inactive 'Sisa pokok' -> descending ('1', '3', '2')
headers[0].onclick();
assert.equal(section.dataset.sortMetric, 'outstanding');
assert.equal(section.dataset.sortDir, 'desc');
assert.deepEqual(tbody.children.map(r => r.dataset.group), ['1', '3', '2']);
assert.equal(headers[0].getAttribute('aria-sort'), 'descending');
assert.equal(headers[0].classList.contains('ca-col-sorted'), true);
assert.equal(headers[0].querySelector('.ca-sort-arrow').textContent, '↓');
assert.equal(headers[1].getAttribute('aria-sort'), 'none');
assert.equal(headers[1].querySelector('.ca-sort-arrow').textContent, '↕');

// 2. Click 'Sisa pokok' again -> ascending ('2', '3', '1')
headers[0].onclick();
assert.equal(section.dataset.sortMetric, 'outstanding');
assert.equal(section.dataset.sortDir, 'asc');
assert.deepEqual(tbody.children.map(r => r.dataset.group), ['2', '3', '1']);
assert.equal(headers[0].getAttribute('aria-sort'), 'ascending');
assert.equal(headers[0].querySelector('.ca-sort-arrow').textContent, '↑');

// 3. Click 'Tunggakan pokok' -> resets to descending ('2', '1', '3'), with null '3' last
headers[1].onclick();
assert.equal(section.dataset.sortMetric, 'arrears');
assert.equal(section.dataset.sortDir, 'desc');
assert.deepEqual(tbody.children.map(r => r.dataset.group), ['2', '1', '3']);

// 4. Keyboard Enter & Space toggle on 'Tunggakan pokok' -> ascending ('1', '2', '3'), null '3' STILL last!
let prevented = 0;
headers[1].onkeydown({ key: 'Enter', preventDefault() { prevented += 1; } });
assert.equal(prevented, 1);
assert.equal(section.dataset.sortDir, 'asc');
assert.deepEqual(tbody.children.map(r => r.dataset.group), ['1', '2', '3']);

headers[1].onkeydown({ key: ' ', preventDefault() { prevented += 1; } });
assert.equal(prevented, 2);
assert.equal(section.dataset.sortDir, 'desc');
assert.deepEqual(tbody.children.map(r => r.dataset.group), ['2', '1', '3']);

assert.equal(sortConcentrationTable(null, 'arrears', 'desc'), false);
console.log('CONCENTRATION_SORT_JS_PASS');

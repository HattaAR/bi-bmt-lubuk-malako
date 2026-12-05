// Referensi desain UI: instant client-side table header sorting for Konsentrasi Portofolio.
function compareBigIntDesc(a, b) {
  if (a === b) return 0;
  return a > b ? -1 : 1;
}

function compareTextAsc(a, b) {
  if (a === b) return 0;
  return a < b ? -1 : 1;
}

function headerTitle(label, active, direction) {
  if (!active) {
    return `Klik untuk mengurutkan menurut ${label.toLowerCase()} dari terbesar ke terkecil.`;
  }
  const dirText = direction === 'asc' ? 'terkecil ke terbesar' : 'terbesar ke terkecil';
  return `Diurutkan menurut ${label.toLowerCase()} (${dirText}). Klik lagi untuk membalik urutan.`;
}

export function sortConcentrationTable(section, metric, direction) {
  if (!section) return false;
  if (metric !== 'arrears' && metric !== 'outstanding') return false;
  const dir = direction === 'asc' ? 'asc' : 'desc';

  const tbody = section.querySelector('tbody');
  if (!tbody) return false;
  const rows = [...tbody.querySelectorAll('tr.ca-row')];
  const primaryNull = metric === 'arrears' ? 'arrNull' : 'outNull';
  const primaryCents = metric === 'arrears' ? 'arrCents' : 'outCents';
  const secondaryNull = metric === 'arrears' ? 'outNull' : 'arrNull';
  const secondaryCents = metric === 'arrears' ? 'outCents' : 'arrCents';
  const sign = dir === 'asc' ? -1 : 1;

  rows.sort((rowA, rowB) => {
    const pNullA = rowA.dataset[primaryNull] === '1' ? 1 : 0;
    const pNullB = rowB.dataset[primaryNull] === '1' ? 1 : 0;
    if (pNullA !== pNullB) return pNullA - pNullB;
    if (!pNullA) {
      const pCmp = compareBigIntDesc(
        BigInt(rowA.dataset[primaryCents] || '0'),
        BigInt(rowB.dataset[primaryCents] || '0'),
      );
      if (pCmp !== 0) return sign * pCmp;
    }

    const sNullA = rowA.dataset[secondaryNull] === '1' ? 1 : 0;
    const sNullB = rowB.dataset[secondaryNull] === '1' ? 1 : 0;
    if (sNullA !== sNullB) return sNullA - sNullB;
    if (!sNullA) {
      const sCmp = compareBigIntDesc(
        BigInt(rowA.dataset[secondaryCents] || '0'),
        BigInt(rowB.dataset[secondaryCents] || '0'),
      );
      if (sCmp !== 0) return sCmp;
    }

    const labelCmp = compareTextAsc(rowA.dataset.labelKey || '', rowB.dataset.labelKey || '');
    if (labelCmp !== 0) return labelCmp;
    return compareTextAsc(rowA.dataset.group || '', rowB.dataset.group || '');
  });

  for (const row of rows) {
    tbody.appendChild(row);
  }

  section.dataset.sortMetric = metric;
  section.dataset.sortDir = dir;

  for (const th of section.querySelectorAll('thead th.ca-sortable[data-sort-col]')) {
    const col = th.dataset.sortCol;
    const active = col === metric;
    const label = col === 'outstanding' ? 'Sisa pokok' : 'Tunggakan pokok';
    th.classList.toggle('ca-col-sorted', active);
    th.setAttribute('aria-sort', active ? (dir === 'asc' ? 'ascending' : 'descending') : 'none');
    th.setAttribute('title', headerTitle(label, active, dir));
    const arrow = th.querySelector('.ca-sort-arrow');
    if (arrow) {
      arrow.textContent = active ? (dir === 'asc' ? '↑' : '↓') : '↕';
    }
  }
  return true;
}

export function bindConcentrationTable(section) {
  if (!section) return;
  for (const th of section.querySelectorAll('thead th.ca-sortable[data-sort-col]')) {
    const triggerSort = () => {
      const col = th.dataset.sortCol;
      const currentMetric = section.dataset.sortMetric || 'arrears';
      const currentDir = section.dataset.sortDir || 'desc';
      const nextDir = currentMetric === col && currentDir === 'desc' ? 'asc' : 'desc';
      sortConcentrationTable(section, col, nextDir);
    };
    th.onclick = triggerSort;
    th.onkeydown = event => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        triggerSort();
      }
    };
  }
}

export default function ({ data }) {
  const bind = () => {
    const selector = data?.dimension
      ? `.st-key-concentration_analysis .ca-ranking[data-dimension="${data.dimension}"]`
      : '.st-key-concentration_analysis .ca-ranking';
    for (const section of document.querySelectorAll(selector)) {
      bindConcentrationTable(section);
    }
  };
  bind();
  if (typeof requestAnimationFrame === 'function') requestAnimationFrame(bind);
}

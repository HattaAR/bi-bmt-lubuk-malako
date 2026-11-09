// Referensi desain UI: the official CCv2 trigger opens a guarded, read-only detail.
export default function ({ parentElement, data, setTriggerValue }) {
  const root = parentElement.querySelector('.pm-table-mount');
  // Keep the actual DOM, focus and horizontal scroll on unchanged reruns (e.g.
  // closing a detail). New data replaces the table atomically, never old rows
  // under new filter labels. This is local to this component/session, not cache.
  if(root._monitorHTML!==data.html){
    root.innerHTML = data.html; // HTML is constructed and escaped by Python.
    root._monitorHTML=data.html;
  }
  root.querySelectorAll('button[data-detail]').forEach(button => {
    button.onclick = () => setTriggerValue('open', button.dataset.detail);
  });
}

// Profile filters use native buttons inside the component.
export default function ({ parentElement, data, setTriggerValue }) {
  const root = parentElement.querySelector('.pm-seg-mount');
  if (!root || !data) return;
  if (root._segHTML !== data.html) {
    const focused = root.contains(document.activeElement) ? document.activeElement.dataset.segment : null;
    root.innerHTML = data.html;
    root._segHTML = data.html;
    if (focused) {
      [...root.querySelectorAll('button[data-segment]')]
        .find(button => button.dataset.segment === focused)?.focus({ preventScroll: true });
    }
  }
  root.querySelectorAll('button[data-segment]').forEach(button => {
    button.onclick = () => {
      const pressed = button.getAttribute('aria-pressed') === 'true';
      setTriggerValue('select', pressed ? 'all' : button.dataset.segment);
    };
  });
}

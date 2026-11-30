/* Public-page editing: modal fragments come from the authenticated admin blueprint. */
(() => {
  const host = document.querySelector('[data-admin-modal-host]');
  if (!host) return;
  let returnFocus = null;

  function closeModal() {
    host.innerHTML = '';
    host.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('modal-open');
    if (returnFocus?.isConnected) returnFocus.focus();
    returnFocus = null;
  }

  function show(markup, opener) {
    returnFocus = opener || document.activeElement;
    host.innerHTML = markup;
    host.setAttribute('aria-hidden', 'false');
    document.body.classList.add('modal-open');
    const dialog = host.querySelector('[data-modal-dialog]');
    const requested = dialog?.dataset.focusField;
    const focusTarget = requested && dialog.querySelector(`[data-field-name="${CSS.escape(requested)}"] input, [data-field-name="${CSS.escape(requested)}"] select, [data-field-name="${CSS.escape(requested)}"] textarea`);
    (focusTarget || dialog?.querySelector('[data-modal-close], input, select, textarea, button'))?.focus();
  }

  async function open(url, opener) {
    try {
      const response = await fetch(url, { headers: { 'X-Requested-With': 'XMLHttpRequest' } });
      if (!response.ok) throw new Error('No se pudo cargar el formulario.');
      show(await response.text(), opener);
    } catch (error) {
      window.alert(error.message);
    }
  }

  document.addEventListener('click', async (event) => {
    const opener = event.target.closest('[data-modal-url]');
    if (opener) { event.preventDefault(); await open(opener.dataset.modalUrl, opener); return; }
    if (event.target.closest('[data-modal-close]') || event.target.matches('[data-modal-backdrop]')) closeModal();
  });

  host.addEventListener('submit', async (event) => {
    const form = event.target.closest('[data-modal-form]');
    if (!form) return;
    event.preventDefault();
    const submit = form.querySelector('[type="submit"]');
    if (submit) submit.disabled = true;
    try {
      const response = await fetch(form.action, {
        method: 'POST', body: new FormData(form),
        headers: { 'X-Requested-With': 'XMLHttpRequest' }
      });
      const contentType = response.headers.get('content-type') || '';
      if (response.status === 422 || response.status === 409) {
        show(await response.text(), returnFocus);
        return;
      }
      if (!response.ok || !contentType.includes('application/json')) throw new Error('No se pudo guardar. Actualizá la página e intentá de nuevo.');
      window.location.reload();
    } catch (error) {
      const box = host.querySelector('[data-modal-dialog] .modal-content');
      if (box) {
        const notice = document.createElement('p');
        notice.className = 'modal-error';
        notice.setAttribute('role', 'alert');
        notice.textContent = error.message;
        box.prepend(notice);
      }
      if (submit) submit.disabled = false;
    }
  });

  document.addEventListener('keydown', (event) => {
    const dialog = host.querySelector('[data-modal-dialog]');
    if (!dialog) return;
    if (event.key === 'Escape') { event.preventDefault(); closeModal(); return; }
    if (event.key !== 'Tab') return;
    const items = [...dialog.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])')];
    if (!items.length) { event.preventDefault(); dialog.focus(); return; }
    if (event.shiftKey && document.activeElement === items[0]) { event.preventDefault(); items.at(-1).focus(); }
    else if (!event.shiftKey && document.activeElement === items.at(-1)) { event.preventDefault(); items[0].focus(); }
  });
})();

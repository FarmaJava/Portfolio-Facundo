/* Toggle the responsive admin sidebar and close it after navigation. */
document.addEventListener('DOMContentLoaded', () => {
  const sidebar = document.querySelector('#admin-sidebar');
  const toggle = document.querySelector('.sidebar-toggle');
  if (!sidebar || !toggle) return;
  const overlay = document.createElement('button');
  overlay.type = 'button';
  overlay.className = 'sidebar-overlay';
  overlay.setAttribute('aria-label', 'Cerrar navegación');
  document.body.appendChild(overlay);
  const setOpen = (open) => {
    sidebar.classList.toggle('is-open', open);
    overlay.classList.toggle('is-visible', open);
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', open ? 'Cerrar navegación' : 'Abrir navegación');
  };
  toggle.addEventListener('click', () => setOpen(toggle.getAttribute('aria-expanded') !== 'true'));
  overlay.addEventListener('click', () => setOpen(false));
  sidebar.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => setOpen(false)));
  window.addEventListener('resize', () => { if (window.innerWidth > 767) setOpen(false); });
});

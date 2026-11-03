(() => {
    const sidebar = document.getElementById('adminSidebar');
    const toggle = document.getElementById('adminMenuToggle');
    const close = document.getElementById('adminMenuClose');
    const overlay = document.getElementById('adminMenuOverlay');
    const main = document.querySelector('.main-content');
    const mobile = window.matchMedia('(max-width: 1024px)');
    if (!sidebar || !toggle) return;

    function setOpen(open, restoreFocus = true) {
        open = open && mobile.matches;
        document.body.classList.toggle('admin-menu-open', open);
        toggle.setAttribute('aria-expanded', String(open));
        sidebar.inert = mobile.matches && !open;
        main.inert = open;
        if (open) close.focus({preventScroll: true});
        else if (restoreFocus && mobile.matches) toggle.focus({preventScroll: true});
    }
    toggle.addEventListener('click', () => setOpen(true));
    close.addEventListener('click', () => setOpen(false));
    overlay.addEventListener('click', () => setOpen(false));
    sidebar.addEventListener('click', event => {
        if (event.target.closest('a')) setOpen(false, false);
    });
    document.addEventListener('keydown', event => {
        if (!document.body.classList.contains('admin-menu-open')) return;
        if (event.key === 'Escape') setOpen(false);
        if (event.key !== 'Tab') return;
        const controls = Array.from(sidebar.querySelectorAll('a[href], button:not([disabled])'));
        const first = controls[0];
        const last = controls[controls.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    });
    mobile.addEventListener('change', () => setOpen(false, false));
    setOpen(false, false);
})();

document.addEventListener('DOMContentLoaded', () => {
    const open = document.getElementById('storyFocusOpen');
    const close = document.getElementById('storyFocusClose');
    const end = document.getElementById('storyFocusEnd');
    const content = document.getElementById('storyReadingBody');
    if (!open || !close || !end || !content) return;
    const mobile = window.matchMedia('(max-width: 768px)');
    let active = false;

    const visibleText = () => Array.from(content.querySelectorAll('.story-text'))
        .find(element => element.getClientRects().length > 0);
    const readingTop = () => active ? 76 : Math.max(16,
        (document.querySelector('.navbar')?.getBoundingClientRect().bottom || 0) + 16);

    // Anchor to the paragraph being read, not a page offset that changes with layout.
    function capturePosition() {
        const text = visibleText();
        const blocks = Array.from(text?.querySelectorAll('p, h2, h3, h4, li, blockquote') || [])
            .filter(element => element.getBoundingClientRect().height > 0);
        const top = readingTop();
        const anchor = blocks.find(element => element.getBoundingClientRect().bottom > top) || blocks.at(-1) || text;
        if (!anchor) return null;
        const rect = anchor.getBoundingClientRect();
        return {anchor, fraction: Math.max(0, Math.min(1, (top - rect.top) / Math.max(1, rect.height)))};
    }

    function restorePosition(position, atEnd = false) {
        if (atEnd) {
            const text = visibleText();
            if (text) window.scrollTo({top: window.scrollY + text.getBoundingClientRect().bottom - window.innerHeight + 32, behavior: 'instant'});
        } else if (position) {
            const rect = position.anchor.getBoundingClientRect();
            window.scrollTo({top: window.scrollY + rect.top + rect.height * position.fraction - readingTop(), behavior: 'instant'});
        }
    }

    function exit(atEnd = false) {
        if (!active) return;
        const position = capturePosition();
        active = false;
        document.body.classList.remove('story-focus-mode');
        close.hidden = true;
        end.hidden = true;
        open.setAttribute('aria-expanded', 'false');
        content.focus({preventScroll: true});
        restorePosition(position, atEnd);
    }

    open.addEventListener('click', () => {
        if (!mobile.matches || active) return;
        const position = capturePosition();
        active = true;
        document.body.classList.add('story-focus-mode');
        close.hidden = false;
        end.hidden = false;
        open.setAttribute('aria-expanded', 'true');
        close.focus({preventScroll: true});
        restorePosition(position);
    });
    close.addEventListener('click', () => exit());
    end.addEventListener('click', () => exit(true));
    document.addEventListener('keydown', event => {
        if (active && event.key === 'Escape') {
            event.preventDefault();
            event.stopImmediatePropagation();
            exit();
        }
    }, true);
    mobile.addEventListener('change', () => { if (!mobile.matches) exit(); });
});

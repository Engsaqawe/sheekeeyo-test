document.addEventListener('DOMContentLoaded', () => {
    const mobile = window.matchMedia('(max-width: 768px)');
    const collections = document.getElementById('mobileHeaderCollections');
    const actions = document.querySelector('.nav-actions');
    const favorites = document.getElementById('viewFavoritesBtn');
    const saved = document.getElementById('viewSavedBtn');
    const account = document.getElementById('headerReaderAccount');

    function placeCollections() {
        if (!collections || !actions || !favorites || !saved) return;
        if (mobile.matches) {
            collections.append(...(account ? [account, favorites, saved] : [favorites, saved]));
        } else {
            actions.prepend(...(account ? [favorites, saved, account] : [favorites, saved]));
        }
    }
    placeCollections();
    mobile.addEventListener('change', placeCollections);

    const content = document.getElementById('storyReadingBody');
    if (!content || !mobile.matches || window.location.hash) return;
    let readerMoved = false;
    ['touchstart', 'wheel', 'keydown', 'pointerdown'].forEach(type => {
        window.addEventListener(type, () => { readerMoved = true; }, {passive: true, once: true});
    });

    function startAtStory() {
        if (readerMoved || !mobile.matches || document.body.classList.contains('story-focus-mode')) return;
        document.body.classList.add('mobile-story-arrival');
        const text = Array.from(content.querySelectorAll('.story-text'))
            .find(element => element.getClientRects().length > 0);
        if (!text) return;
        const headerBottom = document.querySelector('.navbar')?.getBoundingClientRect().bottom || 0;
        const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        window.scrollTo({top: window.scrollY + text.getBoundingClientRect().top - headerBottom - 16, behavior: reducedMotion ? 'instant' : 'smooth'});
    }
    // The thumbnail has a fixed-height container, so reading need not wait for images.
    requestAnimationFrame(() => requestAnimationFrame(startAtStory));
});

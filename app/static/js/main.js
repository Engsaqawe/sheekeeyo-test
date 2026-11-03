// ---------- THEME SWITCHER ----------
if (window.frameElement?.classList.contains('story-reader-frame')) document.body.classList.add('story-embedded');
const searchExamples = {
    som: ['Sheeko jacayl...', 'Sheeko waxbarasho...', 'Sheeko diini...', 'Sheeko xikmad...'],
    eng: ['Love story...', 'Education story...', 'Religion story...', 'Wisdom story...']
};
let searchExampleIndex = 0;
function updateSearchPlaceholder(animate = false) {
    const language = document.getElementById('languageSelect')?.value || 'som';
    document.querySelectorAll('.rotating-search').forEach(input => {
        const example = searchExamples[language][searchExampleIndex % 4];
        input.placeholder = example;
        const overlay = input.parentElement.querySelector('.search-placeholder');
        if (!overlay) return;
        input.classList.add('has-sliding-placeholder');
        overlay.hidden = Boolean(input.value);
        overlay.getAnimations({subtree: true}).forEach(animation => animation.cancel());
        const previous = overlay.lastElementChild?.textContent;
        const next = document.createElement('span');
        next.textContent = example;
        if (!animate || overlay.hidden || !previous || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
            overlay.replaceChildren(next);
            return;
        }
        const current = document.createElement('span');
        current.textContent = previous;
        overlay.replaceChildren(current, next);
        current.animate([{transform: 'translateY(0)', opacity: 1}, {transform: 'translateY(100%)', opacity: 0}], {duration: 400, easing: 'ease-in-out'});
        const slide = next.animate([{transform: 'translateY(-100%)', opacity: 0}, {transform: 'translateY(0)', opacity: 1}], {duration: 400, easing: 'ease-in-out'});
        slide.finished.then(() => overlay.replaceChildren(next)).catch(() => {});
    });
}
setInterval(() => {
    if (document.hidden || document.body.classList.contains('reader-open')) return;
    searchExampleIndex++;
    updateSearchPlaceholder(true);
}, 3000);
document.querySelectorAll('.rotating-search').forEach(input => {
    input.addEventListener('input', () => updateSearchPlaceholder());
});
document.querySelectorAll('.password-visibility').forEach(button => {
    button.addEventListener('click', () => {
        const input = document.getElementById(button.getAttribute('aria-controls'));
        const visible = input.type === 'password';
        input.type = visible ? 'text' : 'password';
        button.setAttribute('aria-pressed', String(visible));
        button.setAttribute('aria-label', visible ? 'Hide password' : 'Show password');
        button.title = visible ? 'Hide password' : 'Show password';
        button.querySelector('i').className = visible ? 'fas fa-eye-slash' : 'fas fa-eye';
    });
});

function setTheme(theme) {
    document.body.classList.remove('dark-mode', 'dark-blue-mode');
    
    if (theme === 'dark') {
        document.body.classList.add('dark-mode');
    } else if (theme === 'dark-blue') {
        document.body.classList.add('dark-blue-mode');
    }
    
    // update active state of buttons
    document.querySelectorAll('.theme-btn').forEach(btn => {
        btn.setAttribute('aria-pressed', String(btn.dataset.theme === theme));
        if (btn.dataset.theme === theme) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });

    localStorage.setItem('preferredTheme', theme);
}

// attach event listeners
document.querySelectorAll('.theme-btn').forEach(btn => {
    btn.addEventListener('click', function() {
        setTheme(this.dataset.theme);
        setThemeOptionsOpen(false);
    });
});

const themeControl = document.getElementById('floatingThemeControl');
const themeToggle = document.getElementById('floatingThemeBtn');
const themeOptions = document.getElementById('floatingThemeOptions');
function setThemeOptionsOpen(open) {
    if (!themeToggle || !themeOptions) return;
    themeToggle.setAttribute('aria-expanded', String(open));
    themeOptions.hidden = !open;
}
themeControl?.addEventListener('pointerenter', event => {
    if (event.pointerType === 'mouse') setThemeOptionsOpen(true);
});
themeControl?.addEventListener('pointerleave', () => {
    if (!themeControl.contains(document.activeElement)) setThemeOptionsOpen(false);
});
themeToggle?.addEventListener('click', () => setThemeOptionsOpen(true));
themeControl?.addEventListener('focusout', event => {
    if (!themeControl.contains(event.relatedTarget)) setThemeOptionsOpen(false);
});
document.addEventListener('pointerdown', event => {
    if (themeControl && !themeControl.contains(event.target)) setThemeOptionsOpen(false);
});

const mainSearch = document.querySelector('.hero .search-container');
const headerSearch = document.getElementById('headerSearch');
const headerSearchToggle = document.getElementById('headerSearchToggle');
const headerSearchForm = document.getElementById('headerSearchForm');
const headerSearchInput = document.getElementById('headerSearchInput');
function closeHeaderSearch() {
    if (!headerSearchForm) return;
    headerSearchForm.hidden = true;
    document.querySelector('.navbar').classList.remove('search-open');
    headerSearchToggle.setAttribute('aria-expanded', 'false');
    const collections = document.getElementById('mobileHeaderCollections');
    if (collections) collections.inert = false;
}
function updateHeaderSearch() {
    if (!headerSearch) return;
    const headerBottom = document.querySelector('.navbar').getBoundingClientRect().bottom;
    const mainHidden = !mainSearch || mainSearch.getBoundingClientRect().bottom <= headerBottom;
    if (headerSearch.hidden !== !mainHidden) headerSearch.hidden = !mainHidden;
    if (!mainHidden && headerSearchForm && !headerSearchForm.hidden) closeHeaderSearch();
}
headerSearchToggle?.addEventListener('click', () => {
    const open = headerSearchForm.hidden;
    headerSearchForm.hidden = !open;
    document.querySelector('.navbar').classList.toggle('search-open', open);
    headerSearchToggle.setAttribute('aria-expanded', String(open));
    const collections = document.getElementById('mobileHeaderCollections');
    if (collections) collections.inert = open;
    if (open) {
        headerSearchInput.value = mainSearch?.querySelector('input')?.value || headerSearchInput.value;
        updateSearchPlaceholder();
        headerSearchInput.focus({ preventScroll: true });
    }
});
document.addEventListener('pointerdown', event => {
    if (headerSearch && !headerSearch.contains(event.target)) closeHeaderSearch();
});
document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    if (headerSearchForm && !headerSearchForm.hidden) {
        closeHeaderSearch();
        headerSearchToggle.focus({preventScroll: true});
    }
    if (themeOptions && !themeOptions.hidden) {
        setThemeOptionsOpen(false);
        themeToggle.focus();
    }
});

// ---------- AOS INITIALIZATION ----------
if (typeof AOS !== 'undefined') AOS.init({
    duration: 800,
    once: true,
    offset: 120,
    easing: 'ease-in-out',
    disable: () => window.matchMedia('(max-width: 768px), (prefers-reduced-motion: reduce)').matches || document.body.classList.contains('story-embedded')
});

// ---------- GLOBAL LANGUAGE TOGGLE (enhanced) ----------
function updateFloatingLangCode(lang) {
    const code = document.getElementById('floatingLangCode');
    if (code) code.textContent = lang === 'eng' ? 'EN' : 'SO';
}

function setLanguage(lang) {
    lang = lang === 'eng' ? 'eng' : 'som';
    const isEng = lang === 'eng';
    const languageSelect = document.getElementById('languageSelect');
    if (languageSelect) languageSelect.value = lang;
    document.documentElement.lang = isEng ? 'en' : 'so';

    // update label active states
    const labelSom = document.getElementById('label-som');
    const labelEng = document.getElementById('label-eng');
    if (labelSom && labelEng) {
        labelSom.classList.toggle('active', !isEng);
        labelEng.classList.toggle('active', isEng);
    }

    // show/hide content
    const somaliElements = document.querySelectorAll('.lang-som');
    const englishElements = document.querySelectorAll('.lang-eng');

    if (lang === 'som') {
        somaliElements.forEach(el => el.style.display = '');
        englishElements.forEach(el => el.style.display = 'none');
    } else {
        somaliElements.forEach(el => el.style.display = 'none');
        englishElements.forEach(el => el.style.display = '');
    }

    localStorage.setItem('preferredLang', lang);
    updateFloatingLangCode(lang);
    updateSearchPlaceholder();
}

// attach event listener to the new switch
document.getElementById('languageSelect')?.addEventListener('change', function() {
    setLanguage(this.value);
});

document.getElementById('floatingLanguageBtn')?.addEventListener('click', function() {
    const activeLang = document.getElementById('languageSelect')?.value || 'som';
    setLanguage(activeLang === 'som' ? 'eng' : 'som');
});

const progressCircles = document.querySelectorAll('.floating-tools .scroll-progress-value');
const progressCircumference = 2 * Math.PI * 23;
progressCircles.forEach(circle => { circle.style.strokeDasharray = progressCircumference; });
let previousProgressOffset;
function updateScrollProgress() {
    const maxScroll = document.documentElement.scrollHeight - window.innerHeight;
    const progress = maxScroll > 0 ? Math.min(window.scrollY / maxScroll, 1) : 0;
    const offset = (progressCircumference * (1 - progress)).toFixed(2);
    if (offset === previousProgressOffset) return;
    previousProgressOffset = offset;
    progressCircles.forEach(circle => {
        circle.style.strokeDashoffset = offset;
    });
}

let scrollFrame = null;
function scheduleScrollUpdate() {
    if (scrollFrame !== null) return;
    scrollFrame = requestAnimationFrame(() => {
        scrollFrame = null;
        updateScrollProgress();
        updateHeaderSearch();
    });
}
window.addEventListener('scroll', scheduleScrollUpdate, { passive: true });
window.addEventListener('resize', scheduleScrollUpdate);
document.addEventListener('DOMContentLoaded', scheduleScrollUpdate);

// story page specific toggle button
const storyToggleBtn = document.getElementById('storyLangToggle');
if (storyToggleBtn) {
    storyToggleBtn.addEventListener('click', function() {
        const activeLang = document.getElementById('languageSelect')?.value;
        const newLang = activeLang === 'som' ? 'eng' : 'som';
        setLanguage(newLang);
    });
}

// initial language
document.addEventListener('DOMContentLoaded', function() {
    const savedLang = localStorage.getItem('preferredLang') || 'som';
    setLanguage(savedLang);
    
    const savedTheme = localStorage.getItem('preferredTheme') || 'dark';
    setTheme(savedTheme);
});

// ---------- RANDOM STORY BUTTON ----------
const randomBtn = document.getElementById('randomStoryBtn');
if (randomBtn) {
    randomBtn.addEventListener('click', async function(e) {
        e.preventDefault();
        if (this.disabled) return;
        window.setReaderBusy(this, true);
        try {
            const response = await fetch('/random-story');
            if (!response.ok) throw new Error('Random story unavailable');
            const data = await response.json();
            if (!data.url) throw new Error('Random story unavailable');
            window.location.href = data.url;
        } catch (error) {
            showToast(window.readerMessage('D02'), 'error');
        } finally {
            window.setReaderBusy(this, false);
        }
    });
}

// ---------- SMOOTH SCROLL FOR ANCHOR LINKS ----------
document.querySelectorAll('.smooth-scroll').forEach(anchor => {
    anchor.addEventListener('click', function(e) {
        e.preventDefault();
        const targetId = this.getAttribute('href');
        if (targetId === '#') return;
        const target = document.querySelector(targetId);
        if (target) {
            target.scrollIntoView({ behavior: 'smooth' });
        }
    });
});

// ---------- INTERACTIVE FEATURES (Favorites, Save, Download) ----------
document.addEventListener('DOMContentLoaded', function() {
    initSocialInteractions();
});

function initSocialInteractions() {
    function readCollection(key) {
        try {
            const ids = JSON.parse(localStorage.getItem(key) || '[]');
            return Array.isArray(ids) ? [...new Set(ids.map(String).filter(id => /^[1-9]\d*$/.test(id)))] : [];
        } catch (error) {
            return [];
        }
    }
    let favorites = readCollection('sheekeeye_favorites');
    let savedStories = readCollection('sheekeeye_saved');
    let collectionRequest = 0;
    window.addEventListener('storage', event => {
        if (!['sheekeeye_favorites', 'sheekeeye_saved'].includes(event.key)) return;
        favorites = readCollection('sheekeeye_favorites');
        savedStories = readCollection('sheekeeye_saved');
        updateSocialUI();
    });

    function updateSocialUI(refreshPanel = true) {
        // Update Favorites
        document.querySelectorAll('.fav-btn').forEach(btn => {
            const id = btn.dataset.id;
            if (favorites.includes(id)) {
                btn.classList.add('active');
                btn.querySelector('i').className = 'fas fa-heart';
            } else {
                btn.classList.remove('active');
                btn.querySelector('i').className = 'far fa-heart';
            }
        });

        // Update Saved
        document.querySelectorAll('.save-btn').forEach(btn => {
            const id = btn.dataset.id;
            if (savedStories.includes(id)) {
                btn.classList.add('active');
                btn.querySelector('i').className = 'fas fa-bookmark';
            } else {
                btn.classList.remove('active');
                btn.querySelector('i').className = 'far fa-bookmark';
            }
        });

        // Update Navbar Counts
        const favBadge = document.getElementById('favCount');
        const saveBadge = document.getElementById('saveCount');
        if (favBadge) favBadge.innerText = favorites.length;
        if (saveBadge) saveBadge.innerText = savedStories.length;
        
        // Refresh panel if open
        if (refreshPanel && document.getElementById('sidePanel').classList.contains('open')) {
            loadCollection(currentPanelType);
        }
    }

    // Toggle Favorite
    document.addEventListener('click', function(e) {
        const btn = e.target.closest('.fav-btn');
        if (!btn) return;
        e.preventDefault();
        e.stopPropagation();
        
        const id = btn.dataset.id;
        if (!id || id === 'null') return;
        
        if (favorites.includes(id)) {
            favorites = favorites.filter(favId => favId !== id);
        } else {
            favorites.push(id);
            showToast(document.getElementById('languageSelect')?.value === 'som' ? "Waa lagu daray xulkaaga!" : 'Added to favorites!');
        }
        localStorage.setItem('sheekeeye_favorites', JSON.stringify(favorites));
        updateSocialUI();
    });

    // Toggle Save (Offline)
    document.addEventListener('click', function(e) {
        const btn = e.target.closest('.save-btn');
        if (!btn) return;
        e.preventDefault();
        e.stopPropagation();
        
        const id = btn.dataset.id;
        if (!id || id === 'null') return;
        
        if (savedStories.includes(id)) {
            savedStories = savedStories.filter(sId => sId !== id);
            showToast(document.getElementById('languageSelect')?.value === 'som' ? 'Waa laga saaray keydka.' : 'Removed from saves.', 'info');
        } else {
            savedStories.push(id);
            showToast(document.getElementById('languageSelect')?.value === 'som' ? 'Waa la keydiyay!' : 'Story saved!');
        }
        localStorage.setItem('sheekeeye_saved', JSON.stringify(savedStories));
        updateSocialUI();
    });

    // Handle Download (PDF)
    document.addEventListener('click', async function(e) {
        const btn = e.target.closest('.download-btn');
        if (!btn) return;
        e.preventDefault();
        e.stopPropagation();
        
        if (btn.disabled) return;
        window.setReaderBusy(btn, true);
        try {
            await downloadStoryAsPDF(btn.dataset.id);
        } catch (error) {
            showToast(window.readerMessage('D02'), 'error');
        } finally {
            window.setReaderBusy(btn, false);
        }
    });

    // Like/dislike directly from story cards
    document.addEventListener('click', async function(e) {
        const btn = e.target.closest('.quick-like-btn, .quick-dislike-btn');
        if (!btn) return;
        e.preventDefault();
        e.stopPropagation();
        if (btn.disabled) return;
        window.setReaderBusy(btn, true);

        const storyId = btn.dataset.id;
        const isLike = btn.classList.contains('quick-like-btn');
        const endpoint = isLike ? `/like/${storyId}` : `/dislike/${storyId}`;

        try {
            let reason = '';
            if (!isLike && !btn.classList.contains('active')) {
                reason = await window.requestDislikeReason();
                if (reason === null) return;
            }
            const response = await window.readerFetch(endpoint, {
                method: 'POST',
                body: new URLSearchParams({reason}),
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': document.querySelector('meta[name="csrf-token"]')?.content || ''
                }
            });

            if (!response) return;

            if (!response.ok) throw new Error('Could not save reaction');
            const data = await response.json();
            if (data.success) document.querySelectorAll('.story-card-meta').forEach(meta => {
                if (!meta.querySelector(`[data-id="${btn.dataset.id}"]`)) return;
                const likeButton = meta.querySelector('.quick-like-btn');
                const dislikeButton = meta.querySelector('.quick-dislike-btn');
                likeButton?.querySelector('.count')?.replaceChildren(document.createTextNode(data.likes_count));
                dislikeButton?.querySelector('.count')?.replaceChildren(document.createTextNode(data.dislikes_count));
                likeButton?.classList.toggle('active', Boolean(data.liked));
                dislikeButton?.classList.toggle('active', Boolean(data.disliked));
            });
        } catch (error) {
            const activeLang = document.getElementById('languageSelect')?.value || 'som';
            showToast(activeLang === 'som' ? 'Isku day mar kale.' : "Fadlan mar kale isku day.", 'error');
        } finally {
            window.setReaderBusy(btn, false);
        }
    });

    document.addEventListener('click', function(e) {
        const btn = e.target.closest('.story-date-btn');
        if (!btn) return;
        e.preventDefault();
        e.stopPropagation();
        const activeLang = document.getElementById('languageSelect')?.value || 'som';
        const prefix = activeLang === 'som' ? 'La daabacay' : 'Published';
        showToast(`${prefix}: ${btn.dataset.date}`, 'info');
    });

    // Side Panel Logic
    const sidePanel = document.getElementById('sidePanel');
    const overlay = document.getElementById('panelOverlay');
    let currentPanelType = 'favorites';

    window.openPanel = function(type) {
        currentPanelType = type;
        const activeLang = document.getElementById('languageSelect')?.value || 'som';
        const titleEl = document.getElementById('panelTitle');
        
        if (type === 'favorites') {
            titleEl.innerHTML = activeLang === 'som' ? "xulkaaga" : 'Your Favorites';
        } else {
            titleEl.innerHTML = activeLang === 'som' ? 'Keydkaaga' : 'Your Saved Stories';
        }
        
        loadCollection(type);
        sidePanel.classList.add('open');
        overlay.classList.add('active');
    };

    function closePanel() {
        sidePanel.classList.remove('open');
        overlay.classList.remove('active');
    }

    document.getElementById('closePanelBtn')?.addEventListener('click', closePanel);
    overlay?.addEventListener('click', closePanel);

    document.getElementById('viewFavoritesBtn')?.addEventListener('click', () => {
        closeMobileMenu();
        openPanel('favorites');
    });
    document.getElementById('viewSavedBtn')?.addEventListener('click', () => {
        closeMobileMenu();
        openPanel('saved');
    });
    
    // Mobile Menu Toggle
    const mobileMenuBtn = document.getElementById('mobileMenuBtn');
    const navRight = document.getElementById('navRight');
    
    function toggleMobileMenu() {
        navRight?.classList.toggle('active');
        const icon = mobileMenuBtn?.querySelector('i');
        if (navRight?.classList.contains('active')) {
            icon?.classList.replace('fa-bars', 'fa-times');
            closePanel(); // Close side panel if menu opens
        } else {
            icon?.classList.replace('fa-times', 'fa-bars');
        }
    }
    
    function closeMobileMenu() {
        navRight?.classList.remove('active');
        mobileMenuBtn?.querySelector('i')?.classList.replace('fa-times', 'fa-bars');
    }
    
    mobileMenuBtn?.addEventListener('click', (e) => {
        e.stopPropagation();
        toggleMobileMenu();
    });
    
    document.addEventListener('click', (e) => {
        if (navRight?.classList.contains('active') && !navRight.contains(e.target) && !mobileMenuBtn.contains(e.target)) {
            closeMobileMenu();
        }
    });

    async function loadCollection(type) {
        const requestNumber = ++collectionRequest;
        const content = document.getElementById('panelContent');
        const items = [...(type === 'favorites' ? favorites : savedStories)];
        
        if (items.length === 0) {
            content.innerHTML = `
                <div class="empty-state">
                    <i class="fas fa-layer-group"></i>
                    <p>${document.getElementById('languageSelect')?.value === 'som' ? 'Wali waxba kuma jiraan.' : 'Nothing here yet.'}</p>
                </div>
            `;
            return;
        }

        content.replaceChildren();
        const loading = document.createElement('i');
        loading.className = 'fas fa-spinner fa-spin';
        loading.setAttribute('aria-label', window.readerMessage('A12'));
        content.appendChild(loading);
        try {
            const stories = await fetchCollection(items);
            if (currentPanelType !== type || requestNumber !== collectionRequest) return;
            content.replaceChildren();
            reconcileCollection(type, items, stories);
            const activeLang = document.getElementById('languageSelect')?.value || 'som';
            stories.forEach(story => {
                const item = document.createElement('div');
                item.className = 'panel-item';
                if (story.image) {
                    const image = document.createElement('img');
                    image.src = story.image;
                    image.alt = '';
                    image.className = 'item-img';
                    item.appendChild(image);
                }
                const info = document.createElement('div');
                info.className = 'item-info';
                const title = document.createElement('p');
                title.className = 'collection-opening';
                title.textContent = activeLang === 'som' ? story.preview_som : story.preview_eng;
                const link = document.createElement('a');
                link.href = story.url;
                link.setAttribute('data-story-link', '');
                link.textContent = activeLang === 'som' ? 'Akhri' : 'Read';
                info.append(title, link);
                const remove = document.createElement('button');
                remove.className = 'remove-item-btn';
                remove.title = activeLang === 'som' ? 'Ka saar' : 'Remove';
                remove.innerHTML = '<i class="fas fa-trash-alt" aria-hidden="true"></i>';
                remove.addEventListener('click', () => removeFromCollection(type, story.id));
                item.append(info, remove);
                content.appendChild(item);
            });
            if (!stories.length) content.textContent = activeLang === 'som' ? 'Wali waxba kuma jiraan.' : 'Nothing here yet.';
        } catch (error) {
            if (requestNumber === collectionRequest) content.textContent = window.readerMessage('D02');
        }
    }

    async function fetchCollection(ids) {
        const stories = [];
        for (let offset = 0; offset < ids.length; offset += 100) {
            const response = await fetch('/api/stories?ids=' + encodeURIComponent(ids.slice(offset, offset + 100).join(',')));
            if (!response.ok) throw new Error('Could not load stories');
            stories.push(...await response.json());
        }
        const byId = new Map(stories.map(story => [String(story.id), story]));
        return ids.map(id => byId.get(id)).filter(Boolean);
    }

    function reconcileCollection(type, requested, stories) {
        const available = new Set(stories.map(story => String(story.id)));
        const current = readCollection(type === 'favorites' ? 'sheekeeye_favorites' : 'sheekeeye_saved');
        // Only discard IDs checked successfully; preserve additions made while loading.
        const valid = current.filter(id => !requested.includes(id) || available.has(id));
        if (type === 'favorites') favorites = valid;
        else savedStories = valid;
        const key = type === 'favorites' ? 'sheekeeye_favorites' : 'sheekeeye_saved';
        if (localStorage.getItem(key) !== JSON.stringify(valid)) localStorage.setItem(key, JSON.stringify(valid));
        updateSocialUI(false);
    }

    window.removeFromCollection = function(type, id) {
        if (type === 'favorites') {
            favorites = favorites.filter(favId => favId !== id);
            localStorage.setItem('sheekeeye_favorites', JSON.stringify(favorites));
        } else {
            savedStories = savedStories.filter(sId => sId !== id);
            localStorage.setItem('sheekeeye_saved', JSON.stringify(savedStories));
        }
        updateSocialUI();
    };

    updateSocialUI();
    for (const type of ['favorites', 'saved']) {
        const ids = [...(type === 'favorites' ? favorites : savedStories)];
        if (ids.length) fetchCollection(ids).then(stories => reconcileCollection(type, ids, stories)).catch(() => {});
    }
}

let pdfLibraryRequest;
function loadPdfLibrary() {
    if (window.jspdf?.jsPDF) return Promise.resolve();
    if (pdfLibraryRequest) return pdfLibraryRequest;
    pdfLibraryRequest = new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = 'https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js';
        script.async = true;
        const timeout = setTimeout(() => fail(), 20000);
        function fail() {
            clearTimeout(timeout);
            script.remove();
            pdfLibraryRequest = null;
            reject(new Error('PDF library unavailable'));
        }
        script.onerror = fail;
        script.onload = () => {
            if (!window.jspdf?.jsPDF) return fail();
            clearTimeout(timeout);
            resolve();
        };
        document.head.appendChild(script);
    });
    return pdfLibraryRequest;
}

async function downloadStoryAsPDF(storyId) {
    await loadPdfLibrary();
    const { jsPDF } = window.jspdf;
    const doc = new jsPDF();
    try {
        await fetch(`/download-track/${storyId}`, {
            method: 'POST',
            headers: {
                'X-Requested-With': 'XMLHttpRequest',
                'X-CSRFToken': document.querySelector('meta[name="csrf-token"]')?.content || ''
            }
        });
    } catch (error) {
        console.error('Error tracking download:', error);
    }
    
    // If on story detail page, we can grab content directly
    const titleEl = document.querySelector('.story-title');
    const contentEl = document.querySelector('.story-content');
    
    let title = "Sheekeeye Story";
    let bodyText = "";

    if (contentEl && document.querySelector('.story-page')) {
        const activeLang = document.getElementById('languageSelect')?.value || 'som';
        title = titleEl?.querySelector(`.lang-${activeLang}`)?.innerText || title;
        bodyText = contentEl.querySelector(`.lang-${activeLang}`).innerText;
    } else {
        // On home/search page, we might need to fetch or just use title from card
        const card = document.querySelector(`.story-card [data-id="${storyId}"]`)?.closest('.story-card');
        if (card) {
            const activeLang = document.getElementById('languageSelect')?.value || 'som';
            title = card.querySelector(`h3 .lang-${activeLang}`)?.innerText || title;
            bodyText = "Please visit the story page to download full content.\n\nFadlan booqo bogga sheekada si aad u soo degsato qoraalka oo dhan.";
        }
    }

    doc.setFontSize(22);
    doc.text(title, 20, 30);
    doc.setFontSize(12);
    
    // Split text into lines to fit page
    const splitText = doc.splitTextToSize(bodyText, 170);
    doc.text(splitText, 20, 50);
    
    doc.save(`${title.replace(/\s+/g, '_')}.pdf`);
}

/* ---------- TOAST NOTIFICATIONS ---------- */
function showToast(message, type = 'success') {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        document.body.appendChild(container);
    }
    
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <div class="toast-content">
            <i class="fas ${type === 'success' ? 'fa-check-circle' : 'fa-exclamation-circle'}"></i>
            <span>${message}</span>
        </div>
    `;
    
    container.appendChild(toast);
    setTimeout(() => toast.classList.add('show'), 10);
    
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, 3500);
}

// ---------- STORY POPUP ----------
window.notifyReaderStats = function() {
    const page = document.querySelector('.story-page');
    if (!page || !document.body.classList.contains('story-embedded')) return;
    window.parent.postMessage({
        type: 'story-reader-stats', storyId: page.dataset.storyId,
        views: Number(page.dataset.views),
        likes: Number(page.querySelector('.like-btn .count')?.textContent || 0),
        comments: Number(page.querySelector('.comment-count')?.textContent.replace(/\D/g, '') || 0)
    }, location.origin);
};
document.addEventListener('DOMContentLoaded', () => {
    const reader = document.getElementById('storyReader');
    const frame = document.getElementById('storyReaderFrame');
    const close = document.getElementById('closeStoryReader');
    const status = document.getElementById('storyReaderStatus');
    let opener;
    document.addEventListener('click', event => {
        if (!reader?.showModal) return;
        const link = event.target.closest('a[href]');
        if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || link.target === '_blank') return;
        const url = new URL(link.href);
        const legal = link.hasAttribute('data-legal-link');
        if (url.origin !== location.origin || (!legal && !link.hasAttribute('data-story-link') && !/^\/story\/\d+$/.test(url.pathname))) return;
        if (document.body.classList.contains('story-embedded') && !legal) {
            event.preventDefault();
            url.searchParams.set('embed', '1');
            window.location.assign(url.href);
            return;
        }
        event.preventDefault();
        opener = link;
        reader.classList.remove('has-image-close');
        reader.setAttribute('aria-busy', 'true');
        url.searchParams.set('embed', '1');
        status.textContent = window.readerMessage('A12');
        const loading = document.createElement('i');
        loading.className = 'fas fa-spinner fa-spin reader-busy-spinner';
        loading.setAttribute('aria-hidden', 'true');
        status.prepend(loading);
        frame.src = url.href;
        document.body.classList.add('reader-open');
        reader.showModal();
    });
    close?.addEventListener('click', () => reader.close());
    reader?.addEventListener('close', () => {
        document.body.classList.remove('reader-open');
        frame.removeAttribute('src');
        opener?.focus({preventScroll: true});
    });
    function readerReady() {
        if (!reader.open) return;
        const frameDocument = frame.contentDocument;
        if (!frameDocument?.body || frameDocument.URL === 'about:blank') return;
        status.textContent = '';
        reader.setAttribute('aria-busy', 'false');
        const title = frameDocument.querySelector('.story-title, .legal-page h1, .search-results-heading h1')?.innerText.trim();
        frame.title = title || 'Story reader';
        const imageClose = frameDocument.querySelector('.story-image-close, .story-form-close, .search-results-close');
        reader.classList.toggle('has-image-close', Boolean(imageClose));
        const headerBottom = frameDocument.querySelector('.navbar')?.getBoundingClientRect().bottom || 0;
        reader.querySelector('.story-reader-toolbar').style.top = headerBottom ? `${headerBottom + 12}px` : '';
        if (imageClose && document.activeElement === close) imageClose.focus({preventScroll: true});
    }
    frame?.addEventListener('load', readerReady);
    window.addEventListener('message', event => {
        if (!reader?.open || event.origin !== location.origin || event.source !== frame.contentWindow) return;
        if (event.data?.type === 'story-reader-ready') readerReady();
        if (event.data?.type === 'close-story-reader') reader.close();
        if (event.data?.type !== 'story-reader-stats') return;
        document.querySelectorAll('.story-card-meta').forEach(meta => {
            const like = meta.querySelector('.quick-like-btn');
            if (like?.dataset.id !== String(event.data.storyId)) return;
            [['likes', like.querySelector('.count')], ['views', meta.querySelector('.fa-eye')?.nextElementSibling], ['comments', meta.querySelector('.fa-comment')?.nextElementSibling]].forEach(([key, element]) => {
                if (element && Number.isInteger(event.data[key]) && event.data[key] >= 0) element.textContent = event.data[key];
            });
        });
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && document.body.classList.contains('story-embedded')) window.parent.postMessage({type: 'close-story-reader'}, location.origin);
    });
    document.querySelector('.story-image-close')?.addEventListener('click', () => {
        if (document.body.classList.contains('story-embedded')) window.parent.postMessage({type: 'close-story-reader'}, location.origin);
    });
    document.querySelector('[data-reader-close]')?.addEventListener('click', event => {
        if (!document.body.classList.contains('story-embedded')) return;
        event.preventDefault();
        window.parent.postMessage({type: 'close-story-reader'}, location.origin);
    });
    // Announce usable content before slow images finish downloading.
    if (document.body.classList.contains('story-embedded')) {
        document.querySelectorAll('form[role="search"], form.search-container').forEach(form => {
            const embedded = document.createElement('input');
            embedded.type = 'hidden';
            embedded.name = 'embed';
            embedded.value = '1';
            form.appendChild(embedded);
        });
        window.parent.postMessage({type: 'story-reader-ready'}, location.origin);
    }
    window.notifyReaderStats();
});

// ---------- CATEGORY FILTERS ----------
let categoryRequest;
async function loadCategory(url, updateHistory = true) {
    const section = document.querySelector('.stories-section');
    if (!section) return;
    categoryRequest?.abort();
    const controller = new AbortController();
    categoryRequest = controller;
    section.setAttribute('aria-busy', 'true');
    try {
        const response = await fetch(url, {
            headers: {'X-Requested-With': 'XMLHttpRequest'}, signal: controller.signal
        });
        if (!response.ok) throw new Error('Unable to load category');
        const html = await response.text();
        if (controller.signal.aborted) return;
        const fragment = new DOMParser().parseFromString(html, 'text/html').querySelector('.stories-section');
        if (!fragment) throw new Error('Invalid category response');
        section.replaceChildren(...fragment.childNodes);
        section.querySelectorAll('[data-aos]').forEach(element => element.classList.add('aos-animate'));
        section.querySelectorAll('.cat-pill').forEach(link => {
            if (link.classList.contains('active')) link.setAttribute('aria-current', 'page');
        });
        setLanguage(document.getElementById('languageSelect')?.value || 'som');
        const canonicalUrl = response.url || url;
        if (updateHistory && new URL(canonicalUrl, location.href).pathname !== location.pathname) {
            history.pushState({categoryFilter: true}, '', canonicalUrl);
        }
        if (typeof AOS !== 'undefined') AOS.refreshHard();
    } catch (error) {
        if (error.name !== 'AbortError') showToast(document.getElementById('languageSelect')?.value === 'som' ? "Qaybta lama soo dejin karo. Isku day mar kale." : 'Unable to load this category. Please try again.', 'error');
    } finally {
        if (categoryRequest === controller) section.removeAttribute('aria-busy');
    }
}

document.addEventListener('click', event => {
    const link = event.target.closest('.category-nav .cat-pill, [data-category-link], a[href^="/category/"]');
    if (link && document.querySelector('.stories-section')) {
        if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        loadCategory(link.href);
        if (!link.closest('.category-nav')) document.querySelector('.stories-section').scrollIntoView({behavior: 'smooth', block: 'start'});
        return;
    }
    const button = event.target.closest('#toggleStoriesBtn');
    if (!button) return;
    const expanded = button.getAttribute('aria-expanded') !== 'true';
    button.setAttribute('aria-expanded', String(expanded));
    document.querySelectorAll('#storyGrid .hidden-story').forEach(story => {
        story.style.display = expanded ? '' : 'none';
        if (expanded) story.classList.add('aos-animate');
    });
    button.querySelector('.lang-som').textContent = expanded ? 'Arag wax yar' : 'Aqri sheekooyinka dhan';
    button.querySelector('.lang-eng').textContent = expanded ? 'See less' : 'See all stories';
    if (typeof AOS !== 'undefined') AOS.refresh();
});
window.addEventListener('popstate', () => {
    const categoryLink = Array.from(document.querySelectorAll('[data-category-link]')).some(link => link.pathname === location.pathname);
    if (location.pathname === '/' || categoryLink || /^\/category\/\d+$/.test(location.pathname)) loadCategory(location.href, false);
});

// ---------- STORY LINK ACTIONS ----------
document.addEventListener('DOMContentLoaded', () => {
    const page = document.querySelector('.story-page');
    if (!page) return;
    const link = new URL(window.location.href);
    link.hash = '';
    link.search = '';

    async function copyText(text) {
        if (navigator.clipboard?.writeText) {
            await navigator.clipboard.writeText(text);
        } else {
            const input = document.createElement('textarea');
            input.value = text;
            input.style.position = 'fixed';
            input.style.opacity = '0';
            document.body.append(input);
            input.select();
            try {
                if (!document.execCommand('copy')) throw new Error('Copy failed');
            } finally {
                input.remove();
            }
        }
    }

    page.querySelector('.copy-story-btn')?.addEventListener('click', async () => {
        const button = page.querySelector('.copy-story-btn');
        if (button.disabled) return;
        window.setReaderBusy(button, true);
        try {
            const language = document.getElementById('languageSelect')?.value || 'som';
            const body = page.querySelector(`.story-text.lang-${language}`).innerText.trim();
            await copyText(body);
            showToast(language === 'som' ? 'Sheekada waa la koobiyeeyay.' : 'Story text copied.');
        } catch (error) {
            showToast("Qoraalka sheekada lama koobiyeyn karin. Fadlan mar kale isku day.", 'error');
        } finally {
            window.setReaderBusy(button, false);
        }
    });
    page.querySelector('.share-story-btn')?.addEventListener('click', async () => {
        const button = page.querySelector('.share-story-btn');
        if (button.disabled) return;
        window.setReaderBusy(button, true);
        try {
            if (navigator.share) {
                await navigator.share({title: 'Sheekeeye.com story', url: link.href});
            } else {
                await copyText(link.href);
                showToast(document.getElementById('languageSelect')?.value === 'som' ? "link-ga waa la koobiyeeyay." : 'Story link copied.');
            }
        } catch (error) {
            if (error.name !== 'AbortError') showToast("Sheekada lama share-gareyn karin. Fadlan mar kale isku day.", 'error');
        } finally {
            window.setReaderBusy(button, false);
        }
    });
});

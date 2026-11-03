(() => {
    const dialog = document.getElementById('readerAuthDialog');
    if (!dialog) return;
    const form = document.getElementById('readerAuthForm');
    const name = document.getElementById('readerAuthName');
    const email = document.getElementById('readerAuthEmail');
    const code = document.getElementById('readerAuthCode');
    const message = document.getElementById('readerAuthMessage');
    const submit = document.getElementById('readerAuthSubmit');
    const switchMode = document.getElementById('readerAuthSwitch');
    const resend = document.getElementById('readerAuthResend');
    let mode = 'create';
    let verifying = false;
    let resolveAccess = null;
    let pendingAccess = null;
    let busy = false;
    let resendAt = 0;

    function render() {
        document.getElementById('readerAuthTitle').textContent = verifying
            ? "Hubi iimaylkaaga"
            : mode === 'create' ? "Is diiwaangeli" : "Soo gal";
        document.getElementById('readerIdentityFields').hidden = verifying;
        document.getElementById('readerNameField').hidden = mode !== 'create';
        name.required = !verifying && mode === 'create';
        name.disabled = verifying || mode !== 'create';
        email.disabled = verifying;
        code.disabled = !verifying;
        code.required = verifying;
        document.getElementById('readerCodeField').hidden = !verifying;
        submit.textContent = verifying ? "Xaqiiji"
            : mode === 'create' ? "Is diiwaangeli" : "Dir koodh";
        switchMode.hidden = verifying;
        switchMode.textContent = mode === 'create' ? "Soo gal" : "Is diiwaangeli";
        resend.hidden = !verifying;
        window.setReaderBusy(submit, busy);
        document.getElementById('readerAuthClose').disabled = busy;
        switchMode.disabled = busy;
        resend.disabled = busy || Date.now() < resendAt;
    }

    function showStoryForm() {
        const storyForm = document.querySelector('.reader-story-form');
        if (!storyForm || document.body.dataset.readerAuthenticated !== 'true') return;
        storyForm.hidden = false;
        const gate = document.getElementById('storyAccessGate');
        if (gate) gate.hidden = true;
        const authorName = document.getElementById('first_name');
        if (authorName && !authorName.value) authorName.value = document.body.dataset.readerName;
        const authorEmail = document.getElementById('email');
        if (authorEmail) authorEmail.value = document.body.dataset.readerEmail;
    }

    function markSignedIn(reader = {}) {
        document.body.dataset.readerAuthenticated = 'true';
        if (reader.name) document.body.dataset.readerName = reader.name;
        if (reader.email) document.body.dataset.readerEmail = reader.email;
        showStoryForm();
        const page = document.querySelector('.story-page');
        if (page) page.dataset.authenticated = 'true';
        const login = document.querySelector('.login-link');
        if (login) {
            login.classList.remove('login-link');
            login.classList.add('profile-btn');
            login.href = '#';
            login.dataset.profileToggle = '';
            login.title = reader.name || document.body.dataset.readerName;
            login.setAttribute('aria-label', login.title);
            login.setAttribute('aria-expanded', 'false');
            login.setAttribute('aria-controls', 'readerProfileMenu');
            const icon = login.querySelector('i');
            if (icon) icon.className = 'fas fa-user-circle';
        }
        const menu = document.getElementById('readerProfileMenu');
        if (menu) menu.hidden = false;
    }

    window.requestReaderAccess = (initialMode = 'create', initialEmail = '') => {
        if (document.body.dataset.readerAuthenticated === 'true') return Promise.resolve(true);
        if (pendingAccess) return pendingAccess;
        mode = initialMode;
        if (initialEmail) email.value = initialEmail;
        verifying = false;
        code.value = '';
        message.textContent = '';
        render();
        pendingAccess = new Promise(resolve => { resolveAccess = resolve; });
        dialog.showModal();
        (mode === 'create' ? name : email).focus({preventScroll: true});
        return pendingAccess;
    };

    window.readerFetch = async (url, options, initialEmail = '') => {
        let response = await fetch(url, options);
        if (response.status !== 401) return response;
        document.body.dataset.readerAuthenticated = 'false';
        if (!await window.requestReaderAccess('create', initialEmail)) return null;
        response = await fetch(url, options);
        return response;
    };

    dialog.addEventListener('close', () => {
        resolveAccess?.(document.body.dataset.readerAuthenticated === 'true');
        resolveAccess = null;
        pendingAccess = null;
    });
    function completeAccess(reader) {
        markSignedIn(reader);
        // Resume the original action immediately, independently of dialog events.
        const resolve = resolveAccess;
        resolveAccess = null;
        pendingAccess = null;
        dialog.close();
        resolve?.(true);
        if (window.parent !== window) window.parent.postMessage({type: 'reader-signed-in', name: reader.name, email: reader.email}, location.origin);
    }
    document.getElementById('readerAuthClose').addEventListener('click', () => dialog.close());
    dialog.addEventListener('cancel', event => {
        if (busy) event.preventDefault();
    });
    switchMode.addEventListener('click', () => {
        mode = mode === 'create' ? 'login' : 'create';
        message.textContent = '';
        render();
    });
    resend.addEventListener('click', () => {
        verifying = false;
        code.value = '';
        message.textContent = '';
        render();
        form.requestSubmit();
    });
    document.addEventListener('click', async event => {
        const profile = event.target.closest('[data-profile-toggle]');
        if (profile) {
            event.preventDefault();
            const open = profile.getAttribute('aria-expanded') !== 'true';
            profile.setAttribute('aria-expanded', String(open));
            profile.closest('.user-profile')?.classList.toggle('profile-open', open);
            return;
        }
        const storyLink = event.target.closest('a[href]');
        if (storyLink && new URL(storyLink.href).origin === location.origin
                && new URL(storyLink.href).pathname === '/submit-story') {
            if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
            if (document.body.dataset.readerAuthenticated === 'true') return;
            event.preventDefault();
            if (await window.requestReaderAccess()) location.assign(storyLink.href);
            return;
        }
        if (event.target.closest('[data-story-access]')) {
            event.preventDefault();
            if (await window.requestReaderAccess()) showStoryForm();
            return;
        }
        const trigger = event.target.closest('[data-reader-auth], .login-link, a[href="/login"], a[href="/register"]');
        if (!trigger) return;
        event.preventDefault();
        const success = await window.requestReaderAccess(trigger.dataset.readerAuth || (trigger.getAttribute('href') === '/register' ? 'create' : 'login'));
        if (success && document.querySelector('.reader-access-page')) location.href = '/';
    });
    function closeProfile() {
        document.querySelector('.user-profile')?.classList.remove('profile-open');
        document.querySelector('[data-profile-toggle]')?.setAttribute('aria-expanded', 'false');
    }
    document.addEventListener('pointerdown', event => {
        if (!event.target.closest('.user-profile')) closeProfile();
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') closeProfile();
    });
    window.addEventListener('message', event => {
        if (event.origin !== location.origin || event.data?.type !== 'reader-signed-in') return;
        if (event.source === document.getElementById('storyReaderFrame')?.contentWindow) markSignedIn(event.data);
    });

    form.addEventListener('submit', async event => {
        event.preventDefault();
        if (busy) return;
        busy = true;
        render();
        message.textContent = '';
        try {
            const response = await fetch(verifying ? '/reader-auth/verify' : '/reader-auth/request-code', {
                method: 'POST',
                credentials: 'same-origin',
                headers: {'Content-Type': 'application/json',
                    'X-CSRFToken': document.querySelector('meta[name="csrf-token"]').content},
                body: JSON.stringify(verifying ? {code: code.value} : {email: email.value, name: name.value, mode})
            });
            const data = await response.json();
            if (!response.ok || !data.success) {
                if (data.exists) mode = 'login';
                if (data.missing) mode = 'create';
                throw new Error(data.message || "Fadlan mar kale isku day.");
            }
            if (verifying || data.authenticated) {
                completeAccess(data);
            } else {
                verifying = true;
                resendAt = Date.now() + 60000;
                setTimeout(render, 60000);
                message.textContent = data.message;
                render();
                code.focus({preventScroll: true});
            }
        } catch (error) {
            message.textContent = window.readerError(error);
        } finally {
            busy = false;
            render();
        }
    });

    const storyForm = document.querySelector('.reader-story-form');
    document.querySelector('.story-form-close')?.addEventListener('click', event => {
        if (window.parent === window) return;
        event.preventDefault();
        window.parent.postMessage({type: 'close-story-reader'}, location.origin);
    });
    storyForm?.addEventListener('submit', async event => {
        event.preventDefault();
        const button = storyForm.querySelector('button[type="submit"]');
        if (button.disabled) return;
        button.disabled = true;
        const buttonContents = button.innerHTML;
        button.setAttribute('aria-busy', 'true');
        button.innerHTML = '<i class="fas fa-spinner fa-spin" aria-hidden="true"></i><span>Waa la dirayaa...</span>';
        const status = document.getElementById('storySubmissionMessage');
        status.textContent = '';
        try {
            const response = await window.readerFetch(storyForm.action, {
                method: 'POST', body: new FormData(storyForm),
                headers: {'X-Requested-With': 'XMLHttpRequest'}
            });
            if (!response) return;
            const data = await response.json();
            if (!response.ok || !data.success) throw new Error(data.message || "Fadlan mar kale isku day.");
            status.textContent = data.message;
            document.getElementById('story_body').value = '';
            document.getElementById('author_title').value = '';
            document.getElementById('author_image').value = '';
        } catch (error) {
            status.textContent = window.readerError(error);
        } finally {
            button.disabled = false;
            button.removeAttribute('aria-busy');
            button.innerHTML = buttonContents;
        }
    });
    if (storyForm && document.body.dataset.readerAuthenticated !== 'true') {
        window.requestReaderAccess().then(success => { if (success) showStoryForm(); });
    }
})();

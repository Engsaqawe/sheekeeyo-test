(() => {
    const dialog = document.getElementById('dislikeReasonDialog');
    const reason = document.getElementById('dislikeReason');
    let resolveReason = null;
    let result = null;
    window.requestDislikeReason = () => {
        if (resolveReason) return Promise.resolve(null);
        result = null;
        reason.value = '';
        const promise = new Promise(resolve => { resolveReason = resolve; });
        dialog.showModal();
        reason.focus({preventScroll: true});
        return promise;
    };
    document.getElementById('dislikeReasonForm').addEventListener('submit', event => {
        event.preventDefault();
        result = reason.value.trim();
        dialog.close();
    });
    document.getElementById('dislikeReasonSkip').addEventListener('click', () => {
        result = '';
        dialog.close();
    });
    document.getElementById('dislikeReasonClose').addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
        resolveReason?.(result);
        resolveReason = null;
    });

    const form = document.getElementById('contactForm');
    const messageField = document.getElementById('contactMessage');
    function updateMessageProgress() {
        const length = Array.from(messageField.value).length;
        document.getElementById('contactProgress').value = length;
        document.getElementById('contactCharacterCount').textContent = `${length} / 250`;
        messageField.setCustomValidity(length > 250 ? "Ugu badnaan 250 xaraf." : '');
    }
    messageField?.addEventListener('input', updateMessageProgress);
    if (messageField) updateMessageProgress();
    form?.addEventListener('submit', async event => {
        event.preventDefault();
        const button = form.querySelector('button[type="submit"]');
        if (button.disabled) return;
        button.disabled = true;
        button.setAttribute('aria-busy', 'true');
        const icon = button.querySelector('i');
        icon.className = 'fas fa-spinner fa-spin';
        const status = document.getElementById('contactStatus');
        status.textContent = '';
        const field = document.getElementById('contactMessage');
        const submittedMessage = field.value;
        try {
            const response = await window.readerFetch(form.action, {
                method: 'POST', body: new FormData(form),
                headers: {'X-Requested-With': 'XMLHttpRequest'}
            }, document.getElementById('contactEmail').value);
            if (!response) return;
            const data = await response.json();
            if (!response.ok || !data.success) throw new Error(data.message || "Fadlan mar kale isku day.");
            status.textContent = data.message;
            if (field.value === submittedMessage) field.value = '';
            updateMessageProgress();
        } catch (error) {
            status.textContent = window.readerError(error);
        } finally {
            button.disabled = false;
            button.removeAttribute('aria-busy');
            icon.className = 'fas fa-paper-plane';
        }
    });
})();

(() => {
    const dialog = document.getElementById('adminContentDialog');
    const body = document.getElementById('adminContentBody');
    const title = document.getElementById('adminContentTitle');
    const meta = document.getElementById('adminContentMeta');
    const status = document.getElementById('adminContentStatus');
    const edit = document.getElementById('adminPreviewEdit');
    const remove = document.getElementById('adminPreviewDelete');
    const categoryDialog = document.getElementById('adminCategoryDialog');
    const categoryForm = document.getElementById('adminCategoryForm');
    const openers = new WeakMap();
    let generation = 0;
    let deleting = false;

    function open(target, opener) {
        openers.set(target, opener);
        document.body.classList.add('admin-dialog-open');
        target.showModal();
    }
    [dialog, categoryDialog].filter(Boolean).forEach(target => {
        target.addEventListener('close', () => {
            if (target === dialog) generation++;
            if (!document.querySelector('dialog[open]')) document.body.classList.remove('admin-dialog-open');
            openers.get(target)?.focus({preventScroll: true});
        });
    });
    function busy(button, value) {
        button.disabled = value;
        button.setAttribute('aria-busy', String(value));
        if (value) {
            const spinner = document.createElement('i');
            spinner.className = 'fas fa-spinner fa-spin admin-spinner';
            spinner.setAttribute('aria-hidden', 'true');
            button.prepend(spinner);
        } else button.querySelector('.admin-spinner')?.remove();
    }
    async function request(url, options = {}) {
        const response = await fetch(url, {...options, headers: {
            'X-Requested-With': 'XMLHttpRequest',
            'X-CSRFToken': document.querySelector('meta[name="csrf-token"]').content,
            ...options.headers
        }});
        if (response.redirected) throw new Error('Session expired. Please log in again.');
        const data = await response.json().catch(() => null);
        if (!response.ok || !data || data.success === false) {
            throw new Error(data?.message || (data?.errors && Object.values(data.errors).flat().join(' ')) || 'Please try again.');
        }
        return data;
    }
    function appendText(text, heading) {
        if (!text) return;
        if (heading) {
            const label = document.createElement('h3');
            label.textContent = heading;
            body.append(label);
        }
        const paragraph = document.createElement('p');
        paragraph.className = 'admin-full-text';
        paragraph.textContent = text;
        body.append(paragraph);
    }
    document.addEventListener('click', async event => {
        const close = event.target.closest('[data-close-dialog]');
        if (close) { close.closest('dialog').close(); return; }
        const addCategory = event.target.closest('[data-open-category]');
        if (addCategory && categoryDialog) { open(categoryDialog, addCategory); return; }
        const deleteButton = event.target.closest('.btn-delete[data-delete-url]');
        if (deleteButton) {
            if (deleting || !confirm('Are you sure you want to delete this story?')) return;
            deleting = true;
            busy(deleteButton, true);
            try {
                await request(deleteButton.dataset.deleteUrl, {method: 'DELETE'});
                location.reload();
            } catch (error) {
                alert(error.message);
            } finally {
                deleting = false;
                busy(deleteButton, false);
            }
            return;
        }
        const preview = event.target.closest('[data-story-preview], [data-feedback-preview]');
        if (!preview || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
        event.preventDefault();
        const current = ++generation;
        body.replaceChildren();
        meta.textContent = '';
        status.textContent = '';
        edit.hidden = remove.hidden = true;
        edit.removeAttribute('href');
        delete remove.dataset.deleteUrl;
        title.textContent = preview.dataset.feedbackPreview ? 'Feedback' : 'Story';
        open(dialog, preview);
        if (preview.dataset.feedbackPreview) {
            meta.textContent = `${preview.dataset.reader} | ${preview.dataset.date}`;
            appendText(document.getElementById(preview.dataset.feedbackPreview).content.textContent);
            return;
        }
        status.textContent = 'Loading story...';
        const spinner = document.createElement('i');
        spinner.className = 'fas fa-spinner fa-spin admin-spinner';
        spinner.setAttribute('aria-hidden', 'true');
        status.prepend(spinner);
        try {
            const data = await request(preview.dataset.storyPreview);
            if (current !== generation || !dialog.open) return;
            status.textContent = '';
            meta.textContent = `${data.author} | ${data.category} | ${data.date} | ${data.status}`;
            appendText(data.content_som, 'Somali');
            appendText(data.content_eng, 'English');
            edit.href = data.edit_url;
            remove.dataset.deleteUrl = data.delete_url;
            edit.hidden = remove.hidden = false;
        } catch (error) {
            if (current === generation && dialog.open) status.textContent = error.message;
        }
    });
    document.querySelectorAll('[data-auto-filter]').forEach(field => {
        field.addEventListener('change', () => field.form.requestSubmit());
    });
    categoryForm?.addEventListener('submit', async event => {
        event.preventDefault();
        const button = categoryForm.querySelector('button[type="submit"]');
        if (button.disabled || !categoryForm.reportValidity()) return;
        const message = document.getElementById('adminCategoryStatus');
        message.textContent = '';
        busy(button, true);
        try {
            await request(categoryForm.action, {method: 'POST', body: new FormData(categoryForm)});
            location.reload();
        } catch (error) {
            message.textContent = error.message;
        } finally {
            busy(button, false);
        }
    });
})();

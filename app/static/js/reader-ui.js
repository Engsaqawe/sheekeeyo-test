window.readerMessage = key => window.readerMessages?.[key] || 'Isku day mar kale.';
window.readerError = error => Object.values(window.readerMessages || {}).includes(error?.message)
    ? error.message : window.readerMessage('D02');
window.setReaderBusy = (button, busy) => {
    if (!button) return;
    button.disabled = busy;
    if (busy) {
        button.setAttribute('aria-busy', 'true');
        if (!button.querySelector('.reader-busy-spinner')) {
            const spinner = document.createElement('i');
            spinner.className = 'fas fa-spinner fa-spin reader-busy-spinner';
            spinner.setAttribute('aria-hidden', 'true');
            button.prepend(spinner);
        }
    } else {
        button.removeAttribute('aria-busy');
        button.querySelector('.reader-busy-spinner')?.remove();
    }
};
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('form[role="search"], form.search-container').forEach(form => {
        form.addEventListener('submit', event => {
            if (!event.defaultPrevented) window.setReaderBusy(form.querySelector('button[type="submit"]'), true);
        });
    });
    document.querySelectorAll('input, textarea').forEach(field => {
        field.addEventListener('input', () => field.setCustomValidity(''));
        field.addEventListener('invalid', () => {
            const key = field.type === 'email' ? 'B01'
                : field.id === 'readerAuthCode' ? 'B10'
                : ['readerAuthName', 'first_name'].includes(field.id) ? 'B04'
                : field.id === 'story_body' ? 'B15'
                : field.name === 'content' ? (field.validity.tooLong || Array.from(field.value.trim()).length > 250 ? 'B56' : 'B26')
                : field.id === 'contactMessage' ? 'B33' : 'D02';
            field.setCustomValidity(window.readerMessage(key));
        });
    });
});

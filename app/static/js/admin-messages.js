(() => {
    const dialog = document.getElementById('adminMessageDialog');
    const status = document.getElementById('adminMessageStatus');
    const form = document.getElementById('adminMessageReplyForm');
    const reply = document.getElementById('adminMessageReply');
    const readButton = document.getElementById('adminMessageRead');
    const sendButton = document.getElementById('adminMessageSend');
    const closeButton = document.getElementById('adminMessageClose');
    const drafts = new Map();
    let current = null;
    let busy = false;
    let loading = false;

    async function request(url, options = {}) {
        const response = await fetch(url, {...options, headers: {...options.headers, 'X-Requested-With': 'XMLHttpRequest'}});
        if (response.status === 401) throw new Error('Session expired. Please log in again.');
        if (!response.ok && !response.headers.get('Content-Type')?.includes('application/json')) throw new Error('Unable to load this message. Please try again.');
        const data = await response.json();
        if (!response.ok) {
            if (data.email_sent) reply.value = '';
            throw new Error(data.message || 'Please try again.');
        }
        return data;
    }

    function updateNotifications(data) {
        document.querySelectorAll('[data-unread-message-count]').forEach(el => { el.textContent = data.count; });
        const summary = document.querySelector('.admin-notifications summary');
        const pending = Number(summary.dataset.pendingCount);
        const total = document.getElementById('notificationTotal');
        total.textContent = pending + data.count;
        total.hidden = pending + data.count === 0;
        summary.setAttribute('aria-label', `Notifications: ${pending} pending stories, ${data.count} unread messages`);
        const list = document.getElementById('messageNotifications');
        list.replaceChildren();
        for (const item of data.items) {
            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'notification-message';
            button.dataset.messageId = item.id;
            button.textContent = item.name;
            const preview = document.createElement('small');
            preview.textContent = item.preview;
            button.append(preview);
            list.append(button);
        }
        if (!data.items.length) {
            const empty = document.createElement('p');
            empty.textContent = 'No unread messages.';
            list.append(empty);
        }
    }

    function renderMessage(item) {
        current = item;
        document.getElementById('adminMessageSender').textContent = `${item.name} - ${item.email}`;
        document.getElementById('adminMessageDate').textContent = item.date;
        document.getElementById('adminMessageBody').textContent = item.content;
        const history = document.getElementById('adminMessageHistory');
        history.hidden = !item.reply;
        history.textContent = item.reply ? `Last reply (${item.replied_at})\n${item.reply}` : '';
        readButton.disabled = item.read;
        readButton.innerHTML = item.read ? '<i class="fas fa-check" aria-hidden="true"></i> Read' : '<i class="fas fa-check" aria-hidden="true"></i> Mark as Read';
        document.querySelector(`[data-message-status="${item.id}"]`)?.replaceChildren(document.createTextNode(item.replied_at ? 'Replied' : item.read ? 'Read' : 'Unread'));
    }

    document.addEventListener('click', async event => {
        const trigger = event.target.closest('[data-message-id]');
        if (!trigger || busy || loading) return;
        event.preventDefault();
        loading = true;
        current = null;
        status.textContent = 'Loading...';
        document.getElementById('adminMessageSender').textContent = '';
        document.getElementById('adminMessageDate').textContent = '';
        document.getElementById('adminMessageBody').textContent = '';
        document.getElementById('adminMessageHistory').hidden = true;
        reply.value = '';
        readButton.disabled = sendButton.disabled = true;
        dialog.showModal();
        try {
            const item = await request(`${dialog.dataset.messagesUrl}/${trigger.dataset.messageId}`);
            if (!dialog.open) return;
            renderMessage(item);
            reply.value = drafts.get(item.id) || '';
            sendButton.disabled = false;
            status.textContent = '';
        } catch (error) { status.textContent = error.message; }
        finally { loading = false; }
    });

    closeButton.addEventListener('click', () => { if (!busy) dialog.close(); });
    dialog.addEventListener('cancel', event => { if (busy) event.preventDefault(); });
    dialog.addEventListener('close', () => { if (current) drafts.set(current.id, reply.value); });

    async function act(action) {
        if (!current || busy) return;
        busy = true;
        readButton.disabled = sendButton.disabled = closeButton.disabled = true;
        status.textContent = '';
        const original = sendButton.innerHTML;
        if (action === 'reply') sendButton.innerHTML = '<i class="fas fa-spinner fa-spin" aria-hidden="true"></i> Sending...';
        try {
            const data = await request(`${dialog.dataset.messagesUrl}/${current.id}/${action}`, {method:'POST', body:new FormData(form)});
            renderMessage(data.item);
            updateNotifications(data.notifications);
            if (action === 'reply') {
                reply.value = '';
                drafts.delete(current.id);
            }
            status.textContent = action === 'reply' ? 'Reply sent by email.' : 'Marked as read.';
        } catch (error) { status.textContent = error.message; }
        finally {
            busy = false;
            sendButton.innerHTML = original;
            sendButton.disabled = closeButton.disabled = false;
            readButton.disabled = current.read;
        }
    }
    readButton.addEventListener('click', () => act('read'));
    form.addEventListener('submit', event => { event.preventDefault(); act('reply'); });
    setInterval(async () => {
        if (document.hidden || busy) return;
        try { updateNotifications(await request(dialog.dataset.notificationsUrl)); }
        catch (error) { /* Keep the existing notifications if a refresh fails. */ }
    }, 60000);
})();

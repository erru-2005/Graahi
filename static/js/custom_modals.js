const CustomModal = {
    init() {
        if (document.getElementById('customModalOverlay')) return;

        const modalHTML = `
            <div id="customModalOverlay" class="custom-modal-overlay">
                <div class="custom-modal" id="customModal">
                    <div id="customModalIcon" class="custom-modal-icon"></div>
                    <h3 id="customModalTitle" class="custom-modal-title"></h3>
                    <p id="customModalMessage" class="custom-modal-message"></p>
                    <div class="custom-modal-actions" id="customModalActions"></div>
                </div>
            </div>
        `;
        document.body.insertAdjacentHTML('beforeend', modalHTML);
    },

    show({ title, message, type = 'alert', confirmText = 'OK', cancelText = 'Cancel', isDanger = false }) {
        this.init();
        const overlay = document.getElementById('customModalOverlay');
        const icon = document.getElementById('customModalIcon');
        const titleEl = document.getElementById('customModalTitle');
        const messageEl = document.getElementById('customModalMessage');
        const actions = document.getElementById('customModalActions');

        titleEl.innerText = title;
        messageEl.innerText = message;

        // Icon logic
        let iconHtml = '';
        if (type === 'alert') iconHtml = '<i class="fas fa-info-circle icon-alert"></i>';
        else if (type === 'confirm') iconHtml = '<i class="fas fa-question-circle icon-confirm"></i>';
        else if (type === 'success') iconHtml = '<i class="fas fa-check-circle icon-success"></i>';
        else if (type === 'error') iconHtml = '<i class="fas fa-exclamation-triangle icon-danger"></i>';
        icon.innerHTML = iconHtml;

        actions.innerHTML = '';

        return new Promise((resolve) => {
            if (type === 'confirm') {
                const cancelBtn = document.createElement('button');
                cancelBtn.className = 'custom-modal-btn btn-cancel';
                cancelBtn.innerText = cancelText;
                cancelBtn.onclick = () => {
                    this.close();
                    resolve(false);
                };
                actions.appendChild(cancelBtn);
            }

            const confirmBtn = document.createElement('button');
            confirmBtn.className = `custom-modal-btn ${isDanger ? 'btn-danger' : 'btn-confirm'}`;
            confirmBtn.innerText = confirmText;
            confirmBtn.onclick = () => {
                this.close();
                resolve(true);
            };
            actions.appendChild(confirmBtn);

            overlay.classList.add('active');
        });
    },

    alert(message, title = 'Notification') {
        return this.show({ title, message, type: 'alert' });
    },

    confirm(message, title = 'Are you sure?', isDanger = false) {
        return this.show({
            title,
            message,
            type: 'confirm',
            confirmText: 'Yes, Proceed',
            cancelText: 'No, Cancel',
            isDanger
        });
    },

    success(message, title = 'Success') {
        return this.show({ title, message, type: 'success', confirmText: 'Great!' });
    },

    error(message, title = 'Error') {
        return this.show({ title, message, type: 'error', confirmText: 'Try Again', isDanger: true });
    },

    close() {
        const overlay = document.getElementById('customModalOverlay');
        overlay.classList.remove('active');
    }
};

// Auto-init on load if needed or just call CustomModal.alert()
window.addEventListener('load', () => CustomModal.init());

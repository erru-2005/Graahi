// Toast Notification
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = 'toast';

    let icon = 'ℹ️';
    if (type === 'success') icon = '✅';
    if (type === 'error') icon = '❌';
    if (type === 'warning') icon = '⚠️';

    toast.innerHTML = `<span>${icon}</span><span>${message}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// PhonePe Style Success Overlay
function showSuccessOverlay(title, subtitle) {
    const overlay = document.createElement('div');
    overlay.className = 'pp-overlay';
    overlay.innerHTML = `
        <div class="pp-card">
            <div class="pp-icon">✓</div>
            <div class="pp-title">${title}</div>
            <div class="pp-sub">${subtitle}</div>
        </div>
    `;
    document.body.appendChild(overlay);

    // Play success audio
    const audio = document.getElementById('audio-success');
    if (audio) {
        audio.currentTime = 0;
        audio.play().catch(e => console.log('Audio error:', e));
    }

    setTimeout(() => {
        overlay.style.opacity = '0';
        overlay.style.transition = 'opacity 0.3s';
        setTimeout(() => overlay.remove(), 300);
    }, 2000);
}

function showFailureOverlay(title, subtitle) {
    const overlay = document.createElement('div');
    overlay.className = 'pp-overlay';
    overlay.innerHTML = `
        <div class="pp-card error">
            <div class="pp-icon" style="color:#d32f2f">✕</div>
            <div class="pp-title">${title}</div>
            <div class="pp-sub">${subtitle}</div>
        </div>
    `;
    document.body.appendChild(overlay);

    // Play fail audio
    const audio = document.getElementById('audio-fail');
    if (audio) {
        audio.currentTime = 0;
        audio.play().catch(e => console.log('Audio error:', e));
    }

    setTimeout(() => {
        overlay.style.opacity = '0';
        overlay.style.transition = 'opacity 0.3s';
        setTimeout(() => overlay.remove(), 300);
    }, 2000);
}

async function apiCall(url, method = "GET", body = null) {
    try {
        const headers = { "Content-Type": "application/json" };
        const opts = { method, headers };
        if (body) opts.body = JSON.stringify(body);

        const res = await fetch(url, opts);
        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || "API Error");
        }
        return await res.json();
    } catch (e) {
        throw e;
    }
}

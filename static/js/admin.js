if (localStorage.getItem('isAdmin') !== 'true') {
    window.location.href = '/admin';
}

const inpThreshold = document.getElementById('inp-threshold');
const btnSaveThreshold = document.getElementById('btn-save-threshold');
const tableBody = document.querySelector('#faculty-table tbody');
const btnLogout = document.getElementById('btn-logout');

async function init() {
    loadConfig();
    loadReports();
    loadStudents();
}

async function loadReports() {
    try {
        const files = await apiCall('/api/attendance/files');
        const list = document.getElementById('reports-list');
        list.innerHTML = '';

        if (files.length === 0) {
            list.innerHTML = '<li style="color:var(--text-muted);">No reports found</li>';
            return;
        }

        files.forEach(f => {
            const li = document.createElement('li');
            li.style.display = 'flex';
            li.style.justifyContent = 'space-between';
            li.style.padding = '0.5rem';
            li.style.borderBottom = '1px solid var(--border-color)';
            li.innerHTML = `
                <span>📄 ${f}</span>
                <a href="/api/attendance/download/${f}" target="_blank" class="btn btn-secondary" style="padding:2px 8px; font-size:0.8rem; text-decoration:none;">Download JSON</a>
            `;
            list.appendChild(li);
        });
    } catch (e) {
        showToast("Failed to load reports", "error");
    }
}

async function loadConfig() {
    try {
        const config = await apiCall('/api/admin/config');
        if (config.recognition_threshold) {
            inpThreshold.value = config.recognition_threshold;
        }
    } catch (e) {
        showToast("Failed to load config", "error");
    }
}

async function loadStudents() {
    try {
        const students = await apiCall('/api/students');
        tableBody.innerHTML = '';

        if (students.length === 0) {
            tableBody.innerHTML = '<tr><td colspan="4" style="text-align:center;">No faculty registered</td></tr>';
            return;
        }

        students.forEach(s => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${s.id}</td>
                <td>${s.name}</td>
                <td>${new Date(s.registered).toLocaleDateString()} ${new Date(s.registered).toLocaleTimeString()}</td>
                <td>
                    <button class="btn btn-danger" style="padding: 5px 10px; font-size: 0.8rem;" onclick="deleteStudent('${s.id}')">Delete</button>
                </td>
            `;
            tableBody.appendChild(tr);
        });
    } catch (e) {
        showToast("Failed to load students", "error");
    }
}

btnSaveThreshold.addEventListener('click', async () => {
    const val = parseFloat(inpThreshold.value);
    if (val < 0.1 || val > 0.9) {
        showToast("Threshold must be between 0.1 and 0.9", "warning");
        return;
    }

    try {
        await apiCall('/api/admin/threshold', 'POST', { threshold: val });
        showToast("Threshold updated", "success");
    } catch (e) {
        showToast(e.message, "error");
    }
});

// Expose to global scope for onclick
window.deleteStudent = async (id) => {
    if (!confirm(`Are you sure you want to delete student ${id}?`)) return;

    try {
        await apiCall(`/api/students/${id}`, 'DELETE');
        showToast("Student deleted", "success");
        loadStudents();
    } catch (e) {
        showToast(e.message, "error");
    }
};

btnLogout.addEventListener('click', () => {
    localStorage.removeItem('isAdmin');
    window.location.href = '/';
});

init();

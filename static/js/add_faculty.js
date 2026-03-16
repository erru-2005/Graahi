const btnStart = document.getElementById('btn-start');
const btnSubmit = document.getElementById('btn-submit');
const inpId = document.getElementById('inp-id');
const inpName = document.getElementById('inp-name');
const cameraSection = document.getElementById('camera-section');
const statusMsg = document.getElementById('status-msg');
const video = document.getElementById('video-feed');
const canvasOverlay = document.getElementById('video-canvas');
const ctxOverlay = canvasOverlay.getContext('2d');

let stream = null;
let ws = null;
let intervalId = null;
const WS_URL = `ws://${location.host}/ws/add_student`;
let isCaptured = false; // New flag to prevent race conditions

btnStart.addEventListener('click', async () => {
    if (!inpId.value.trim() || !inpName.value.trim()) {
        showToast("Please enter ID and Name", "error");
        return;
    }

    // Check if ID exists via API (optional but good UX)
    // We'll let the backend handle duplication error on save for simplicity

    await startCamera();
});

async function startCamera() {
    try {
        stream = await navigator.mediaDevices.getUserMedia({
            video: { width: { ideal: 640 }, height: { ideal: 480 } },
            audio: false
        });
        video.srcObject = stream;
        video.onloadedmetadata = () => {
            canvasOverlay.width = video.videoWidth;
            canvasOverlay.height = video.videoHeight;
            cameraSection.style.display = 'block';
            btnStart.style.display = 'none';
            inpId.disabled = true;
            inpName.disabled = true;
            connectWS();
        };
    } catch (e) {
        showToast("Camera error: " + e.message, "error");
    }
}

function connectWS() {
    ws = new WebSocket(WS_URL);

    ws.onopen = () => {
        console.log("WS Connected");
        startSendingFrames();
    };

    ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);

        // If already captured and frozen, ignore further status updates (prevents flickering)
        if (isCaptured && msg.type === 'status') return;

        if (msg.type === 'status') {
            drawBox(msg.face_detected, msg.bbox);

            if (msg.face_detected) {
                // Lock it!
                isCaptured = true;
                btnSubmit.disabled = false;

                statusMsg.innerText = "Face Captured! Click Submit to Register.";
                statusMsg.style.color = "var(--success)";

                // Visual freeze
                video.pause();

            } else {
                btnSubmit.disabled = true;
                statusMsg.innerText = "Position your face in the camera...";
                statusMsg.style.color = "var(--text-muted)";
            }
        } else if (msg.type === 'success') {
            showToast(msg.message, "success");
            setTimeout(() => window.location.href = '/admin/dashboard', 1500);
        } else if (msg.type === 'error') {
            showToast(msg.message, "error");
            // Auto-resume on error
            resetCapture();
        }
    };
}

const sendCanvas = document.createElement('canvas');
const sendCtx = sendCanvas.getContext('2d');
let sendingInterval = null;

function startSendingFrames() {
    if (sendingInterval) clearInterval(sendingInterval);

    sendingInterval = setInterval(() => {
        if (!ws || ws.readyState !== WebSocket.OPEN) return;
        if (isCaptured || video.paused) return; // Don't send if captured

        sendCanvas.width = video.videoWidth;
        sendCanvas.height = video.videoHeight;
        sendCtx.drawImage(video, 0, 0);

        const dataUrl = sendCanvas.toDataURL('image/jpeg', 0.8);
        ws.send(JSON.stringify({ type: "frame", data: dataUrl }));

    }, 200);
}

function resetCapture() {
    isCaptured = false;
    video.play();
    btnSubmit.disabled = true;
    statusMsg.innerText = "Position your face in the camera...";
    statusMsg.style.color = "var(--text-muted)";
    ctxOverlay.clearRect(0, 0, canvasOverlay.width, canvasOverlay.height);
}

// Reset/Retry button (Click video to retake)
video.addEventListener('click', () => {
    if (isCaptured) {
        resetCapture();
    }
});

function drawBox(detected, bbox) {
    ctxOverlay.clearRect(0, 0, canvasOverlay.width, canvasOverlay.height);
    if (!detected || !bbox) return;

    const [x1, y1, x2, y2] = bbox;
    const w = x2 - x1;
    const h = y2 - y1;

    ctxOverlay.strokeStyle = '#0f0';
    ctxOverlay.lineWidth = 3;
    ctxOverlay.strokeRect(x1, y1, w, h);

    ctxOverlay.fillStyle = '#0f0';
    ctxOverlay.font = 'bold 16px Inter';
    ctxOverlay.fillText("Face Ready", x1, y1 - 10);
}

btnSubmit.addEventListener('click', () => {
    // Double check connection
    if (ws && ws.readyState === WebSocket.OPEN) {
        console.log("Sending save command...");
        ws.send(JSON.stringify({
            type: "save",
            id: inpId.value.trim(),
            name: inpName.value.trim()
        }));

        // Disable button to prevent double submit
        btnSubmit.disabled = true;
        btnSubmit.innerText = "Saving...";
    } else {
        showToast("Connection lost. Please refresh.", "error");
    }
});

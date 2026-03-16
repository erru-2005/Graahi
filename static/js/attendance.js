const video = document.getElementById('video-feed');
const overlays = document.getElementById('overlays-container');
const btnCheckin = document.getElementById('btn-checkin');
const btnCheckout = document.getElementById('btn-checkout');
const statusTag = document.getElementById('status-tag');
// Canvas for bounding boxes matches video size
const canvasOverlay = document.getElementById('video-canvas');
const ctxOverlay = canvasOverlay.getContext('2d');

let stream = null;
let ws = null;
let intervalId = null;
const WS_URL = `ws://${location.host}/ws/attendance`;

// State
let lastDetected = {
    id: null,
    name: null,
    confidence: 0,
    timestamp: 0
};

let isFrozen = false;

// Auto-stop
let autoStopTimer = null;
const TIMEOUT_MS = 5 * 60 * 1000; // 5 mins

function resetTimer() {
    if (autoStopTimer) clearTimeout(autoStopTimer);
    autoStopTimer = setTimeout(handleTimeout, TIMEOUT_MS);
}

function handleTimeout() {
    stopCamera();
    showToast("Session timed out due to inactivity", "warning");
    document.body.innerHTML += `<div style="position:fixed;inset:0;background:rgba(0,0,0,0.8);color:white;display:flex;align-items:center;justify-content:center;z-index:9999;flex-direction:column;gap:1rem;">
        <h1>Session Timed Out</h1>
        <button class="btn btn-primary" onclick="location.reload()">Reload</button>
    </div>`;
}

document.addEventListener('mousemove', resetTimer);
document.addEventListener('click', resetTimer);

async function startCamera() {
    try {
        stream = await navigator.mediaDevices.getUserMedia({
            video: {
                width: { ideal: 640 },
                height: { ideal: 480 },
                frameRate: { ideal: 15 }
            },
            audio: false
        });
        video.srcObject = stream;
        video.onloadedmetadata = () => {
            // Set canvas size to match video
            canvasOverlay.width = video.videoWidth;
            canvasOverlay.height = video.videoHeight;
            connectWS();
            resetTimer();
        };
    } catch (e) {
        console.error(e);
        showToast("Cannot access camera", "error");
    }
}

function stopCamera() {
    if (stream) {
        stream.getTracks().forEach(t => t.stop());
    }
    if (intervalId) clearInterval(intervalId);
    if (ws) ws.close();
}

function connectWS() {
    ws = new WebSocket(WS_URL);

    ws.onopen = () => {
        console.log("WS Connected");
        statusTag.innerText = "Live";
        statusTag.style.background = "rgba(46, 125, 50, 0.5)"; // Greenish
        startSendingFrames();
    };

    ws.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            if (data.type === 'result') {
                handleResults(data.faces);
            }
        } catch (e) { console.error(e); }
    };

    ws.onclose = () => {
        console.log("WS Closed");
        statusTag.innerText = "Disconnected";
        statusTag.style.background = "rgba(220, 38, 38, 0.5)"; // Reddish
    };
}

const sendCanvas = document.createElement('canvas');
const sendCtx = sendCanvas.getContext('2d');
let scaleFactor = 1.0;

function startSendingFrames() {
    // Send every 100ms (10 FPS) for smoother/faster tracking
    intervalId = setInterval(() => {
        if (!ws || ws.readyState !== WebSocket.OPEN) return;

        // 🛑 FREEZE LOGIC: Do not send frames if frozen
        if (isFrozen) return;

        // Prevent lag buildup: Only send if previous frame is sent
        if (ws.bufferedAmount > 1024) return; // 1KB threshold

        if (video.videoWidth === 0) return;

        // Aggressive downscale for maximum speed (320px is standard for fast face detect)
        const TARGET_WIDTH = 640;
        scaleFactor = video.videoWidth / TARGET_WIDTH;

        sendCanvas.width = TARGET_WIDTH;
        sendCanvas.height = video.videoHeight / scaleFactor;

        sendCtx.drawImage(video, 0, 0, sendCanvas.width, sendCanvas.height);

        sendCanvas.toBlob((blob) => {
            if (blob) ws.send(blob);
        }, 'image/jpeg', 0.6); // Low quality JPEG for fastest network tx

    }, 100);
}

function handleResults(faces) {
    if (isFrozen) return;

    // Clear canvas - NO boxes being drawn
    ctxOverlay.clearRect(0, 0, canvasOverlay.width, canvasOverlay.height);

    const now = Date.now();

    // Check for recognized face
    const recognizedFn = faces.find(f => f.id);

    if (recognizedFn) {
        // ✅ FREEZE ON DETECTION
        isFrozen = true;
        video.pause();

        lastDetected = {
            id: recognizedFn.id,
            name: recognizedFn.name,
            confidence: recognizedFn.confidence,
            timestamp: now
        };

        // Update Name Display
        const nameEl = document.getElementById('detected-name');
        if (nameEl) {
            nameEl.innerText = recognizedFn.name;
            nameEl.style.color = "#0f0"; // Green text for confidence
        }

        statusTag.innerText = "Confirmed";
        statusTag.style.color = "#0f0";

        // Vibrate or sound could go here
    } else {
        // Unknown or just scanning
        const nameEl = document.getElementById('detected-name');
        if (nameEl) {
            if (faces.length > 0) {
                nameEl.innerText = "Unknown - Please Register";
                nameEl.style.color = "#ff0000";
            } else {
                nameEl.innerText = "Scanning...";
                nameEl.style.color = "var(--text-color)";
            }
        }
    }
}

function unfreeze() {
    isFrozen = false;
    video.play();
    statusTag.innerText = "Scanning...";
    const nameEl = document.getElementById('detected-name');
    if (nameEl) {
        nameEl.innerText = "Scanning...";
        nameEl.style.color = "var(--text-color)";
    }
    lastDetected = { id: null, name: null, confidence: 0, timestamp: 0 };
    ctxOverlay.clearRect(0, 0, canvasOverlay.width, canvasOverlay.height);
}

// Allow user to tap video to rescan
document.querySelector('.video-wrapper').addEventListener('click', unfreeze);

// Action Buttons
async function handleAttendance(mode) {
    const now = Date.now();

    // Check if we have a recent detection (frozen state implies valid detection held)
    if (!lastDetected.id) {
        showToast("Face detection required. Please look at the camera.", "warning");
        return;
    }

    // Call API
    try {
        const res = await apiCall('/api/attendance/check', 'POST', {
            student_id: lastDetected.id,
            mode: mode
        });

        if (res.success) {
            showSuccessOverlay(
                mode === 'checkin' ? 'Check-In Successful' : 'Check-Out Successful',
                res.name
            );
            // Auto Unfreeze after delay
            setTimeout(unfreeze, 2500);
        } else {
            showFailureOverlay(
                mode === 'checkin' ? 'Check-In Failed' : 'Check-Out Failed',
                res.message
            );
            // Auto Unfreeze after delay
            setTimeout(unfreeze, 2500);
        }
    } catch (e) {
        showToast(e.message, "error");
    }
}

btnCheckin.addEventListener('click', () => handleAttendance('checkin'));
btnCheckout.addEventListener('click', () => handleAttendance('checkout'));

// Start
startCamera();

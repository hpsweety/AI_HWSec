// AI_HWSec Elite Hardware Security System - App Core

let rfChart = null;
let websocket = null;
let audioContext = null;
let alarmOscillator = null;
let isAudioPlaying = false;
let selectedPhoneFile = null;
let deviceCameraStream = null;

document.addEventListener("DOMContentLoaded", () => {
    startLiveClock();
    initRFChart();
    loadShipments();
    connectWebSocket();
    populateCameraDevices(); // Enumerate and load all cameras
});

// Live Digital Clock
function startLiveClock() {
    setInterval(() => {
        const now = new Date();
        const timeStr = now.toLocaleTimeString('en-US', { hour12: false });
        const clockEl = document.getElementById("clock-time");
        if (clockEl) clockEl.innerText = timeStr;
    }, 1000);
}

// Populate Camera Devices Dropdown Menu
async function populateCameraDevices() {
    const select = document.getElementById("camera-device-select");
    if (!select) return;

    try {
        // Request temporary permission to read camera names
        const tempStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
        tempStream.getTracks().forEach(t => t.stop());

        const devices = await navigator.mediaDevices.enumerateDevices();
        const videoDevices = devices.filter(d => d.kind === 'videoinput');

        select.innerHTML = '';
        if (videoDevices.length === 0) {
            select.innerHTML = '<option value="">لم يتم العثور على كاميرات موصولة</option>';
            return;
        }

        videoDevices.forEach((dev, idx) => {
            const label = dev.label || `كاميرا رقم ${idx + 1} (Phone / Webcam)`;
            select.innerHTML += `<option value="${dev.deviceId}">${label}</option>`;
        });

        // Start default selected camera
        switchCameraDevice();
    } catch (e) {
        console.warn("Camera enumeration error:", e);
        select.innerHTML = '<option value="">افتح الموقع في نافذة آمنة للسماح بالكاميرا</option>';
    }
}

// Switch Live Feed to Selected Camera Device
async function switchCameraDevice() {
    const select = document.getElementById("camera-device-select");
    const videoEl = document.getElementById("webcam-video-element");
    const statusText = document.getElementById("camera-status-text");

    const deviceId = select ? select.value : null;

    try {
        if (deviceCameraStream) {
            deviceCameraStream.getTracks().forEach(track => track.stop());
        }

        const constraints = deviceId ? 
            { video: { deviceId: { exact: deviceId }, width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false } :
            { video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false };

        deviceCameraStream = await navigator.mediaDevices.getUserMedia(constraints);

        if (videoEl) {
            videoEl.srcObject = deviceCameraStream;
        }

        if (statusText) {
            statusText.innerText = "مفعلة وتعمل مباشرة (Live Feed Active)";
            statusText.style.color = "#1E6B3C";
        }
    } catch (e) {
        console.warn("Could not switch camera device:", e);
        if (statusText) {
            statusText.innerText = "تعذر البدء بها (اختر كاميرا أخرى من القائمة)";
            statusText.style.color = "#A82A1E";
        }
    }
}

// Capture Baseline Photo Directly From Current Live Camera Feed Frame
async function captureBaselineFromCamera() {
    const videoEl = document.getElementById("webcam-video-element");
    const canvas = document.getElementById("webcam-canvas");

    const formData = new FormData();

    if (videoEl && videoEl.srcObject && canvas) {
        canvas.width = videoEl.videoWidth || 640;
        canvas.height = videoEl.videoHeight || 480;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(videoEl, 0, 0, canvas.width, canvas.height);
        
        const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.95));
        formData.append("file", blob, "golden_captured_camera.jpg");
    } else if (selectedPhoneFile) {
        formData.append("file", selectedPhoneFile);
    }

    try {
        const response = await fetch("/api/set_golden", {
            method: "POST",
            body: formData
        });
        const res = await response.json();
        if (res.success) {
            alert("✅ تم بنجاح التقاط وتثبيت صورة الشحنة الأصلية كـ (البصمة القياسية Golden Spec)!");
            document.getElementById("golden-img-preview").src = "/data/golden_specs/golden_default.jpg?t=" + new Date().getTime();
        } else {
            alert("تعذر حفظ البصمة: " + (res.detail || res.message));
        }
    } catch (e) {
        alert("حدث خطأ في الاتصال: " + e.message);
    }
}

// Handle Phone Photo File Selection
function handlePhoneFileSelect(event) {
    const file = event.target.files[0];
    if (file) {
        selectedPhoneFile = file;
        const labelText = document.getElementById("file-label-text");
        if (labelText) {
            labelText.innerHTML = `<i class="fa-solid fa-circle-check" style="color:#1E6B3C;"></i> <span>تم اختيار صورة الهاتف: ${file.name}</span>`;
        }
    }
}

// 1. Initialize Chart.js with Warm Beige & Chocolate Brown Aesthetics
function initRFChart() {
    const ctx = document.getElementById("rfSpectrumChart").getContext("2d");

    const frequencies = [];
    const defaultPower = [];
    for (let f = 100; f <= 2400; f += 50) {
        frequencies.push(f + " MHz");
        defaultPower.push(-95.0);
    }

    rfChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: frequencies,
            datasets: [{
                label: 'شدة الإشارة الكهرومغناطيسية (dBm)',
                data: defaultPower,
                borderColor: '#2C1D11',
                borderWidth: 2.5,
                backgroundColor: 'rgba(44, 29, 17, 0.12)',
                fill: true,
                tension: 0.35,
                pointRadius: 1.5,
                pointHoverRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 250 },
            scales: {
                x: {
                    grid: { color: 'rgba(44, 29, 17, 0.08)' },
                    ticks: { color: '#2C1D11', font: { family: 'Outfit', size: 10, weight: 'bold' } }
                },
                y: {
                    min: -110,
                    max: 0,
                    grid: { color: 'rgba(44, 29, 17, 0.08)' },
                    ticks: { color: '#2C1D11', font: { family: 'Outfit', weight: 'bold' } }
                }
            },
            plugins: {
                legend: { labels: { color: '#2C1D11', font: { family: 'Cairo', weight: 'bold' } } }
            }
        }
    });
}

// 2. Load Shipments List & Update Metrics
async function loadShipments() {
    try {
        const response = await fetch("/api/shipments");
        const shipments = await response.json();

        const select = document.getElementById("shipment-select");
        const tbody = document.getElementById("shipments-table-body");

        select.innerHTML = '<option value="">-- اختر الشحنة للتدقيق --</option>';
        tbody.innerHTML = '';

        let passedCount = 0;
        let threatsCount = 0;

        shipments.forEach(s => {
            select.innerHTML += `<option value="${s.id}">${s.tracking_number} - (${s.item_name})</option>`;

            let badgeHTML = '<span class="badge-status">PENDING</span>';
            if (s.status === 'APPROVED') {
                passedCount++;
                badgeHTML = '<span class="badge-status" style="border-color:#1E6B3C; color:#1E6B3C; background:#E8F5E9;">APPROVED</span>';
            } else if (s.status === 'REJECTED' || s.status === 'SUSPECTED') {
                threatsCount++;
                badgeHTML = '<span class="badge-status" style="border-color:#A82A1E; color:#A82A1E; background:#FDF4F3;">REJECTED</span>';
            }

            tbody.innerHTML += `
                <tr>
                    <td><b>${s.tracking_number}</b></td>
                    <td>${s.manufacturer}</td>
                    <td>${s.origin}</td>
                    <td>${s.item_name}</td>
                    <td>${badgeHTML}</td>
                    <td>${s.created_at || 'الان'}</td>
                </tr>
            `;
        });

        document.getElementById("stat-total-shipments").innerText = shipments.length;
        document.getElementById("stat-passed-shipments").innerText = passedCount;
        document.getElementById("stat-threats-detected").innerText = threatsCount;

        if (shipments.length > 0) {
            select.value = shipments[0].id;
        }
    } catch (e) {
        console.error("Error loading shipments:", e);
    }
}

// 3. WebSockets Real-time Stream
function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/live_scan`;

    try {
        websocket = new WebSocket(wsUrl);
        websocket.onopen = () => {
            document.getElementById("status-text").innerText = "النظام متصل | البث الحي مفعّل";
        };
        websocket.onmessage = (event) => {
            const msg = JSON.parse(event.data);
            if (msg.type === 'rf_stream') {
                updateRFChart(msg.data);
            }
        };
        websocket.onclose = () => {
            setTimeout(connectWebSocket, 3000);
        };
    } catch (e) {
        console.warn("WebSocket fallback.");
    }
}

function updateRFChart(rfData) {
    if (!rfChart || !rfData.spectrum_points) return;

    const freqs = rfData.spectrum_points.map(p => p.freq_mhz + " MHz");
    const powers = rfData.spectrum_points.map(p => p.power_dbm);

    rfChart.data.labels = freqs;
    rfChart.data.datasets[0].data = powers;

    const logBox = document.getElementById("rf-threats-log");

    if (rfData.threat_count > 0) {
        rfChart.data.datasets[0].borderColor = '#A82A1E';
        rfChart.data.datasets[0].backgroundColor = 'rgba(168, 42, 30, 0.2)';
        
        document.getElementById("rf-status-badge").innerText = "تنبيه: إشارة شاذة مكتشفة!";
        document.getElementById("rf-status-badge").style.borderColor = '#A82A1E';
        document.getElementById("rf-status-badge").style.color = '#A82A1E';

        if (logBox) {
            logBox.innerHTML = `
                <div style="color:#A82A1E;">
                    <b>[ALERT]</b> تم رصد إشارة شاذة عند تردد 433MHz بقدة عالية (${rfData.threats[0]?.power_dbm || -25} dBm).
                </div>
            `;
        }
    } else {
        rfChart.data.datasets[0].borderColor = '#2C1D11';
        rfChart.data.datasets[0].backgroundColor = 'rgba(44, 29, 17, 0.12)';
        
        document.getElementById("rf-status-badge").innerText = "البث الحسي مفعّل (SPECTRUM CLEAN)";
        document.getElementById("rf-status-badge").style.borderColor = '#2C1D11';
        document.getElementById("rf-status-badge").style.color = '#2C1D11';

        if (logBox) {
            logBox.innerHTML = `
                <div style="color:#2C1D11;">
                    <b>[LIVE]</b> الطيف الترددي سليم. شبكات الاتصالات (GSM 900 / 1800 MHz) ضمن الحدود المعتمدة.
                </div>
            `;
        }
    }

    rfChart.update();
}

// 4. Trigger Live Inspection Comparison
async function triggerLiveInspection(event) {
    event.preventDefault();

    const shipmentId = document.getElementById("shipment-select").value;
    if (!shipmentId) {
        alert("يرجى اختيار شحنة أولاً!");
        return;
    }

    const startBtn = document.getElementById("start-scan-btn");
    startBtn.disabled = true;
    startBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> جاري فحص ومقارنة الكاميرا المختارة...';

    const rfThreatToggle = document.getElementById("rf-threat-toggle").checked;

    const formData = new FormData();
    formData.append("shipment_id", shipmentId);
    formData.append("simulate_rf_threat", rfThreatToggle);

    const videoEl = document.getElementById("webcam-video-element");
    const canvas = document.getElementById("webcam-canvas");

    if (videoEl && videoEl.srcObject && canvas) {
        canvas.width = videoEl.videoWidth || 640;
        canvas.height = videoEl.videoHeight || 480;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(videoEl, 0, 0, canvas.width, canvas.height);
        
        const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.95));
        formData.append("file", blob, "live_camera_frame.jpg");
    } else if (selectedPhoneFile) {
        formData.append("file", selectedPhoneFile);
    }

    try {
        const response = await fetch("/api/inspect", {
            method: "POST",
            body: formData
        });

        const res = await response.json();

        if (res.success) {
            document.getElementById("test-img-preview").src = res.cv_results.annotated_image_b64;
            
            if (res.cv_results.heatmap_image_b64) {
                document.getElementById("heatmap-img-preview").src = res.cv_results.heatmap_image_b64;
                document.getElementById("heatmap-section").classList.remove("hidden");
            }

            const cvBadge = document.getElementById("cv-status-badge");
            cvBadge.innerText = res.cv_results.status;
            
            if (res.cv_results.threat_score > 30) {
                cvBadge.style.borderColor = "#A82A1E";
                cvBadge.style.color = "#A82A1E";
                cvBadge.style.backgroundColor = "#FDF4F3";
            } else {
                cvBadge.style.borderColor = "#1E6B3C";
                cvBadge.style.color = "#1E6B3C";
                cvBadge.style.backgroundColor = "#E8F5E9";
            }

            document.getElementById("metric-threat-score").innerText = res.cv_results.threat_score + "%";
            document.getElementById("metric-anomalies-count").innerText = res.cv_results.anomaly_count;
            document.getElementById("metric-rf-status").innerText = res.rf_results.rf_status;

            const isDanger = res.cv_results.threat_score > 30 || res.rf_results.threat_count > 0;
            const scoreEl = document.getElementById("metric-threat-score");
            
            if (isDanger) {
                scoreEl.style.color = "#A82A1E";
                playAudioAlarm();
            } else {
                scoreEl.style.color = "#1E6B3C";
            }

            document.getElementById("result-timestamp").innerText = `تاريخ وتوقيت التدقيق: ${new Date().toLocaleString()}`;
            document.getElementById("download-report-btn").href = res.pdf_report_url;
            document.getElementById("results-section").classList.remove("hidden");

            loadShipments();
        }
    } catch (e) {
        alert("حدث خطأ أثناء إجراء الفحص: " + e.message);
    } finally {
        startBtn.disabled = false;
        startBtn.innerHTML = '<i class="fa-solid fa-radar"></i> بدء الفحص المباشر الحية للكاميرا المختارة (START LIVE AUDIT)';
    }
}

// 5. Audio Siren Synthesizer
function playAudioAlarm() {
    if (isAudioPlaying) return;
    try {
        audioContext = new (window.AudioContext || window.webkitAudioContext)();
        alarmOscillator = audioContext.createOscillator();
        const gainNode = audioContext.createGain();

        alarmOscillator.type = 'sawtooth';
        alarmOscillator.frequency.setValueAtTime(750, audioContext.currentTime);
        alarmOscillator.frequency.exponentialRampToValueAtTime(1350, audioContext.currentTime + 0.4);

        gainNode.gain.setValueAtTime(0.18, audioContext.currentTime);

        alarmOscillator.connect(gainNode);
        gainNode.connect(audioContext.destination);

        alarmOscillator.start();
        isAudioPlaying = true;
        document.getElementById("audio-mute-btn").classList.remove("hidden");

        setTimeout(stopAudioAlarm, 3000);
    } catch (e) {
        console.warn("Audio blocked.");
    }
}

function stopAudioAlarm() {
    if (alarmOscillator) {
        alarmOscillator.stop();
        alarmOscillator.disconnect();
    }
    isAudioPlaying = false;
    document.getElementById("audio-mute-btn").classList.add("hidden");
}

function toggleAudio() {
    stopAudioAlarm();
}

// 6. Modal Functions
function openNewShipmentModal() {
    document.getElementById("shipment-modal").classList.remove("hidden");
}

function closeNewShipmentModal() {
    document.getElementById("shipment-modal").classList.add("hidden");
}

async function saveNewShipment(event) {
    event.preventDefault();
    const tracking = document.getElementById("new-tracking").value;
    const origin = document.getElementById("new-origin").value;
    const manufacturer = document.getElementById("new-manufacturer").value;
    const item = document.getElementById("new-item").value;

    try {
        const response = await fetch("/api/shipments", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                tracking_number: tracking,
                origin: origin,
                manufacturer: manufacturer,
                item_name: item
            })
        });

        if (response.ok) {
            closeNewShipmentModal();
            loadShipments();
        }
    } catch (e) {
        alert("تعذر حفظ الشحنة: " + e.message);
    }
}

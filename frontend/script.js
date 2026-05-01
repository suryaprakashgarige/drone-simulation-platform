// frontend/script.js
// Drone Operations Center — Telemetry Polling & Dashboard Logic

(() => {
    "use strict";

    // ===== Configuration =====
    const API_BASE = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1"
        ? `http://${window.location.hostname}:8000`
        : "/api";
    const POLL_INTERVAL = 2000;
    const HISTORY_LENGTH = 60;

    // ===== State =====
    let altitudeHistory = [];
    let speedHistory = [];
    let previousValues = {};
    let isConnected = false;
    let pollTimer = null;

    // ===== DOM Elements =====
    const elements = {
        altitude: document.getElementById("altitude-value"),
        altitudeBar: document.getElementById("altitude-bar"),
        speed: document.getElementById("speed-value"),
        speedBar: document.getElementById("speed-bar"),
        battery: document.getElementById("battery-value"),
        batteryBar: document.getElementById("battery-bar"),
        batteryCard: document.getElementById("battery-card"),
        batteryRange: document.getElementById("battery-range"),
        heading: document.getElementById("heading-value"),
        compassNeedle: document.getElementById("compass-needle"),
        signal: document.getElementById("signal-value"),
        signalBar: document.getElementById("signal-bar"),
        temp: document.getElementById("temp-value"),
        tempBar: document.getElementById("temp-bar"),
        lat: document.getElementById("lat-value"),
        lon: document.getElementById("lon-value"),
        wind: document.getElementById("wind-value"),
        missionStatus: document.getElementById("mission-status-text"),
        missionBadge: document.getElementById("mission-status-badge"),
        timerValue: document.getElementById("timer-value"),
        connectionStatus: document.getElementById("connection-status"),
        backendStatus: document.getElementById("backend-status"),
        btnStart: document.getElementById("btn-start"),
        btnStop: document.getElementById("btn-stop"),
        alertBanner: document.getElementById("alert-banner"),
        alertMessage: document.getElementById("alert-message"),
        alertIcon: document.getElementById("alert-icon"),
        altitudeChart: document.getElementById("altitude-chart"),
        speedChart: document.getElementById("speed-chart"),
    };

    // ===== API Calls =====

    async function fetchTelemetry() {
        try {
            const response = await fetch(`${API_BASE}/telemetry`);
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            const data = await response.json();
            setConnected(true);
            updateDashboard(data);
            return data;
        } catch (err) {
            setConnected(false);
            console.error("Telemetry fetch failed:", err.message);
            return null;
        }
    }

    async function apiPost(endpoint) {
        try {
            const response = await fetch(`${API_BASE}${endpoint}`, { method: "POST" });
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return await response.json();
        } catch (err) {
            console.error(`API call failed (${endpoint}):`, err.message);
            showAlert(`Failed to execute command: ${err.message}`, "danger");
            return null;
        }
    }

    // ===== Mission Controls =====

    window.startMission = async function () {
        elements.btnStart.disabled = true;
        const result = await apiPost("/mission/start");
        if (result) {
            showAlert("Mission started — telemetry is live", "info");
        }
        // Button states will update on next telemetry poll
        setTimeout(() => fetchTelemetry(), 300);
    };

    window.stopMission = async function () {
        elements.btnStop.disabled = true;
        const result = await apiPost("/mission/stop");
        if (result) {
            showAlert("Mission stopped", "info");
        }
        setTimeout(() => fetchTelemetry(), 300);
    };

    window.resetMission = async function () {
        const result = await apiPost("/mission/reset");
        if (result) {
            altitudeHistory = [];
            speedHistory = [];
            showAlert("Simulator reset to initial state", "info");
        }
        setTimeout(() => fetchTelemetry(), 300);
    };

    window.dismissAlert = function () {
        elements.alertBanner.classList.add("hidden");
    };

    // ===== Dashboard Update =====

    function updateDashboard(data) {
        // Update values with animation
        animateValue(elements.altitude, data.altitude, 2);
        animateValue(elements.speed, data.speed, 2);
        animateValue(elements.battery, data.battery, 2);
        animateValue(elements.heading, data.heading, 2);
        animateValue(elements.signal, data.signal_strength, 2);
        animateValue(elements.temp, data.temperature, 2);

        // Progress bars
        elements.altitudeBar.style.width = `${(data.altitude / 500) * 100}%`;
        elements.speedBar.style.width = `${(data.speed / 120) * 100}%`;
        elements.batteryBar.style.width = `${data.battery}%`;
        elements.signalBar.style.width = `${data.signal_strength}%`;
        elements.tempBar.style.width = `${(data.temperature / 50) * 100}%`;

        // Battery color coding
        if (data.battery < 15) {
            elements.batteryBar.classList.add("low");
            elements.batteryCard.classList.add("danger");
            elements.batteryCard.classList.remove("warning");
            elements.batteryRange.textContent = "CRITICAL — Return to base";
        } else if (data.battery < 30) {
            elements.batteryBar.classList.add("low");
            elements.batteryCard.classList.add("warning");
            elements.batteryCard.classList.remove("danger");
            elements.batteryRange.textContent = "Low Battery Warning";
        } else {
            elements.batteryBar.classList.remove("low");
            elements.batteryCard.classList.remove("warning", "danger");
            elements.batteryRange.textContent = data.battery > 80 ? "Full Charge" : "Normal";
        }

        // Compass
        elements.compassNeedle.style.transform =
            `translate(-50%, -100%) rotate(${data.heading}deg)`;

        // Position
        elements.lat.textContent = data.latitude.toFixed(6);
        elements.lon.textContent = data.longitude.toFixed(6);
        elements.wind.textContent = data.wind_speed.toFixed(2);

        // Mission status
        updateMissionStatus(data.mission_status);

        // Mission timer
        elements.timerValue.textContent = formatTime(data.mission_time);

        // Button states
        const isActive = data.mission_status === "Active" || data.mission_status === "Low Battery";
        elements.btnStart.disabled = isActive;
        elements.btnStop.disabled = !isActive;

        // Alerts
        checkAlerts(data);

        // History for charts
        altitudeHistory.push(data.altitude);
        speedHistory.push(data.speed);
        if (altitudeHistory.length > HISTORY_LENGTH) altitudeHistory.shift();
        if (speedHistory.length > HISTORY_LENGTH) speedHistory.shift();

        // Draw charts
        drawChart(elements.altitudeChart, altitudeHistory, "#3B82F6", 500);
        drawChart(elements.speedChart, speedHistory, "#22C55E", 120);

        previousValues = { ...data };
    }

    function updateMissionStatus(status) {
        elements.missionStatus.textContent = status;
        const badge = elements.missionBadge;
        badge.className = "status-badge";

        switch (status) {
            case "Active":
                badge.classList.add("active");
                break;
            case "Low Battery":
                badge.classList.add("warning");
                break;
            case "Returning":
                badge.classList.add("danger");
                break;
            default:
                break;
        }
    }

    function checkAlerts(data) {
        if (data.battery <= 5 && data.mission_status !== "Idle") {
            showAlert("CRITICAL: Battery at " + data.battery.toFixed(1) + "% — Returning to base", "danger");
        } else if (data.battery <= 15 && data.battery > 5 && data.mission_status !== "Idle") {
            showAlert("WARNING: Low battery — " + data.battery.toFixed(1) + "% remaining", "warning");
        } else if (data.speed > 100) {
            showAlert("CAUTION: High speed detected — " + data.speed.toFixed(1) + " km/h", "warning");
        } else if (data.temperature > 40) {
            showAlert("WARNING: High temperature — " + data.temperature.toFixed(1) + "°C", "warning");
        }
    }

    // ===== Utilities =====

    function animateValue(el, newVal, decimals) {
        const formatted = newVal.toFixed(decimals);
        if (el.textContent !== formatted) {
            el.textContent = formatted;
            el.classList.add("value-changed");
            setTimeout(() => el.classList.remove("value-changed"), 600);
        }
    }

    function formatTime(seconds) {
        const h = Math.floor(seconds / 3600);
        const m = Math.floor((seconds % 3600) / 60);
        const s = seconds % 60;
        return [h, m, s].map(v => String(v).padStart(2, "0")).join(":");
    }

    function setConnected(connected) {
        isConnected = connected;
        const dot = elements.connectionStatus.querySelector(".status-dot");
        const text = elements.connectionStatus.querySelector("span:last-child");
        const backend = elements.backendStatus;

        if (connected) {
            dot.classList.add("connected");
            text.textContent = "Connected";
            backend.textContent = "● Online";
            backend.className = "info-value status-ok";
        } else {
            dot.classList.remove("connected");
            text.textContent = "Disconnected";
            backend.textContent = "● Offline";
            backend.className = "info-value status-error";
            showAlert("Connection lost — retrying...", "danger");
        }
    }

    function showAlert(message, type) {
        elements.alertMessage.textContent = message;
        elements.alertBanner.classList.remove("hidden", "danger");
        if (type === "danger") {
            elements.alertBanner.classList.add("danger");
            elements.alertIcon.textContent = "🚨";
        } else if (type === "warning") {
            elements.alertIcon.textContent = "⚠️";
        } else {
            elements.alertIcon.textContent = "ℹ️";
            // Auto-dismiss info alerts after 3 seconds
            setTimeout(() => {
                elements.alertBanner.classList.add("hidden");
            }, 3000);
        }
    }

    // ===== Chart Drawing =====

    function drawChart(canvas, data, color, maxVal) {
        const ctx = canvas.getContext("2d");
        const dpr = window.devicePixelRatio || 1;
        const rect = canvas.getBoundingClientRect();

        canvas.width = rect.width * dpr;
        canvas.height = rect.height * dpr;
        ctx.scale(dpr, dpr);

        const w = rect.width;
        const h = rect.height;
        const padding = { top: 10, right: 10, bottom: 25, left: 45 };
        const chartW = w - padding.left - padding.right;
        const chartH = h - padding.top - padding.bottom;

        // Clear
        ctx.clearRect(0, 0, w, h);

        if (data.length < 2) return;

        // Grid lines
        ctx.strokeStyle = "rgba(255, 255, 255, 0.05)";
        ctx.lineWidth = 1;
        for (let i = 0; i <= 4; i++) {
            const y = padding.top + (chartH / 4) * i;
            ctx.beginPath();
            ctx.moveTo(padding.left, y);
            ctx.lineTo(w - padding.right, y);
            ctx.stroke();

            // Y-axis labels
            ctx.fillStyle = "rgba(255, 255, 255, 0.3)";
            ctx.font = "10px monospace";
            ctx.textAlign = "right";
            ctx.fillText(Math.round(maxVal - (maxVal / 4) * i), padding.left - 8, y + 4);
        }

        // X-axis label
        ctx.fillStyle = "rgba(255, 255, 255, 0.2)";
        ctx.font = "10px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("Time →", w / 2, h - 2);

        // Gradient fill
        const gradient = ctx.createLinearGradient(0, padding.top, 0, h - padding.bottom);
        gradient.addColorStop(0, color + "40");
        gradient.addColorStop(1, color + "00");

        // Draw area
        ctx.beginPath();
        ctx.moveTo(padding.left, padding.top + chartH);
        data.forEach((val, i) => {
            const x = padding.left + (i / (HISTORY_LENGTH - 1)) * chartW;
            const y = padding.top + chartH - (val / maxVal) * chartH;
            ctx.lineTo(x, y);
        });
        ctx.lineTo(padding.left + ((data.length - 1) / (HISTORY_LENGTH - 1)) * chartW, padding.top + chartH);
        ctx.closePath();
        ctx.fillStyle = gradient;
        ctx.fill();

        // Draw line
        ctx.beginPath();
        data.forEach((val, i) => {
            const x = padding.left + (i / (HISTORY_LENGTH - 1)) * chartW;
            const y = padding.top + chartH - (val / maxVal) * chartH;
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        });
        ctx.strokeStyle = color;
        ctx.lineWidth = 2;
        ctx.lineJoin = "round";
        ctx.stroke();

        // Last point dot
        if (data.length > 0) {
            const lastX = padding.left + ((data.length - 1) / (HISTORY_LENGTH - 1)) * chartW;
            const lastY = padding.top + chartH - (data[data.length - 1] / maxVal) * chartH;
            ctx.beginPath();
            ctx.arc(lastX, lastY, 4, 0, Math.PI * 2);
            ctx.fillStyle = color;
            ctx.fill();
            ctx.beginPath();
            ctx.arc(lastX, lastY, 7, 0, Math.PI * 2);
            ctx.strokeStyle = color + "60";
            ctx.lineWidth = 2;
            ctx.stroke();
        }
    }

    // ===== Polling Loop =====

    function startPolling() {
        fetchTelemetry();
        pollTimer = setInterval(fetchTelemetry, POLL_INTERVAL);
    }

    // ===== Initialize =====
    startPolling();

})();

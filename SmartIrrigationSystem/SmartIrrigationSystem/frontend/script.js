const $ = (id) => document.getElementById(id);
let chart;

function showMessage(text, isError = false) {
  $("message").textContent = text;
  $("message").style.color = isError ? "#b42318" : "#176b43";
}

async function api(url, options = {}) {
  const response = await fetch(url, {
    headers: {"Content-Type": "application/json"},
    ...options
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || data.message || "Request failed");
  return data;
}

function renderChart(rows) {
  const labels = rows.map(r => new Date(r.timestamp).toLocaleTimeString());
  const values = rows.map(r => Number(r.moisture));
  if (!window.Chart) return;
  if (chart) chart.destroy();
  chart = new Chart($("moistureChart"), {
    type: "line",
    data: {labels, datasets: [{label: "Soil moisture (%)", data: values, borderColor: "#198754", backgroundColor: "rgba(25,135,84,.12)", fill: true, tension: .3}]},
    options: {responsive: true, plugins: {legend: {display: false}}, scales: {y: {min: 0, max: 100}}}
  });
}

function renderHistory(rows) {
  const body = $("historyBody");
  if (!rows.length) {
    body.innerHTML = '<tr><td colspan="6">No saved readings yet.</td></tr>';
    return;
  }
  body.innerHTML = rows.slice(-12).reverse().map(r => `
    <tr>
      <td>${new Date(r.timestamp).toLocaleString()}</td>
      <td>${Number(r.moisture).toFixed(1)}%</td>
      <td>${Number(r.temperature).toFixed(1)} °C</td>
      <td>${Number(r.humidity).toFixed(1)}%</td>
      <td>${r.irrigation_required ? "Required" : "Not required"}</td>
      <td>${r.pump_status || "--"}</td>
    </tr>`).join("");
}

async function refreshDashboard() {
  try {
    const status = await api("/api/status");
    $("connectionDot").classList.add("online");
    $("connectionText").textContent = status.database_connected ? "Connected" : "API connected · DB offline";
    $("modePill").textContent = status.mode;
    $("pumpStatus").textContent = status.pump_status;
    $("pumpStatus").className = status.pump_status === "ON" ? "pump-on" : "pump-off";
    $("lastSeen").textContent = status.last_seen ? new Date(status.last_seen).toLocaleString() : "Waiting for ESP32";

    if (status.latest) {
      $("moisture").textContent = `${status.latest.moisture}%`;
      $("temperature").textContent = `${status.latest.temperature}°`;
      $("humidity").textContent = `${status.latest.humidity}%`;
      $("prediction").textContent = status.latest.irrigation_required ? "Required" : "Not required";
    }

    const history = await api("/api/history");
    renderHistory(history.history || []);
    renderChart(history.history || []);
  } catch (error) {
    $("connectionDot").classList.remove("online");
    $("connectionText").textContent = "Backend unavailable";
    showMessage(error.message, true);
  }
}

async function setManualPump(status) {
  try {
    await api("/api/manual-control", {method: "POST", body: JSON.stringify({pump_status: status})});
    showMessage(`Manual pump command set to ${status}.`);
    await refreshDashboard();
  } catch (error) { showMessage(error.message, true); }
}

$("pumpOn").addEventListener("click", () => setManualPump("ON"));
$("pumpOff").addEventListener("click", () => setManualPump("OFF"));
$("autoMode").addEventListener("click", async () => {
  try {
    await api("/api/auto-mode", {method: "POST", body: "{}"});
    showMessage("Automatic mode enabled. Waiting for the next sensor reading.");
    await refreshDashboard();
  } catch (error) { showMessage(error.message, true); }
});
$("refresh").addEventListener("click", refreshDashboard);
refreshDashboard();
setInterval(refreshDashboard, 5000);

const fetchJson = async (url) => {
  const res = await fetch(url);
  return res.json();
};

const renderCurrent = async () => {
  const target = document.getElementById("homeCurrent");
  if (!target) return;
  const data = await fetchJson("/schedule/api/current/");
  if (!data || !data.data) {
    target.innerHTML = "<p class='muted'>No current block.</p>";
    return;
  }
  target.innerHTML = `<strong>${data.data.title}</strong><div class='muted'>${data.data.start} - ${data.data.end}</div>`;
};

const renderBreakdown = async () => {
  const target = document.getElementById("homeBreakdown");
  if (!target) return;
  const data = await fetchJson("/stats/api/activity-breakdown/?period=week");
  if (!data.data || !data.data.length) {
    target.innerHTML = "<p class='muted'>No activity data yet.</p>";
    return;
  }
  target.innerHTML = data.data
    .map((item) => `<div class="stat-item"><span>${item.name}</span><strong>${Math.round(item.value / 60)}h</strong></div>`)
    .join("");
};

const renderTrend = async () => {
  const target = document.getElementById("homeTrend");
  if (!target) return;
  const data = await fetchJson("/stats/api/daily-stats/?period=week");
  if (!data.data || !data.data.length) {
    target.innerHTML = "<p class='muted'>No trend data.</p>";
    return;
  }
  target.innerHTML = data.data
    .map((day) => `<div class="trend-row"><span class="muted">${day.date}</span><strong>${Math.round(day.value / 60)}h</strong></div>`)
    .join("");
};

document.addEventListener("DOMContentLoaded", async () => {
  await renderCurrent();
  await renderBreakdown();
  await renderTrend();
});

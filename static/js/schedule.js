const getCookie = (name) => {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(";").shift();
  return "";
};

const selectedIds = () => Array.from(document.querySelectorAll(".block-checkbox:checked")).map((el) => el.value);

const postAction = async (url, body) => {
  const response = await fetch(url, {
    method: "POST",
    headers: {
      "X-Requested-With": "XMLHttpRequest",
      "X-CSRFToken": getCookie("csrftoken"),
      "Content-Type": "application/x-www-form-urlencoded",
    },
    body,
  });
  if (!response.ok) {
    throw new Error("Request failed");
  }
  return response.json();
};

const runShift = async (delta) => {
  const ids = selectedIds();
  if (!ids.length) return;
  const body = new URLSearchParams();
  ids.forEach((id) => body.append("block_ids[]", id));
  body.append("delta_minutes", delta);
  await postAction("/schedule/block/batch-shift/", body);
  window.location.reload();
};

const runDelete = async () => {
  const ids = selectedIds();
  if (!ids.length) return;
  const body = new URLSearchParams();
  ids.forEach((id) => body.append("block_ids[]", id));
  await postAction("/schedule/block/batch-delete/", body);
  window.location.reload();
};

const moveBlock = async (blockId, newStart) => {
  const body = new URLSearchParams();
  body.append("start_time_minutes", newStart);
  await postAction(`/schedule/block/${blockId}/move/`, body);
  window.location.reload();
};

const insertGap = async (dateValue, startValue, deltaValue) => {
  const body = new URLSearchParams();
  body.append("date", dateValue);
  body.append("start_time_minutes", startValue);
  body.append("delta_minutes", deltaValue);
  await postAction("/schedule/gap/insert/", body);
  window.location.reload();
};

document.addEventListener("DOMContentLoaded", () => {
  const selectAll = document.getElementById("selectAll");
  if (selectAll) {
    selectAll.addEventListener("change", (event) => {
      document.querySelectorAll(".block-checkbox").forEach((box) => {
        box.checked = event.target.checked;
      });
    });
  }

  document.querySelectorAll("[data-shift]").forEach((button) => {
    button.addEventListener("click", async () => {
      const value = button.dataset.shift;
      if (value === "custom") {
        const custom = document.getElementById("customShift");
        if (custom && custom.value) {
          await runShift(parseInt(custom.value, 10));
        }
        return;
      }
      await runShift(parseInt(value, 10));
    });
  });

  const deleteBtn = document.querySelector("[data-delete]");
  if (deleteBtn) {
    deleteBtn.addEventListener("click", async () => {
      await runDelete();
    });
  }

  const gapBtn = document.querySelector("[data-gap]");
  if (gapBtn) {
    gapBtn.addEventListener("click", async () => {
      const start = document.getElementById("gapStart");
      const minutes = document.getElementById("gapMinutes");
      const dateValue = document.querySelector(".timeline")?.dataset?.date;
      if (!start || !minutes || !dateValue) return;
      if (!start.value || !minutes.value) return;
      await insertGap(dateValue, start.value, minutes.value);
    });
  }

  document.querySelectorAll("[data-move]").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const row = event.target.closest(".block-row");
      if (!row) return;
      const blockId = row.dataset.blockId;
      const start = parseInt(row.dataset.start, 10);
      const delta = parseInt(button.dataset.move, 10);
      await moveBlock(blockId, start + delta);
    });
  });

  let draggedId = null;
  document.querySelectorAll(".block-row").forEach((row) => {
    row.addEventListener("dragstart", () => {
      draggedId = row.dataset.blockId;
      row.classList.add("dragging");
    });

    row.addEventListener("dragend", () => {
      row.classList.remove("dragging");
      draggedId = null;
    });

    row.addEventListener("dragover", (event) => {
      event.preventDefault();
      row.classList.add("drop-target");
    });

    row.addEventListener("dragleave", () => {
      row.classList.remove("drop-target");
    });

    row.addEventListener("drop", async () => {
      row.classList.remove("drop-target");
      if (!draggedId || draggedId === row.dataset.blockId) return;
      const targetStart = row.dataset.start;
      await moveBlock(draggedId, targetStart);
    });
  });

  const timeline = document.querySelector(".timeline");
  const currentEl = document.getElementById("currentActivity");
  const notificationsEl = document.getElementById("notifications");
  if (timeline && currentEl && notificationsEl) {
    const scheduleDate = timeline.dataset.date;
    const blocks = Array.from(document.querySelectorAll(".block-row")).map((row) => ({
      id: row.dataset.blockId,
      title: row.dataset.title,
      start: parseInt(row.dataset.start, 10),
      end: parseInt(row.dataset.end, 10),
    }));

    const updatePanels = () => {
      const now = new Date();
      const today = now.toISOString().slice(0, 10);
      if (scheduleDate !== today) {
        currentEl.innerHTML = "<p class='muted'>Current activity is only shown for today.</p>";
        notificationsEl.innerHTML = "<p class='muted'>Notifications are only shown for today.</p>";
        return;
      }

      const minutesNow = now.getHours() * 60 + now.getMinutes();
      const current = blocks.find((block) => block.start <= minutesNow && block.end > minutesNow);
      if (current) {
        currentEl.innerHTML = `<strong>${current.title}</strong><span class='muted'>${minutesNow - current.start} min in</span>`;
      } else {
        currentEl.innerHTML = "<p class='muted'>No current block.</p>";
      }

      const upcoming = blocks
        .filter((block) => block.start > minutesNow && block.start - minutesNow <= 30)
        .sort((a, b) => a.start - b.start);

      if (!upcoming.length) {
        notificationsEl.innerHTML = "<p class='muted'>No upcoming notifications.</p>";
        return;
      }

      notificationsEl.innerHTML = upcoming
        .map((block) => {
          const minutesAway = block.start - minutesNow;
          return `<div class='notification-item'>${block.title} starts in ${minutesAway} min</div>`;
        })
        .join("");
    };

    updatePanels();
    setInterval(updatePanels, 60000);
  }
});

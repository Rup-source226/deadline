// static/app.js

// Format time difference
function formatDiff(ms) {
  if (ms <= 0) return "Due now";
  const sec = Math.floor(ms / 1000);
  const days = Math.floor(sec / 86400);
  const hours = Math.floor((sec % 86400) / 3600);
  const minutes = Math.floor((sec % 3600) / 60);
  const parts = [];
  if (days) parts.push(`${days}d`);
  if (hours) parts.push(`${hours}h`);
  if (minutes) parts.push(`${minutes}m`);
  if (!parts.length) parts.push(`${sec % 60}s`);
  return parts.join(" ");
}

function initCountdowns() {
  const cards = document.querySelectorAll(".countdown");
  function tick() {
    const now = new Date();
    cards.forEach(card => {
      const dueStr = card.dataset.due.replace(" ", "T");
      const due = new Date(dueStr);
      const diff = due - now;
      const el = card.querySelector(".time-left");
      if (el) el.textContent = formatDiff(diff);
      // Urgency glow
      if (diff <= 3600000 && diff > 0) {
        card.classList.add("urgent");
      } else {
        card.classList.remove("urgent");
      }
    });
  }
  tick();
  setInterval(tick, 1000);
}

async function enableNotifications() {
  if (!("Notification" in window)) {
    alert("Notifications are not supported in this browser.");
    return;
  }
  const perm = await Notification.requestPermission();
  if (perm !== "granted") {
    alert("Notifications not enabled.");
    return;
  }
  scheduleNotifications();
}

function scheduleNotifications() {
  fetch("/api/upcoming")
    .then(r => r.json())
    .then(items => {
      const now = Date.now();
      items.forEach(item => {
        const due = new Date(item.due_at.replace(" ", "T")).getTime();
        const reminders = [
          { label: "24 hours", offset: 24 * 60 * 60 * 1000 },
          { label: "1 hour", offset: 60 * 60 * 1000 },
          { label: "10 minutes", offset: 10 * 60 * 1000 },
        ];
        reminders.forEach(rm => {
          const when = due - rm.offset - now;
          if (when > 0) {
            setTimeout(() => {
              new Notification("Deadline reminder", {
                body: `${item.title} (${item.course}) due in ${rm.label}`,
              });
            }, when);
          }
        });
      });
    })
    .catch(() => {});
}

// Hover tilt effect
function initHoverTilt() {
  document.querySelectorAll(".hover-tilt").forEach(card => {
    card.addEventListener("mousemove", (e) => {
      const rect = card.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const rx = ((y / rect.height) - 0.5) * -6;
      const ry = ((x / rect.width) - 0.5) * 6;
      card.style.transform = `translateY(-4px) rotateX(${rx}deg) rotateY(${ry}deg)`;
    });
    card.addEventListener("mouseleave", () => {
      card.style.transform = "";
    });
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initCountdowns();
  initHoverTilt();
  const btn = document.getElementById("enable-notifs");
  if (btn) btn.addEventListener("click", enableNotifications);
});
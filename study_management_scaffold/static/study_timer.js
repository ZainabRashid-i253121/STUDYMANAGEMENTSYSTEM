(() => {
  const localDate = () => {
    const now = new Date();
    return [
      now.getFullYear(),
      String(now.getMonth() + 1).padStart(2, "0"),
      String(now.getDate()).padStart(2, "0"),
    ].join("-");
  };

  document.querySelectorAll("form[data-start-study-timer]").forEach((form) => {
    form.addEventListener("submit", () => {
      const dateField = form.querySelector("[data-study-timer-local-date]");
      if (dateField) dateField.value = localDate();
    });
  });

  const clocks = Array.from(document.querySelectorAll("[data-study-timer-clock]"));
  const clientStartedAt = Date.now();
  clocks.forEach((clock) => {
    clock.dataset.baseElapsedMs = clock.dataset.elapsedMs || "0";
  });
  const renderClocks = () => {
    const now = Date.now();
    clocks.forEach((clock) => {
      let elapsed = Number(clock.dataset.baseElapsedMs || 0);
      if (clock.dataset.running === "true") {
        elapsed += Math.max(0, now - clientStartedAt);
      }
      const seconds = Math.floor(elapsed / 1000);
      const hours = Math.floor(seconds / 3600);
      const minutes = Math.floor((seconds % 3600) / 60);
      const remainingSeconds = seconds % 60;
      clock.textContent = [hours, minutes, remainingSeconds]
        .map((part) => String(part).padStart(2, "0"))
        .join(":");
    });
  };
  renderClocks();
  if (clocks.some((clock) => clock.dataset.running === "true")) {
    window.setInterval(renderClocks, 1000);
  }
})();

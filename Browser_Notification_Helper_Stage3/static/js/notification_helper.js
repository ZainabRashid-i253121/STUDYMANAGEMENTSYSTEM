/**
 * Browser Notification Helper (FR-14)
 * Stage 3 Skeleton — Minimal vanilla ES6 client helper with zero external libraries.
 * Coordinates browser Web Notifications API, in-app fallback alerts, and server /ack reporting.
 */
(function () {
  "use strict";

  const NotificationHelper = {
    pollTimerId: null,
    pollIntervalMs: 30000,
    endpoints: {
      due: "/notifications/due",
      ackTemplate: "/notifications/{id}/ack",
      dismissSkippedTemplate: "/notifications/skipped/{id}/dismiss"
    },

    init(config) {
      if (config && typeof config.pollIntervalMs === "number") {
        this.pollIntervalMs = config.pollIntervalMs;
      }
      this.bindPermissionButton();
      this.updatePermissionBanner();
      this.startPolling();
    },

    isSupported() {
      return typeof window !== "undefined" && "Notification" in window;
    },

    bindPermissionButton() {
      const enableBtn = document.getElementById("sms-enable-notifications-btn");
      if (!enableBtn) return;

      enableBtn.addEventListener("click", async () => {
        if (!this.isSupported()) {
          this.updatePermissionBanner();
          return;
        }
        try {
          await window.Notification.requestPermission();
        } finally {
          this.updatePermissionBanner();
        }
      });
    },

    updatePermissionBanner() {
      const banner = document.getElementById("sms-notification-permission-banner");
      if (!banner) return;

      if (!this.isSupported() || window.Notification.permission === "granted") {
        banner.hidden = true;
        return;
      }
      banner.hidden = false;
    },

    startPolling() {
      this.pollDueNotifications();
      this.pollTimerId = window.setInterval(() => {
        this.pollDueNotifications();
      }, this.pollIntervalMs);
    },

    stopPolling() {
      if (this.pollTimerId !== null) {
        window.clearInterval(this.pollTimerId);
        this.pollTimerId = null;
      }
    },

    async pollDueNotifications() {
      try {
        const response = await fetch(this.endpoints.due, {
          method: "GET",
          headers: { Accept: "application/json" },
          credentials: "same-origin"
        });

        if (response.status === 401) {
          this.stopPolling();
          return;
        }
        if (!response.ok) return;

        const data = await response.json();
        (data.skipped_notices || []).forEach((notice) => this.renderSkippedNotice(notice));
        for (const item of data.due_notifications || []) {
          await this.deliverDueNotification(item);
        }
      } catch (_err) {
        // Network error during local polling; next interval will retry.
      }
    },

    async deliverDueNotification(item) {
      // TODO (Stage 4): Add cross-tab localStorage claim lock to prevent duplicate popups.
      if (this.isSupported() && window.Notification.permission === "granted") {
        try {
          const notif = new window.Notification(item.title, {
            body: item.body,
            tag: `sms-reminder-${item.reminder_id}`
          });
          notif.onclick = () => {
            window.focus();
            if (item.target_url) window.location.assign(item.target_url);
          };
          await this.sendAck(item.reminder_id, "DELIVERED", "BROWSER_NOTIFICATION", null);
          return;
        } catch (_err) {
          this.renderFallbackAlert(item);
          await this.sendAck(item.reminder_id, "FAILED", "IN_APP_FALLBACK", "DISPLAY_EXCEPTION");
          return;
        }
      }

      const reason = !this.isSupported()
        ? "API_UNSUPPORTED"
        : window.Notification.permission === "denied"
          ? "PERMISSION_DENIED"
          : "PERMISSION_DEFAULT";

      this.renderFallbackAlert(item);
      await this.sendAck(item.reminder_id, "FAILED", "IN_APP_FALLBACK", reason);
    },

    renderFallbackAlert(item) {
      // TODO (Stage 4): Append accessible alert card into #sms-in-app-notification-region.
      const region = document.getElementById("sms-in-app-notification-region");
      if (!region) return;
      const card = document.createElement("div");
      card.setAttribute("role", "status");
      card.textContent = `${item.title} — ${item.body}`;
      region.appendChild(card);
    },

    renderSkippedNotice(notice) {
      // TODO (Stage 4): Render dismissible missed-reminder notice with POST dismiss hook.
      const region = document.getElementById("sms-in-app-notification-region");
      if (!region) return;
      const card = document.createElement("div");
      card.setAttribute("role", "alert");
      card.textContent = notice.message;
      region.appendChild(card);
    },

    async sendAck(reminderId, status, channel, failureReason) {
      const url = this.endpoints.ackTemplate.replace("{id}", String(reminderId));
      await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json"
        },
        credentials: "same-origin",
        body: JSON.stringify({
          status: status,
          channel: channel,
          failure_reason: failureReason
        })
      });
    }
  };

  window.SMSNotificationHelper = NotificationHelper;
  document.addEventListener("DOMContentLoaded", () => {
    NotificationHelper.init();
  });
})();

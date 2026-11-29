function requestNotificationPermission() {
    if (!("Notification" in window)) {
        alert("This browser does not support desktop notifications.");
        return;
    }
    Notification.requestPermission().then(function (permission) {
        if (permission === "granted") {
            document.getElementById('notif-banner').style.display = 'none';
            new Notification("Notifications Enabled!");
        }
    });
}

document.addEventListener("DOMContentLoaded", function() {
    if ("Notification" in window && Notification.permission === "default") {
        document.getElementById('notif-banner').style.display = 'block';
    }
});
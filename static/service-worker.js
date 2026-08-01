// ============================================
// JungAngGoa 서비스 워커
// 브라우저(앱)를 완전히 꺼둔 상태에서도 이 파일이 백그라운드에서 살아있다가
// 서버가 보낸 push 이벤트를 받으면 시스템 알림을 띄워준다.
// ============================================

// 'push' 이벤트: 서버(utils/push_sender.py)가 실제로 알림을 발송했을 때 발생
self.addEventListener("push", (event) => {
    let payload = { title: "JungAngGoa", body: "새 알림이 있어요.", url: "/" };

    // 서버에서 JSON 형태로 { title, body, url }을 보내주므로 그대로 파싱
    if (event.data) {
        try {
            payload = event.data.json();
        } catch (e) {
            payload.body = event.data.text();
        }
    }

    const options = {
        body: payload.body,
        icon: "/static/images/icon-192.png",
        badge: "/static/images/icon-192.png",
        data: { url: payload.url || "/" },
    };

    event.waitUntil(self.registration.showNotification(payload.title, options));
});

// 알림을 클릭했을 때: 이미 열려 있는 탭이 있으면 그 탭으로 포커스,
// 없으면 새 탭으로 앱(대시보드 등)을 연다.
self.addEventListener("notificationclick", (event) => {
    event.notification.close();
    const targetUrl = event.notification.data?.url || "/";

    event.waitUntil(
        clients.matchAll({ type: "window", includeUncontrolled: true }).then((clientList) => {
            for (const client of clientList) {
                if (client.url.includes(targetUrl) && "focus" in client) {
                    return client.focus();
                }
            }
            if (clients.openWindow) {
                return clients.openWindow(targetUrl);
            }
        })
    );
});

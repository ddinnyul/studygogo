// ============================================
// JungAngGoa 푸시 알림 구독 스크립트
// 서비스 워커를 등록하고, 사용자의 알림 허용을 받아
// 서버(/push/subscribe)에 구독 정보를 전달한다.
// 로그인한 페이지에서만 실행되도록 base.html에서 조건부로 로드한다.
// ============================================

// base64url로 인코딩된 VAPID 공개키를 PushManager가 요구하는
// Uint8Array 형식으로 변환하는 표준 변환 함수 (Web Push 스펙 공식 예제 기반)
function urlBase64ToUint8Array(base64String) {
    const padding = "=".repeat((4 - (base64String.length % 4)) % 4);
    const base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/");
    const rawData = atob(base64);
    const outputArray = new Uint8Array(rawData.length);
    for (let i = 0; i < rawData.length; i++) {
        outputArray[i] = rawData.charCodeAt(i);
    }
    return outputArray;
}

async function setupPushNotifications() {
    // 브라우저가 서비스 워커/푸시를 지원하지 않으면 조용히 종료 (구형 브라우저 대응)
    if (!("serviceWorker" in navigator) || !("PushManager" in window)) {
        console.log("이 브라우저는 푸시 알림을 지원하지 않습니다.");
        return;
    }

    try {
        const registration = await navigator.serviceWorker.register("/static/service-worker.js");

        // 사용자에게 알림 권한을 요청 (이미 허용/거부했으면 창이 뜨지 않고 바로 결과 반환)
        const permission = await Notification.requestPermission();
        if (permission !== "granted") {
            console.log("알림 권한이 허용되지 않았습니다.");
            return;
        }

        // 서버에서 VAPID 공개키를 받아온다
        const keyResponse = await fetch("/push/vapid-public-key");
        const { publicKey } = await keyResponse.json();

        if (!publicKey) {
            console.log("서버에 VAPID 키가 설정되어 있지 않아 푸시 구독을 건너뜁니다.");
            return;
        }

        // 이미 구독 중이면 재사용, 아니면 새로 구독
        let subscription = await registration.pushManager.getSubscription();
        if (!subscription) {
            subscription = await registration.pushManager.subscribe({
                userVisibleOnly: true, // 반드시 사용자에게 보이는 알림만 사용한다는 약속 (스펙 필수 옵션)
                applicationServerKey: urlBase64ToUint8Array(publicKey),
            });
        }

        // 구독 정보를 서버에 저장 (이후 서버가 이 정보로 알림을 발송)
        await fetch("/push/subscribe", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(subscription.toJSON()),
        });

        console.log("푸시 알림 구독이 완료되었습니다.");
    } catch (error) {
        console.error("푸시 알림 설정 중 오류:", error);
    }
}

setupPushNotifications();

// 닉네임 클릭 시 프로필 정보 모달을 띄우는 공통 스크립트.
// 친구 목록 페이지, 그룹 상세 페이지 양쪽에서 함께 사용한다.

document.addEventListener("DOMContentLoaded", () => {
    const modalElement = document.getElementById("profileModal");
    if (!modalElement) {
        return; // 모달이 없는 페이지(로그인 전 등)에서는 아무것도 하지 않음
    }

    const bsModal = new bootstrap.Modal(modalElement);

    const nicknameEl = document.getElementById("profileModalNickname");
    const usernameEl = document.getElementById("profileModalUsername");
    const todayEl = document.getElementById("profileModalToday");
    const weekEl = document.getElementById("profileModalWeek");
    const monthEl = document.getElementById("profileModalMonth");
    const streakEl = document.getElementById("profileModalStreak");
    const errorEl = document.getElementById("profileModalError");

    // 초 단위를 "N시간 M분" 형태로 간단히 변환하는 함수
    function formatSeconds(seconds) {
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);

        if (hours > 0) {
            return `${hours}시간 ${minutes}분`;
        }
        if (minutes > 0) {
            return `${minutes}분`;
        }
        return "0분";
    }

    // 화면에 있는 모든 ".profile-link" 요소에 클릭 이벤트를 연결
    document.querySelectorAll(".profile-link").forEach((el) => {
        el.addEventListener("click", async () => {
            const userId = el.dataset.userId;

            // 모달을 먼저 열고 로딩 상태로 초기화
            nicknameEl.textContent = "불러오는 중...";
            usernameEl.textContent = "";
            todayEl.textContent = "-";
            weekEl.textContent = "-";
            monthEl.textContent = "-";
            streakEl.textContent = "-";
            errorEl.style.display = "none";
            bsModal.show();

            try {
                const response = await fetch(`/friends/${userId}/info`);

                if (!response.ok) {
                    nicknameEl.textContent = "정보 없음";
                    errorEl.style.display = "block";
                    return;
                }

                const data = await response.json();

                nicknameEl.textContent = data.nickname;
                usernameEl.textContent = `@${data.username}`;
                todayEl.textContent = formatSeconds(data.today_seconds);
                weekEl.textContent = formatSeconds(data.week_seconds);
                monthEl.textContent = formatSeconds(data.month_seconds);
                streakEl.textContent = `${data.streak}일`;
            } catch (error) {
                console.error("프로필 정보 조회 실패:", error);
                nicknameEl.textContent = "오류가 발생했습니다";
                errorEl.style.display = "block";
            }
        });
    });
});
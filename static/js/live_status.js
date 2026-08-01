// 친구 목록 / 그룹 멤버 목록에서 '실시간 공부 중' 상태를 표시하는 공통 스크립트.
// data-user-id를 가진 .study-status-badge 요소들을 찾아서 5초마다 상태를 갱신한다.

document.addEventListener("DOMContentLoaded", () => {
    const badges = document.querySelectorAll(".study-status-badge");

    // 이 기능이 필요 없는 페이지에서는 아무것도 하지 않음
    if (badges.length === 0) {
        return;
    }

    // {user_id: badge 엘리먼트} 형태로 매핑해두면 갱신할 때 빠르게 찾을 수 있음
    const idToBadge = {};
    badges.forEach((badge) => {
        idToBadge[badge.dataset.userId] = badge;
    });
    const ids = Object.keys(idToBadge);

    // 상태에 따라 배지 내용을 채우거나 비우는 함수
    // 상태에 따라 배지 내용을 채우거나 비우는 함수
    function renderBadge(badge, info) {
        const isCompact = badge.classList.contains("study-status-badge-compact");

        if (info && info.studying) {
            if (isCompact) {
                // 좁은 공간(그룹 랭킹 줄)에서는 점만 표시하고,
                // 과목명은 title 속성(마우스 올리면 보이는 툴팁)으로만 제공
                badge.innerHTML = `<span class="live-dot"></span>`;
                badge.title = `${info.subject_name} 공부중`;
            } else {
                badge.innerHTML = `<span class="live-dot"></span>${info.subject_name} 공부중`;
                badge.title = "";
            }
            badge.classList.add("study-status-active");
        } else {
            badge.innerHTML = "";
            badge.title = "";
            badge.classList.remove("study-status-active");
        }
    }

    // 서버에 현재 상태를 물어보고 화면을 갱신하는 함수
    async function refreshStatus() {
        try {
            const response = await fetch(`/friends/status?ids=${ids.join(",")}`);
            const data = await response.json();

            ids.forEach((id) => {
                renderBadge(idToBadge[id], data.status[id]);
            });
        } catch (error) {
            // 폴링 실패는 조용히 무시하고 다음 주기에 다시 시도
            console.error("실시간 상태 조회 실패:", error);
        }
    }

    refreshStatus(); // 페이지 로드 직후 한 번 즉시 확인
    setInterval(refreshStatus, 5000); // 이후 5초마다 갱신
});
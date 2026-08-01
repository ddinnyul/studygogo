// ============================================
// JungAngGoa 공부 타이머 스크립트
// 서버에 저장된 start_time을 기준으로 화면 타이머를 계산한다.
// (새로고침해도 시간이 유지되도록 하기 위함)
// ============================================

// 화면 요소들을 미리 찾아둠
const startBtn = document.getElementById("start-btn");
const stopBtn = document.getElementById("stop-btn");
const timerDisplay = document.getElementById("timer-display");
const subjectSelect = document.getElementById("subject-select");
const studyTitle = document.getElementById("study-title");
const studySubtitle = document.getElementById("study-subtitle");
// 오늘/주간/월간 통계 카드 요소
const todayTimeEl = document.getElementById("today-time");
const weekTimeEl = document.getElementById("week-time");
const monthTimeEl = document.getElementById("month-time");
// setInterval의 id를 저장해둘 변수 (나중에 clearInterval로 멈추기 위함)
let timerIntervalId = null;
// 공부 시작 시각(Date 객체)을 저장해둘 변수
let studyStartTime = null;

// ---- 6시간 자동 확인(check-in) 관련 설정 ----
const CHECK_IN_THRESHOLD_MS = 6 * 60 * 60 * 1000; // 6시간마다 확인
const CHECK_IN_TIMEOUT_MS = 5 * 60 * 1000; // 5분 안에 응답 없으면 자동 종료

let lastCheckInElapsedMs = 0; // 마지막으로 "예"를 누른 시점까지의 누적 공부 시간(ms)
let checkInPromptActive = false; // 지금 확인 창이 떠 있는지 여부
let checkInTimeoutId = null; // 5분 타임아웃의 id
let checkInCountdownIntervalId = null; // 카운트다운 표시용 interval id


/**
 * 초 단위 숫자를 "00:00:00" 형태의 문자열로 바꾸는 함수.
 * 예: 65초 -> "00:01:05"
 */
function formatTime(totalSeconds) {
    const hours = Math.floor(totalSeconds / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const seconds = Math.floor(totalSeconds % 60);

    // padStart(2, "0")는 한 자리 숫자 앞에 0을 붙여 두 자리로 만든다 (예: 5 -> "05")
    return [hours, minutes, seconds]
        .map((num) => String(num).padStart(2, "0"))
        .join(":");
}

/**
 * 초 단위 숫자를 "N시간 N분 N초" 형태로 바꾸는 함수.
 * 서버의 utils/formatters.py의 format_duration과 동일한 표기 규칙을 따른다.
 */
function formatSecondsToKorean(totalSeconds) {
    totalSeconds = Math.floor(totalSeconds);

    if (totalSeconds <= 0) return "0초";

    const hours = Math.floor(totalSeconds / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const seconds = totalSeconds % 60;

    if (hours > 0) return `${hours}시간 ${minutes}분 ${seconds}초`;
    if (minutes > 0) return `${minutes}분 ${seconds}초`;
    return `${seconds}초`;
}

/**
 * 1초마다 실행되어 화면의 타이머 숫자와
 * 오늘/주간/월간 통계, 목표 달성률을 함께 업데이트하는 함수.
 * 6시간이 지났는지도 여기서 함께 확인한다.
 */
function updateTimerDisplay() {
    if (studyStartTime === null) return;

    const now = new Date();
    const elapsedSeconds = (now - studyStartTime) / 1000;

    timerDisplay.textContent = formatTime(elapsedSeconds);

    const todayBase = Number(todayTimeEl.dataset.baseSeconds);
    const weekBase = Number(weekTimeEl.dataset.baseSeconds);
    const monthBase = Number(monthTimeEl.dataset.baseSeconds);

    const currentTodaySeconds = todayBase + elapsedSeconds;

    todayTimeEl.textContent = formatSecondsToKorean(currentTodaySeconds);
    weekTimeEl.textContent = formatSecondsToKorean(weekBase + elapsedSeconds);
    monthTimeEl.textContent = formatSecondsToKorean(monthBase + elapsedSeconds);

    // 목표 달성률 실시간 반영 (목표가 설정되어 있을 때만)
    const achievementBar = document.getElementById("achievement-bar");
    const achievementText = document.getElementById("achievement-text");

    if (achievementBar) {
        const targetSeconds = Number(achievementBar.dataset.targetSeconds);
        let rate = Math.round((currentTodaySeconds / targetSeconds) * 100);
        rate = Math.min(rate, 100); // 100% 초과 방지

        achievementBar.style.width = `${rate}%`;
        achievementText.textContent = `${rate}% 달성`;
    }

    // 6시간 이상 연속 공부 중이고, 아직 확인 창을 안 띄웠다면 확인 창을 띄운다.
    const elapsedMs = now - studyStartTime;
    if (!checkInPromptActive && elapsedMs - lastCheckInElapsedMs >= CHECK_IN_THRESHOLD_MS) {
        showCheckInPrompt();
    }
}


/**
 * 화면을 "공부 진행 중" 상태로 바꾸는 함수.
 * 버튼 전환, 타이머 표시, 과목 선택 비활성화 등을 처리한다.
 */
function switchToOngoingUI(subjectName) {
    startBtn.classList.add("d-none");
    stopBtn.classList.remove("d-none");
    timerDisplay.classList.remove("d-none");
    subjectSelect.disabled = true;

    studyTitle.textContent = `"${subjectName}" 공부 중입니다`;
    studySubtitle.textContent = "집중하고 있는 당신을 응원합니다!";
}


/**
 * 화면을 "공부 대기" 상태(초기 상태)로 되돌리는 함수.
 */
function switchToIdleUI() {
    startBtn.classList.remove("d-none");
    stopBtn.classList.add("d-none");
    timerDisplay.classList.add("d-none");
    subjectSelect.disabled = false;

    studyTitle.textContent = "지금 공부를 시작해볼까요?";
    studySubtitle.textContent = "과목을 선택하고 타이머를 시작하세요.";

    // 진행 중이던 interval을 멈춤
    if (timerIntervalId !== null) {
        clearInterval(timerIntervalId);
        timerIntervalId = null;
    }
    studyStartTime = null;

    // 6시간 확인 관련 상태도 함께 초기화
    clearCheckInTimers();
    checkInPromptActive = false;
    lastCheckInElapsedMs = 0;
}


/**
 * 타이머를 시작하는 함수 (화면 표시 + 1초마다 업데이트하는 interval 등록).
 * start_time 문자열을 받아서 Date 객체로 변환한다.
 */
function beginTimerFrom(startTimeString) {
    // SQLite에 저장된 "YYYY-MM-DD HH:MM:SS.ffffff" 형태 문자열을
    // JavaScript Date가 인식할 수 있는 형태로 변환
    studyStartTime = new Date(startTimeString.replace(" ", "T"));

    updateTimerDisplay();
    timerIntervalId = setInterval(updateTimerDisplay, 1000);
}


// ---- 6시간 자동 확인(check-in) 관련 함수들 ----

/**
 * 브라우저 알림 권한을 요청하는 함수. 페이지 로드 시 한 번 호출한다.
 * 사용자가 거부해도 앱은 정상 동작하며, 그 경우 확인은 페이지 내 모달로만 표시된다.
 */
function requestNotificationPermission() {
    if ("Notification" in window && Notification.permission === "default") {
        Notification.requestPermission();
    }
}

/**
 * 6시간 연속 공부 시 "아직 계신가요?" 확인을 띄우는 함수.
 * 가능하면 브라우저 알림도 함께 띄우고, 항상 페이지 내 모달을 띄운다.
 */
function showCheckInPrompt() {
    checkInPromptActive = true;

    // 알림 API를 지원하고, 권한이 허용됐고, 지금 이 탭을 보고 있지 않을 때만 알림을 띄운다
    // (탭을 보고 있으면 모달만으로 충분하므로 알림까지 띄우면 오히려 방해가 됨)
    if ("Notification" in window && Notification.permission === "granted" && document.hidden) {
        const notification = new Notification("아직 공부 중이신가요?", {
            body: "StudyFlow 타이머가 6시간 넘게 켜져 있어요. 확인해주세요!",
        });
        notification.onclick = () => {
            window.focus();
        };
    }

    const modalElement = document.getElementById("checkInModal");
    if (!modalElement) return;

    const bsModal = new bootstrap.Modal(modalElement, { backdrop: "static", keyboard: false });
    bsModal.show();

    startCheckInCountdown();
}

/**
 * 확인 모달의 "5분 카운트다운" 텍스트를 1초마다 갱신하고,
 * 5분이 지나도록 응답이 없으면 자동으로 공부를 종료시키는 함수.
 */
function startCheckInCountdown() {
    const countdownEl = document.getElementById("checkInCountdown");
    let remainingMs = CHECK_IN_TIMEOUT_MS;

    checkInCountdownIntervalId = setInterval(() => {
        remainingMs -= 1000;
        const remainingSeconds = Math.max(0, Math.ceil(remainingMs / 1000));
        const minutes = Math.floor(remainingSeconds / 60);
        const seconds = remainingSeconds % 60;
        countdownEl.textContent = `${minutes}:${String(seconds).padStart(2, "0")}`;
    }, 1000);

    checkInTimeoutId = setTimeout(handleCheckInAutoTimeout, CHECK_IN_TIMEOUT_MS);
}

/**
 * 확인 관련 타이머(setTimeout)와 카운트다운(setInterval)을 모두 정리하는 함수.
 */
function clearCheckInTimers() {
    if (checkInTimeoutId !== null) {
        clearTimeout(checkInTimeoutId);
        checkInTimeoutId = null;
    }
    if (checkInCountdownIntervalId !== null) {
        clearInterval(checkInCountdownIntervalId);
        checkInCountdownIntervalId = null;
    }
}

/**
 * 확인 모달을 닫는 공통 함수.
 */
function hideCheckInModal() {
    const modalElement = document.getElementById("checkInModal");
    if (modalElement) {
        bootstrap.Modal.getInstance(modalElement)?.hide();
    }
}

/**
 * "예, 계속 공부 중이에요" 버튼 클릭 시 실행되는 함수.
 * 확인 모달을 닫고, 다음 6시간 뒤에 다시 확인하도록 기준 시각을 갱신한다.
 */
function handleCheckInConfirm() {
    clearCheckInTimers();
    checkInPromptActive = false;
    lastCheckInElapsedMs = new Date() - studyStartTime;
    hideCheckInModal();
}

/**
 * "아니요, 종료할게요" 버튼 클릭 시 실행되는 함수. 공부를 즉시 종료 처리한다.
 */
async function handleCheckInNo() {
    clearCheckInTimers();
    checkInPromptActive = false;
    hideCheckInModal();
    await handleStop();
}

/**
 * 5분 동안 응답이 없을 때 자동으로 실행되는 함수. 공부를 종료하고 안내 문구를 보여준다.
 */
async function handleCheckInAutoTimeout() {
    clearCheckInTimers();
    checkInPromptActive = false;
    hideCheckInModal();
    await handleStop();
    alert("5분간 응답이 없어 공부가 자동으로 종료되었습니다.");
}


/**
 * "공부 시작" 버튼 클릭 시 실행되는 함수.
 * 서버에 시작 요청을 보내고, 성공하면 화면을 진행 중 상태로 바꾼다.
 */
async function handleStart() {
    const subjectId = subjectSelect.value;

    try {
        const response = await fetch("/study/start", {
            method: "POST",
            headers: { "Content-Type": "application/x-www-form-urlencoded" },
            body: `subject_id=${subjectId}`,
        });

        const data = await response.json();

        if (!data.success) {
            alert(data.message);
            return;
        }

        switchToOngoingUI(data.subject_name);
        beginTimerFrom(data.start_time);

    } catch (error) {
        console.error("공부 시작 요청 실패:", error);
        alert("서버와 통신 중 오류가 발생했습니다.");
    }
}


/**
 * "공부 종료" 버튼 클릭 시 실행되는 함수.
 * 서버에 종료 요청을 보내고, 성공하면 결과(공부한 시간)를 안내한 뒤 화면을 초기화한다.
 */
async function handleStop() {
    // 확인 모달이 떠 있는 상태에서 (일반) 종료 버튼을 눌렀을 수도 있으므로 함께 정리
    clearCheckInTimers();
    checkInPromptActive = false;
    hideCheckInModal();

    try {
        const response = await fetch("/study/stop", { method: "POST" });
        const data = await response.json();

        if (!data.success) {
            alert(data.message);
            return;
        }

        const minutes = Math.floor(data.duration_seconds / 60);
        alert(`수고하셨습니다! 이번 공부 시간: 약 ${minutes}분`);

        switchToIdleUI();

        // 통계(오늘/주간/월간 등)를 최신 상태로 보기 위해 페이지를 새로고침한다.
        location.reload();

    } catch (error) {
        console.error("공부 종료 요청 실패:", error);
        alert("서버와 통신 중 오류가 발생했습니다.");
    }
}


/**
 * 페이지가 로드되자마자, 서버에 "혹시 진행 중인 공부가 있는지" 물어보는 함수.
 * 이 로직 덕분에 사용자가 공부 중에 새로고침을 해도 타이머가 끊기지 않는다.
 */
async function checkOngoingStudy() {
    try {
        const response = await fetch("/study/status");
        const data = await response.json();

        if (data.ongoing) {
            // 과목 선택 드롭다운도 진행 중인 과목으로 맞춰줌
            subjectSelect.value = data.subject_id;
            switchToOngoingUI(data.subject_name);
            beginTimerFrom(data.start_time);
        }
    } catch (error) {
        console.error("진행 중 공부 상태 확인 실패:", error);
    }
}


// 버튼에 클릭 이벤트 연결
startBtn.addEventListener("click", handleStart);
stopBtn.addEventListener("click", handleStop);

// 6시간 확인 모달의 버튼에도 이벤트 연결 (모달이 있는 페이지에서만)
document.getElementById("checkInConfirmBtn")?.addEventListener("click", handleCheckInConfirm);
document.getElementById("checkInStopBtn")?.addEventListener("click", handleCheckInNo);

// 페이지 로드 시 알림 권한을 미리 요청하고, 진행 중인 공부가 있는지 바로 확인
requestNotificationPermission();
checkOngoingStudy();
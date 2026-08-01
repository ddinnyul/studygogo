// ============================================
// 목표 설정 페이지 - 스크롤 피커 로직
// 아이폰 타이머처럼 스크롤해서 시/분을 선택하고,
// 가운데(하이라이트 바)에 위치한 값을 hidden input에 저장한다.
// ============================================

const hourPicker = document.getElementById("hour-picker");
const minutePicker = document.getElementById("minute-picker");
const targetInput = document.getElementById("target-minutes-input");

const ITEM_HEIGHT = 40; // style.css의 .picker-item height와 반드시 일치해야 함


/**
 * 특정 값(시간 또는 분)에 해당하는 위치로 스크롤을 즉시 이동시키는 함수.
 * 페이지 로드 시, 기존 목표값으로 초기 위치를 맞출 때 사용한다.
 */
function scrollToValue(pickerEl, value, step) {
    const index = Math.round(value / step);
    pickerEl.scrollTop = index * ITEM_HEIGHT;
}


/**
 * 현재 스크롤 위치에서 "가운데(하이라이트 바)에 온 항목"을 찾아
 * selected 클래스를 붙이고, 그 값을 반환하는 함수.
 */
function updateSelectedItem(pickerEl) {
    // 현재 스크롤 위치를 항목 높이로 나누면, 몇 번째 항목이 가운데 왔는지 알 수 있다
    const index = Math.round(pickerEl.scrollTop / ITEM_HEIGHT);
    const items = pickerEl.querySelectorAll(".picker-item");

    // 모든 항목에서 selected 클래스 제거 후, 현재 가운데 항목에만 다시 부여
    items.forEach((item) => item.classList.remove("selected"));

    const selectedItem = items[index];
    if (selectedItem) {
        selectedItem.classList.add("selected");
        return Number(selectedItem.dataset.value);
    }
    return 0;
}


/**
 * 시간/분 선택값이 바뀔 때마다 hidden input의 값(총 분)을 갱신하는 함수.
 */
function syncTargetMinutes() {
    const hourValue = updateSelectedItem(hourPicker);
    const minuteValue = updateSelectedItem(minutePicker);
    targetInput.value = hourValue * 60 + minuteValue;
}


// 스크롤이 멈췄을 때(정확히는 스크롤 중에도 계속) 값을 갱신
// scroll 이벤트는 스크롤하는 동안 계속 발생하므로, 매번 selected 표시가 실시간으로 움직인다
hourPicker.addEventListener("scroll", syncTargetMinutes);
minutePicker.addEventListener("scroll", syncTargetMinutes);

/**
 * 마우스 휠(또는 트랙패드) 스크롤 시, 항목을 정확히 한 칸씩 이동시키는 함수.
 * 브라우저 기본 휠 스크롤은 픽셀 단위로 어중간하게 움직여서
 * scroll-snap과 부딪히면 버벅이는 느낌을 줄 수 있어, 휠 한 번에 정확히
 * ITEM_HEIGHT만큼만 부드럽게 이동하도록 직접 제어한다.
 */
function enableWheelScroll(pickerEl) {
    pickerEl.addEventListener(
        "wheel",
        (event) => {
            event.preventDefault(); // 페이지 전체가 스크롤되는 것을 막고, 피커만 반응하게 함
            const direction = event.deltaY > 0 ? 1 : -1;
            pickerEl.scrollBy({
                top: direction * ITEM_HEIGHT,
                behavior: "smooth",
            });
        },
        { passive: false }
    );
}


/**
 * 키보드 방향키(↑/↓)로도 한 칸씩 이동할 수 있게 하는 함수.
 * 피커 영역을 클릭(포커스)한 뒤 방향키를 누르면 동작한다.
 */
function enableKeyboardScroll(pickerEl) {
    pickerEl.addEventListener("keydown", (event) => {
        if (event.key === "ArrowUp") {
            event.preventDefault();
            pickerEl.scrollBy({ top: -ITEM_HEIGHT, behavior: "smooth" });
        } else if (event.key === "ArrowDown") {
            event.preventDefault();
            pickerEl.scrollBy({ top: ITEM_HEIGHT, behavior: "smooth" });
        }
    });
}


// 시간/분 피커 모두에 휠 스크롤과 키보드 조작을 적용
enableWheelScroll(hourPicker);
enableWheelScroll(minutePicker);
enableKeyboardScroll(hourPicker);
enableKeyboardScroll(minutePicker);

// 페이지 로드 시, 기존 목표값(또는 기본값)으로 스크롤 위치를 초기화
window.addEventListener("DOMContentLoaded", () => {
    // goal.html의 <script> 블록에서 정의한 initialHour, initialMinute 값을 사용
    scrollToValue(hourPicker, initialHour, 1);
    scrollToValue(minutePicker, initialMinute, 5);

    // 초기 selected 표시 및 hidden input 값 설정
    syncTargetMinutes();
});
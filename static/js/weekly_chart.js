// ============================================
// JungAngGoa 주간 공부시간 그래프 스크립트 (12단계)
// dashboard.html에 심어둔 JSON 데이터를 읽어서
// Chart.js로 최근 7일 막대그래프를 그린다.
// ============================================

// 1. HTML에 <script type="application/json">로 숨겨둔 데이터를 꺼낸다.
const chartDataElement = document.getElementById("weekly-chart-data");
const chartData = JSON.parse(chartDataElement.textContent);

// 2. 그래프를 그릴 <canvas> 요소를 찾는다.
const canvas = document.getElementById("weekly-chart");

// 3. 프로젝트 포인트 컬러(파란색)를 CSS 변수에서 그대로 가져와서 사용한다.
const pointColor = getComputedStyle(document.documentElement)
    .getPropertyValue("--jag-primary")
    .trim();

/**
 * 분 단위 숫자를 그래프 툴팁에 보여줄 "N시간 N분" 형태 문자열로 바꾸는 함수.
 */
function formatMinutesLabel(totalMinutes) {
    const hours = Math.floor(totalMinutes / 60);
    const minutes = totalMinutes % 60;

    if (hours > 0) {
        return `${hours}시간 ${minutes}분`;
    }
    return `${minutes}분`;
}

// 4. Chart.js로 막대그래프 생성
new Chart(canvas, {
    type: "bar",
    data: {
        labels: chartData.labels,
        datasets: [
            {
                label: "공부 시간(분)",
                data: chartData.minutes,
                backgroundColor: pointColor,
                borderRadius: 6,
                maxBarThickness: 40,
            },
        ],
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: { display: false },
            tooltip: {
                callbacks: {
                    label: (context) => formatMinutesLabel(context.raw),
                },
            },
        },
        scales: {
            y: {
                beginAtZero: true,
                ticks: {
                    callback: (value) => `${value}분`,
                },
            },
        },
    },
});
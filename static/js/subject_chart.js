// ============================================
// JungAngGoa 과목별 공부 비율 도넛 차트 스크립트 (13단계)
// dashboard.html에 심어둔 JSON 데이터를 읽어서
// Chart.js로 이번 달 과목별 비율 도넛 차트를 그린다.
//
// [주의] 이 파일과 weekly_chart.js는 dashboard.html에서 함께 <script src="...">로
// 불러오는데, 이런 일반 스크립트들은 서로 다른 파일이어도 전역(global) 스코프를
// 공유한다. 그래서 두 파일이 똑같은 이름으로 const/let 변수를 선언하면
// "Identifier has already been declared" 에러가 나면서 나중에 불러온 스크립트
// 전체가 실행되지 않는다. 이를 방지하기 위해 이 파일의 변수 이름 앞에는
// 모두 subjectChart 접두사를 붙여 다른 파일과 절대 겹치지 않게 한다.
// ============================================

const subjectChartRatioDataElement = document.getElementById("subject-ratio-data");
const subjectChartRatioData = JSON.parse(subjectChartRatioDataElement.textContent);

const subjectChartCanvas = document.getElementById("subject-ratio-chart");

/**
 * 분 단위 숫자를 "N시간 N분" 형태 문자열로 바꾸는 함수.
 */
function formatSubjectMinutesLabel(totalMinutes) {
    const hours = Math.floor(totalMinutes / 60);
    const minutes = totalMinutes % 60;

    if (hours > 0) {
        return `${hours}시간 ${minutes}분`;
    }
    return `${minutes}분`;
}

new Chart(subjectChartCanvas, {
    type: "doughnut",
    data: {
        labels: subjectChartRatioData.labels,
        datasets: [
            {
                data: subjectChartRatioData.minutes,
                // 과목마다 subjects 테이블에 저장된 고유 색상을 그대로 사용
                backgroundColor: subjectChartRatioData.colors,
                borderWidth: 2,
                borderColor: "#ffffff",
            },
        ],
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            // 과목이 여러 개일 수 있으므로, 여기서는 범례를 보여준다 (막대그래프와 다른 점)
            legend: {
                position: "right",
                labels: {
                    boxWidth: 12,
                    font: { size: 12 },
                },
            },
            tooltip: {
                callbacks: {
                    // "수학: 2시간 0분 (57.1%)" 형태로 표시
                    label: (context) => {
                        const index = context.dataIndex;
                        const minutesLabel = formatSubjectMinutesLabel(subjectChartRatioData.minutes[index]);
                        const percentage = subjectChartRatioData.percentages[index];
                        return `${context.label}: ${minutesLabel} (${percentage}%)`;
                    },
                },
            },
        },
    },
});
// 그룹 상세 페이지의 채팅 기능을 담당하는 스크립트.
// - 폼 제출 시 fetch로 메시지를 서버에 전송
// - 3초마다 새 메시지가 있는지 서버에 확인(폴링)해서 화면에 추가

document.addEventListener("DOMContentLoaded", () => {
    const chatBox = document.getElementById("chatMessages");
    const chatForm = document.getElementById("chatForm");
    const chatInput = document.getElementById("chatInput");

    // 채팅 기능이 없는 페이지(예: 다른 대시보드 페이지)에서는 아무것도 하지 않음
    if (!chatBox || !chatForm || !chatInput) {
        return;
    }

    const groupId = chatBox.dataset.groupId;
    const myId = Number(chatBox.dataset.myId);
    let lastId = Number(chatBox.dataset.lastId) || 0;

    // 채팅창을 항상 맨 아래로 스크롤하는 함수
    function scrollToBottom() {
        chatBox.scrollTop = chatBox.scrollHeight;
    }

    // 메시지 하나를 화면에 추가하는 함수
    function appendMessage(msg) {
        // "아직 메시지가 없어요" 안내 문구가 남아있다면 지운다
        const emptyMessage = document.getElementById("chatEmptyMessage");
        if (emptyMessage) {
            emptyMessage.remove();
        }

        const isMine = msg.user_id === myId;

        const wrapper = document.createElement("div");
        wrapper.className = "chat-message" + (isMine ? " chat-message-mine" : "");
        wrapper.dataset.msgId = msg.id;

        const nicknameDiv = document.createElement("div");
        nicknameDiv.className = "chat-message-nickname";
        nicknameDiv.textContent = msg.nickname;

        const bubbleDiv = document.createElement("div");
        bubbleDiv.className = "chat-message-bubble";
        bubbleDiv.textContent = msg.message; // textContent 사용 → HTML 삽입(XSS) 방지

        wrapper.appendChild(nicknameDiv);
        wrapper.appendChild(bubbleDiv);
        chatBox.appendChild(wrapper);
    }

    // 새 메시지가 있는지 서버에 확인하는 함수 (폴링)
    async function pollNewMessages() {
        try {
            const response = await fetch(`/groups/${groupId}/chat/messages?after_id=${lastId}`);
            const data = await response.json();

            if (data.messages && data.messages.length > 0) {
                data.messages.forEach((msg) => {
                    appendMessage(msg);
                    lastId = msg.id;
                });
                scrollToBottom();
            }
        } catch (error) {
            // 네트워크 오류 등은 조용히 무시하고 다음 폴링에서 다시 시도
            console.error("채팅 메시지 조회 실패:", error);
        }
    }

    // 메시지 전송 폼 제출 처리
    chatForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const message = chatInput.value.trim();
        if (!message) {
            return;
        }

        const formData = new FormData();
        formData.append("message", message);

        try {
            const response = await fetch(`/groups/${groupId}/chat/send`, {
                method: "POST",
                body: formData,
            });
            const data = await response.json();

            if (data.success) {
                chatInput.value = "";
                // 내가 보낸 메시지도 폴링을 통해 자연스럽게 화면에 반영
                await pollNewMessages();
            } else {
                alert(data.message || "메시지 전송에 실패했습니다.");
            }
        } catch (error) {
            console.error("메시지 전송 실패:", error);
        }
    });

    // 페이지 로드 시 채팅창을 맨 아래로 스크롤
    scrollToBottom();

    // 5초마다 새 메시지가 있는지 확인
    setInterval(pollNewMessages, 5000);
});
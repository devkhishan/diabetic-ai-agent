const chatBox = document.getElementById('chat-box');
const userInput = document.getElementById('user-input');

async function loadHistory() {
    try {
        const response = await fetch('/history');
        const data = await response.json();
        chatBox.innerHTML = '';

        if (data.history.length === 0) {
            triggerGreeting();
        } else {
            data.history.forEach(msg => {
                appendMessage(msg.role, msg.content);
            });
        }
    } catch (error) {
        console.error('Error loading history:', error);
    }
}

async function triggerGreeting() {
    const greeting = "Hello, I am Dr. Akansha's assistant. How can I help you today?";
    // We don't save this automatically to DB unless user starts chatting, 
    // but for UI consistency let's just show it. 
    // If the user refreshes, it might disappear if not saved.
    // Let's NOT save it to DB to avoid empty sessions, just show in UI.
    appendMessage('model', greeting);
}

function appendMessage(role, content) {
    const messageDiv = document.createElement('div');
    messageDiv.classList.add('message');
    // Ensure correct class for styling
    messageDiv.classList.add(role === 'user' ? 'user-message' : 'bot-message');

    if (role === 'model' || role === 'assistant') { // Handle both just in case
        // Render Markdown
        messageDiv.innerHTML = marked.parse(content);
    } else {
        messageDiv.textContent = content;
    }

    chatBox.appendChild(messageDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
}

async function sendMessage() {
    const text = userInput.value.trim();
    if (!text) return;

    appendMessage('user', text);
    userInput.value = '';

    try {
        const response = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text })
        });

        const data = await response.json();
        // Backend saves it, so we display it
        appendMessage('model', data.response);
    } catch (error) {
        console.error('Error sending message:', error);
        appendMessage('model', 'Sorry, I encountered an error. Please try again.');
    }
}

userInput.addEventListener('keypress', function (e) {
    if (e.key === 'Enter') {
        sendMessage();
    }
});

loadHistory();

import streamlit as st
from typing import List
from datetime import datetime
import json
import time

# Import core logic from Bot.py without changing its flow or behavior
from Bot import is_requesting_medication, polite_refusal_and_tips, call_gemini


st.set_page_config(page_title="HealthBot", page_icon="💚", layout="wide")

st.markdown("""
<style>
.stApp { background-color: #f7f9fb; }
.chat-box { background: white; padding: 12px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
.user { color: #0b6cff; }
.assistant { color: #0b8a5f; }
</style>
""", unsafe_allow_html=True)

left, right = st.columns([3,1])
with left:
    st.title("HealthBot 💚")
    st.markdown("Ask about health topics. The bot will not provide prescriptions or medication advice.")

with right:
    st.write(" ")
    st.write(" ")
    st.markdown("**Session controls**")
    if "history" not in st.session_state:
        st.session_state.history = []  # type: List[dict]

    if st.button("Clear chat"):
        st.session_state.history = []

    if st.session_state.history:
        history_json = json.dumps(st.session_state.history, ensure_ascii=False, indent=2)
        st.download_button("Download chat JSON", history_json, file_name="healthbot_history.json", mime="application/json")
        st.markdown('Use the left input to send questions. History is shown in the sidebar.')
    
        st.write('')
        st.markdown('**Sample Questions**')
        samples = [
            'I have a headache, what can I do to feel better?',
            'How can I reduce stress and anxiety naturally?',
            'What are gentle yoga exercises for neck pain?',
            'How can I improve my sleep hygiene?'
        ]
        for s in samples:
            if st.button(s, key='s_'+s[:8]):
                # place sample into input box
                if hasattr(st, 'chat_input'):
                    st.info('Sample loaded — please paste it into the chat input.')
                else:
                    st.session_state['text_input'] = s


def add_message(role: str, text: str) -> None:
    st.session_state.history.append({"role": role, "text": text, "time": datetime.utcnow().isoformat()})


def render_chat():
    """Render chat messages in order using Streamlit chat components if available."""
    chat_area = st.container()
    with chat_area:
        for msg in st.session_state.history:
            role = msg.get("role")
            text = msg.get("text")
            ts = msg.get("time")
            display_time = ""
            try:
                display_time = datetime.fromisoformat(ts).strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                display_time = ts or ""

            if hasattr(st, "chat_message"):
                with st.chat_message(role):
                    st.write(text)
                    if display_time:
                        st.caption(display_time)
            else:
                cls = "user" if role == "user" else "assistant"
                st.markdown(f"**{role.title()}** <span style='color:gray;font-size:12px'>{display_time}</span>")
                st.markdown(f"{text}")


render_chat()

# Sidebar history viewer and quick actions
with st.sidebar:
    st.title("Healhtbot History")
    if 'history' not in st.session_state or not st.session_state.history:
        st.info('No history yet')
    else:
        options = []
        for i, m in enumerate(st.session_state.history):
            ts = m.get('time', '')
            snippet = m.get('text', '')
            snippet = snippet.replace('\n', ' ')
            if len(snippet) > 60:
                snippet = snippet[:57] + '...'
            label = f"{i+1}. {m.get('role')}: {snippet}"
            options.append(label)

        selected_label = st.selectbox('Select message to preview', ['--'] + options)
        if selected_label and selected_label != '--':
            idx = int(selected_label.split('.', 1)[0]) - 1
            sel = st.session_state.history[idx]
            st.markdown('**Preview**')
            st.write(sel.get('text'))
            if st.button('Copy to input', key='copy_'+str(idx)):
                if hasattr(st, 'chat_input'):
                    st.info('Please paste the text into the chat input.')
                else:
                    st.session_state['text_input'] = sel.get('text')
    st.markdown('---')

# Input area (use chat_input if available)
input_col, send_col = st.columns([8,1])
with input_col:
    if hasattr(st, "chat_input"):
        user_input = st.chat_input(placeholder="Type your question about health and press Enter...")
    else:
        user_input = st.text_input("Your question", key="text_input")

with send_col:
    send = st.button("Send") if not hasattr(st, "chat_input") else False

if user_input or send:
    q = user_input if user_input else st.session_state.get("text_input", "").strip()
    if q:
        add_message("user", q)
        # Local safety check: do not request medications from model
        if is_requesting_medication(q):
            reply = polite_refusal_and_tips()
        else:
            # show loader while calling Gemini
            with st.spinner("Healhtbot is thinking..."):
                reply = call_gemini(q)

            # If model suggests meds, refuse locally
            if is_requesting_medication(reply):
                reply = polite_refusal_and_tips()

        add_message("assistant", reply)
        # Re-render chat
        render_chat()

st.markdown("---")
st.caption("This UI delegates logic to `Bot.py` without changing its flow: no prescriptions; Gemini provides answers when available.")

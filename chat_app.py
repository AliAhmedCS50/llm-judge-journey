import streamlit as st
from bot import ask_bot

st.set_page_config(page_title="Tony's Pizza - Slice Bot", page_icon="🍕")
st.title("🍕 Tony's Pizza")
st.caption("Ask Slice Bot about our hours, menu, delivery and payment.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

question = st.chat_input("Type your question...")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):
            with st.spinner("Slice Bot is typing..."):
                try:
                   answer = ask_bot(question)
                except Exception:
                   answer = "Sorry, Slice Bot is very busy right now. Please try again in a minute. 🍕"
    st.write(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})
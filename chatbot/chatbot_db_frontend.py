import streamlit as st
from chatbot_db_backend import chatbot,retrieve_all_threads
from langchain_core.messages import HumanMessage
import uuid

# ***Utility functions for managing chat sessions and threads***

#generate a unique thread id for each new chat session
def generate_thread_id():
    return str(uuid.uuid4())

def reset_chat():
    st.session_state['message_history'] = []
    st.session_state['thread_id'] = generate_thread_id()
    add_thread(st.session_state['thread_id'])

def add_thread(thread_id):
    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(thread_id)

def load_conversation(thread_id):
    state = chatbot.get_state(config={'configurable': {'thread_id': thread_id}})
    if state is None:
        return []
    return state.values.get('messages', [])

# **********Initial setup of session state variables (when page reload) **********
if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()

if 'chat_threads' not in st.session_state:
    st.session_state['chat_threads'] = retrieve_all_threads()

add_thread(st.session_state['thread_id'])


# ****Sidebar UI for Chatbot Application****
st.sidebar.title("Chatbot")

if st.sidebar.button("New Chat"):
    reset_chat()

st.sidebar.header("My Conversations")

# st.sidebar.text(st.session_state['thread_id'])
for thread_id in st.session_state['chat_threads']:
    if st.sidebar.button(thread_id):
        st.session_state['thread_id'] = thread_id
        messages = load_conversation(thread_id)

        temp_messages=[]
        for msg in messages:
            if isinstance(msg, HumanMessage):
                role = "user"
            else:
                role = "assistant"
            temp_messages.append({"role": role, "content": msg.content})
        st.session_state['message_history'] = temp_messages

# ****Chat UI****

for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])

user_input= st.chat_input("Type here..")

if user_input:
    st.session_state['message_history'].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.text(user_input)

    # config={'configurable':{'thread_id':'thread-1'}}
    # response=chatbot.invoke({'messages':[HumanMessage(content=user_input)]}, config=config)
    # ai_message=response['messages'][-1].content
    # st.session_state['message_history'].append({"role": "assistant", "content": ai_message})
    # with st.chat_message("assistant"):
    #     st.text(ai_message)

    # CONFIG={'configurable':{'thread_id':st.session_state['thread_id']}}

    # **For langsmith to organize trace for each thread rather than project**
    CONFIG={
        'configurable':{'thread_id':st.session_state['thread_id']},
        'metadata':{
            'thread_id':st.session_state['thread_id']
        },
        'run_name':"chat_turn"
    }

    with st.chat_message("assistant"):
        ai_message=st.write_stream(
            message_chunk for message_chunk,metadata in chatbot.stream(
                {'messages':[HumanMessage(content=user_input)]},
                config=CONFIG,
                stream_mode='messages'
            )
        )
    st.session_state['message_history'].append({"role": "assistant", "content": ai_message})
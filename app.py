import re

import streamlit as st

import config
from agent import answer_with_agent #agentic rag
from bot import answer_question #simple rag
from guardrails import check_question
from ingest import (
    add_file,
    build_database,
    delete_file,
    get_file_details,
    is_database_empty,
    list_uploaded_files,
)
from memory import describe_facts, find_user_facts, keep_last_turns, load_memory, save_memory


def hide_source_tags(text):
    """Removes tags such as [file.pdf:2], because the page lists the sources below the answer."""
    tag = r"[^\[\]()\n]*(?:\.pdf|\.md|\.txt|get_project|Open-Meteo):[^\[\]()\n]*"
    text = re.sub(rf"[ \t]*(?:\[{tag}\]|\({tag}\))", "", text)
    return text.strip()


def show_message(message):
    with st.chat_message(message["role"]):
        if message["tool_used"]:
            st.caption("Tool used: " + message["tool_used"])
        if message["role"] == "assistant":
            st.write(hide_source_tags(message["text"]))
        else:
            st.write(message["text"])
        if message["sources"]:
            st.caption("Sources")
            for source in message["sources"]:
                st.caption("- " + source)


st.title("Ask Habilelabs")
st.write("Ask a question about the Habilelabs documents.")

if is_database_empty(): #creating vector db for the first time
    with st.spinner("Reading the documents for the first time..."):
        build_database()

mode = st.sidebar.radio(
    "Bot mode",
    config.BOT_MODES,
    index=config.BOT_MODES.index(config.DEFAULT_MODE),
    horizontal=True,
    help="Agent: Llama chooses the tools and can use more than one. Simple: the code chooses the steps.",
)

st.sidebar.subheader("Knowledge base")
splitter_name = st.sidebar.selectbox(
    "Text splitter",
    config.SPLITTERS,
    index=config.SPLITTERS.index(config.DEFAULT_SPLITTER),
    help="Sentence tries to keep sentences whole. Recursive cuts at paragraphs first, then lines, then words.",
)
st.sidebar.caption("Used for new uploads. To change the old files too, press the button below.")
if st.sidebar.button("Rebuild all files with this splitter"):
    with st.spinner("Rebuilding the knowledge base..."):
        build_database(splitter_name)
    st.sidebar.success("All files now use the " + splitter_name + " splitter.")

with st.sidebar.form("upload_form", clear_on_submit=True):
    uploaded_files = st.file_uploader(
        "Upload files", accept_multiple_files=True, max_upload_size=config.MAX_FILE_MB
    )
    st.caption("Supported: " + ", ".join(config.SUPPORTED_TYPES))
    button_pressed = st.form_submit_button("Add to knowledge base")

if button_pressed:
    if not uploaded_files:
        st.sidebar.warning("Please choose a file first.")
    for uploaded_file in uploaded_files:
        with st.spinner("Reading " + uploaded_file.name + "..."):
            problem = add_file(uploaded_file.name, uploaded_file.getvalue(), splitter_name)
        if problem:
            st.sidebar.error(uploaded_file.name + ": " + problem)
        else:
            st.sidebar.success(uploaded_file.name + " was added with the " + splitter_name + " splitter.")

files = get_file_details()
with st.sidebar.expander(f"Files in the knowledge base ({len(files)})"):
    for file_name in sorted(files):
        details = files[file_name]
        st.text(f"{file_name} (chunks: {details['chunks']}, {details['splitter']})")

uploaded_names = list_uploaded_files()
if uploaded_names:
    with st.sidebar.form("delete_form", clear_on_submit=True):
        name_to_delete = st.selectbox("Delete an uploaded file", uploaded_names)
        is_sure = st.checkbox("Yes, delete this file")
        delete_pressed = st.form_submit_button("Delete")

    if delete_pressed and not is_sure:
        st.sidebar.warning("Nothing was deleted. Please tick the box first.")
    elif delete_pressed:
        if delete_file(name_to_delete):
            st.session_state.deleted_name = name_to_delete
        st.rerun()

if "deleted_name" in st.session_state:
    st.sidebar.success(st.session_state.pop("deleted_name") + " was deleted.")

turns = st.sidebar.slider("Turns to remember", 0, 5, config.MEMORY_TURNS)

user_facts = load_memory()

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    show_message(message)

question = st.chat_input("Type your question here")

if question:
    history = keep_last_turns(st.session_state.messages, turns)

    user_message = {"role": "user", "text": question, "sources": [], "tool_used": ""}
    st.session_state.messages.append(user_message)
    show_message(user_message)

    new_facts = find_user_facts(question)
    if new_facts and check_question(question) == "":
        user_facts.update(new_facts)
        save_memory(user_facts)

    with st.spinner(""):
        if mode == "Agent":
            answer, sources, tool_used = answer_with_agent(question, history, describe_facts(user_facts))
        else:
            answer, sources, tool_used = answer_question(question, history, describe_facts(user_facts))

    bot_message = {"role": "assistant", "text": answer, "sources": sources, "tool_used": tool_used}
    st.session_state.messages.append(bot_message)
    show_message(bot_message)

st.sidebar.subheader("What I know about you")
if user_facts:
    for key, value in user_facts.items():
        st.sidebar.text(f"{key}: {value}")
else:
    st.sidebar.caption("Nothing yet. Try: My name is Riya")

if st.sidebar.button("Forget me", help="Deletes the saved facts and clears this chat"):
    save_memory({})
    st.session_state.messages = []
    st.rerun()

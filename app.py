import streamlit as st
import os
import json
import io
from docx import Document
from model1 import chain
from streamlit.components.v1 import html

# ==========================
# CONFIG
# ==========================

CHAT_FOLDER = "chat_data"
MEMORY_FOLDER = "memory"

os.makedirs(CHAT_FOLDER, exist_ok=True)
os.makedirs(MEMORY_FOLDER, exist_ok=True)

st.set_page_config(
    page_title="AI Notes Generator",
    layout="wide"
)
st.markdown("""
<style>

[data-testid="stSidebar"]{
    transition:all .3s ease;
}

.stButton button{
    transition:all .3s ease;
}

.stButton button:hover{
    transform:scale(1.02);
}

[data-testid="stFileUploader"]{
    transition:all .3s ease;
}

[data-testid="stFileUploader"]:hover{
    transform:translateY(-3px);
}

[data-testid="stChatMessage"]{
    transition:all .3s ease;
}

[data-testid="stChatMessage"]:hover{
    transform:translateY(-2px);
}

</style>
""", unsafe_allow_html=True)

def load_chats():

    chats = {}

    for file in os.listdir(CHAT_FOLDER):

        if file.endswith(".json"):

            with open(
                os.path.join(CHAT_FOLDER, file),
                "r",
                encoding="utf-8"
            ) as f:

                chats[file.replace(".json", "")] = json.load(f)

    return chats


def save_chat(chat_name, messages):

    with open(
        os.path.join(CHAT_FOLDER, f"{chat_name}.json"),
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            messages,
            f,
            ensure_ascii=False,
            indent=4
        )


def delete_chat(chat_name):

    path = os.path.join(
        CHAT_FOLDER,
        f"{chat_name}.json"
    )

    if os.path.exists(path):

        os.remove(path)


def load_memory(username):

    path = os.path.join(
        MEMORY_FOLDER,
        f"{username}.json"
    )

    if os.path.exists(path):
        with open(
            path,
            "r",
            encoding="utf-8"
        ) as f:
            return json.load(f)

    return []


def save_memory(username, memories):

    path = os.path.join(
        MEMORY_FOLDER,
        f"{username}.json"
    )

    with open(
        path,
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(
            memories,
            f,
            ensure_ascii=False,
            indent=4
        )


def remember_fact(text):

    trigger_words = [
        "my name is",
        "i am",
        "i work as",
        "i like",
        "i prefer",
        "remember that"
    ]

    lower = text.lower()

    for word in trigger_words:
        if word in lower:
            return True

    return False


if "chats" not in st.session_state:

    st.session_state.chats = load_chats()

if "current_chat" not in st.session_state:

    st.session_state.current_chat = None

if "document_text" not in st.session_state:

    st.session_state.document_text = ""

if "show_filename_input" not in st.session_state:

    st.session_state.show_filename_input = False


# ==========================
# SIDEBAR
# ==========================

with st.sidebar:

    st.title("💬 Chat History")

    # ==========================
    # NEW CHAT
    # ==========================

    if st.button("➕ New Chat"):

        chat_name = "New Chat"
        counter = 1

        while chat_name in st.session_state.chats:

            counter += 1
            chat_name = f"New Chat {counter}"

        st.session_state.chats[chat_name] = []

        save_chat(chat_name, [])

        st.session_state.current_chat = chat_name

        st.rerun()

    st.divider()

    # ==========================
    # CHAT LIST
    # ==========================

    st.subheader("Chats")

    for chat_name in list(st.session_state.chats.keys()):

        col1, col2 = st.columns([4, 1])

        with col1:

            if st.button(
                chat_name,
                key=f"open_{chat_name}"
            ):

                st.session_state.current_chat = chat_name

                st.rerun()

        with col2:

            if st.button(
                "🗑️",
                key=f"delete_{chat_name}"
            ):

                delete_chat(chat_name)

                del st.session_state.chats[chat_name]

                if st.session_state.current_chat == chat_name:

                    st.session_state.current_chat = None

                st.rerun()

    # ==========================
    # RENAME CHAT
    # ==========================

    if st.session_state.current_chat:

        st.divider()

        st.subheader("✏️ Rename Chat")

        new_name = st.text_input(
            "Chat Name",
            value=st.session_state.current_chat,
            key="rename_chat"
        )

        if st.button("Rename"):

            old_name = st.session_state.current_chat

            new_name = new_name.strip()

            if not new_name:

                st.error("Chat name cannot be empty.")

            elif new_name in st.session_state.chats and new_name != old_name:

                st.error("Chat name already exists.")

            else:

                # Update session state
                st.session_state.chats[new_name] = (
                    st.session_state.chats.pop(old_name)
                )

                # Rename JSON file
                old_file = os.path.join(
                    CHAT_FOLDER,
                    f"{old_name}.json"
                )

                new_file = os.path.join(
                    CHAT_FOLDER,
                    f"{new_name}.json"
                )

                if os.path.exists(old_file):

                    os.rename(
                        old_file,
                        new_file
                    )

                st.session_state.current_chat = new_name

                st.success("Chat renamed successfully!")

                st.rerun()

    st.divider()

    st.subheader("🧠 Memory")

    if "memory" in st.session_state:
        for item in st.session_state.memory:
            st.info(item)

    if st.button("🗑️ Clear Memory"):
        st.session_state.memory = []
        save_memory(
            st.session_state.username,
            []
        )
        st.rerun()

    st.divider()

    # ==========================
    # DOCUMENT UPLOAD
    # ==========================

    st.subheader("📂 Upload Document")

    uploaded_file = st.file_uploader(
        "Upload PDF / TXT / DOCX",
        type=["pdf", "txt", "docx"]
    )

    if uploaded_file:

        file_text = ""

        # TXT
        if uploaded_file.name.endswith(".txt"):

            file_text = uploaded_file.read().decode("utf-8")

        # DOCX
        elif uploaded_file.name.endswith(".docx"):

            doc = Document(uploaded_file)

            file_text = "\n".join(
                [p.text for p in doc.paragraphs]
            )

        # PDF
        elif uploaded_file.name.endswith(".pdf"):

            import pypdf

            pdf = pypdf.PdfReader(uploaded_file)

            for page in pdf.pages:

                txt = page.extract_text()

                if txt:

                    file_text += txt + "\n"

        st.session_state.document_text = file_text

        st.success("Document Loaded")


# ==========================
# USER NAME
# ==========================

if "username" not in st.session_state:

    st.session_state.username = ""

if st.session_state.username == "":

    st.title("🤖 AI Notes Generator")

    name = st.text_input("Enter Name")

    if st.button("Start Chat"):

        if name.strip():

            st.session_state.username = name

            if "memory" not in st.session_state:
                st.session_state.memory = load_memory(name)

            st.rerun()

    st.stop()


if st.session_state.username and "memory" not in st.session_state:
    st.session_state.memory = load_memory(st.session_state.username)


# ==========================
# DEFAULT CHAT
# ==========================

if st.session_state.current_chat is None:

    if len(st.session_state.chats) == 0:

        chat_name = "Chat_1"

        st.session_state.chats[chat_name] = []

        save_chat(chat_name, [])

    st.session_state.current_chat = list(
        st.session_state.chats.keys()
    )[0]


# ==========================
# MAIN
# ==========================

st.title("🤖 AI Notes Generator")

st.success(
    f"Welcome {st.session_state.username}"
)

messages = st.session_state.chats[
    st.session_state.current_chat
]

# Display messages

for msg in messages:

    with st.chat_message(msg["role"]):

        st.markdown(msg["content"])


# ==========================
# CHAT INPUT
# ==========================

question = st.chat_input(
    "Ask anything..."
)

if question:

    with st.chat_message("user"):

        st.markdown(question)

    messages.append(
        {
            "role": "user",
            "content": question
        }
    )

    if remember_fact(question):
        if "memory" not in st.session_state:
            st.session_state.memory = []
        st.session_state.memory.append(question)
        save_memory(
            st.session_state.username,
            st.session_state.memory
        )

    with st.spinner("Thinking..."):

        # Document QA

        if st.session_state.document_text:

            prompt = f"""
Answer ONLY from the document.

DOCUMENT:
{st.session_state.document_text}

QUESTION:
{question}
"""

            answer = chain.invoke(prompt)

        else:

            memory_context = "\n".join(
                st.session_state.memory
            )

            prompt = f"""
USER MEMORY:
{memory_context}

QUESTION:
{question}
"""

            answer = chain.invoke(prompt)

    with st.chat_message("assistant"):

        st.markdown(answer)

    messages.append(
        {
            "role": "assistant",
            "content": answer
        }
    )

    save_chat(
        st.session_state.current_chat,
        messages
    )

    st.rerun()


# ==========================
# DOCX EXPORT
# ==========================

if messages:

    doc = Document()

    doc.add_heading(
        "AI Learning Notes",
        level=1
    )

    doc.add_paragraph(
        f"Generated By : {st.session_state.username}"
    )

    for msg in messages:

        if msg["role"] == "user":

            doc.add_heading(
                "Question",
                level=2
            )

        else:

            doc.add_heading(
                "Answer",
                level=2
            )

        doc.add_paragraph(
            msg["content"]
        )

    buffer = io.BytesIO()

    doc.save(buffer)

    buffer.seek(0)

    filename = st.session_state.current_chat

    col1, col2 = st.columns(2)

    with col1:

        if st.button("📥 Download Notes"):

            st.session_state.show_filename_input = True

            st.rerun()

    with col2:

        pass

    if st.session_state.show_filename_input:

        st.divider()

        custom_filename = st.text_input(
            "📄 Enter Download File Name",
            value=filename,
            key="custom_download_filename"
        )

        col_download, col_cancel = st.columns(2)

        with col_download:

            if custom_filename.strip():

                buffer.seek(0)

                st.download_button(
                    "📥 Download",
                    data=buffer,
                    file_name=f"{custom_filename.strip()}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    key="custom_download"
                )

        with col_cancel:

            if st.button("Cancel"):

                st.session_state.show_filename_input = False

                st.rerun()

    st.divider()

    if st.button("🧹 Clear Current Chat"):

        st.session_state.chats[
            st.session_state.current_chat
        ] = []

        save_chat(
            st.session_state.current_chat,
            []
        )

        st.rerun()
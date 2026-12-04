from datetime import datetime
import streamlit as st

st.set_page_config(page_title="To Do List", page_icon="☀️", layout="centered")

# -----------------------------------------------------------------------------
# SESSION STATE INITIALIZATION
# -----------------------------------------------------------------------------
if "tasks" not in st.session_state:
    st.session_state.tasks = [
        {"id": 1, "text": "istirahat", "done": False},
        {"id": 2, "text": "kerja", "done": False},
        {"id": 3, "text": "sarapan", "done": False},
        {"id": 4, "text": "mandi", "done": True},
        {"id": 5, "text": "olahraga", "done": True},
        {"id": 6, "text": "bangun tidur", "done": True},
    ]

if "next_id" not in st.session_state:
    st.session_state.next_id = 7

if "editing_task_id" not in st.session_state:
    st.session_state.editing_task_id = None


# -----------------------------------------------------------------------------
# CRUD HANDLERS
# -----------------------------------------------------------------------------
def add_task() -> None:
    text = st.session_state.get("new_task_input", "").strip()
    if not text:
        return
    st.session_state.tasks.insert(
        0, {"id": st.session_state.next_id, "text": text, "done": False}
    )
    st.session_state.next_id += 1
    st.session_state.new_task_input = ""


def toggle_task(task_id: int) -> None:
    for task in st.session_state.tasks:
        if task["id"] == task_id:
            task["done"] = not task["done"]
            break


def delete_task(task_id: int) -> None:
    st.session_state.tasks = [
        t for t in st.session_state.tasks if t["id"] != task_id
    ]


def open_edit_view(task_id: int) -> None:
    st.session_state.editing_task_id = task_id


def cancel_edit() -> None:
    st.session_state.editing_task_id = None


def save_edited_task(task_id: int) -> None:
    new_text = st.session_state.get(f"edit_input_{task_id}", "").strip()
    if new_text:
        for task in st.session_state.tasks:
            if task["id"] == task_id:
                task["text"] = new_text
                break
    st.session_state.editing_task_id = None


# -----------------------------------------------------------------------------
# CUSTOM CSS (INDIGO GRADIENT + WHITE CARDS + BUTTON STYLING)
# -----------------------------------------------------------------------------
st.markdown(
    """
    <style>
    /* Hide default Streamlit header/footer */
    #MainMenu, header, footer {visibility: hidden;}

    /* Indigo vertical gradient background */
    .stApp {
        background: linear-gradient(180deg, #5A67E0 0%, #7C88F4 100%);
    }

    /* Mobile-proportioned centered container */
    .block-container {
        max-width: 420px !important;
        padding-top: 2rem !important;
        padding-bottom: 2rem !important;
    }

    /* Header text */
    .todo-title {
        color: #FFFFFF;
        font-size: 1.55rem;
        font-weight: 700;
        margin: 0;
        line-height: 1.2;
    }
    .todo-date {
        color: #E8EBFF;
        font-size: 0.85rem;
        margin-top: 4px;
        margin-bottom: 18px;
    }

    /* White rounded card containers */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF;
        border-radius: 10px !important;
        border: none !important;
        box-shadow: 0 2px 6px rgba(34, 43, 105, 0.12);
        padding: 4px 8px;
        margin-bottom: 10px;
    }

    /* Input fields */
    div[data-testid="stTextInput"] input {
        background-color: #FFFFFF !important;
        color: #333745 !important;
        border: 1px solid #D2D6E2 !important;
        border-radius: 6px !important;
        padding: 8px 12px !important;
    }

    /* Primary Add / Edit buttons */
    button[kind="primary"] {
        background-color: #606EE2 !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
    }
    button[kind="primary"]:hover {
        background-color: #4F5DD1 !important;
    }

    /* Secondary icon / back buttons */
    button[kind="secondary"] {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        padding: 2px 6px !important;
    }

    /* Task text styles */
    .task-active {
        color: #333745;
        font-size: 1rem;
        padding-top: 6px;
    }
    .task-done {
        color: #B5B9C7;
        font-size: 1rem;
        text-decoration: line-through;
        padding-top: 6px;
    }

    /* Checkbox accent color */
    div[data-testid="stCheckbox"] {
        padding-top: 5px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

date_str = datetime.now().strftime("%A, %d %b %Y")

# -----------------------------------------------------------------------------
# SCREEN 2: EDIT TASK VIEW
# -----------------------------------------------------------------------------
if st.session_state.editing_task_id is not None:
    task = next(
        (t for t in st.session_state.tasks if t["id"] == st.session_state.editing_task_id),
        None,
    )
    if task is None:
        st.session_state.editing_task_id = None
        st.rerun()

    if st.button("‹  Back", key="back_btn"):
        cancel_edit()
        st.rerun()

    st.markdown(f'<div class="todo-date">{date_str}</div>', unsafe_allow_html=True)

    with st.container(border=True):
        st.text_input(
            "Edit task",
            value=task["text"],
            key=f"edit_input_{task['id']}",
            label_visibility="collapsed",
        )
        _, btn_col = st.columns([3, 1])
        with btn_col:
            st.button(
                "Edit",
                type="primary",
                use_container_width=True,
                on_click=save_edited_task,
                args=(task["id"],),
            )

# -----------------------------------------------------------------------------
# SCREEN 1: MAIN TO-DO LIST VIEW
# -----------------------------------------------------------------------------
else:
    st.markdown('<div class="todo-title">☀️ To Do List</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="todo-date">{date_str}</div>', unsafe_allow_html=True)

    # Add-Task Card
    with st.container(border=True):
        st.text_input(
            "Add task",
            placeholder="Add task",
            key="new_task_input",
            label_visibility="collapsed",
            on_change=add_task,
        )
        _, btn_col = st.columns([3, 1])
        with btn_col:
            st.button(
                "Add",
                type="primary",
                use_container_width=True,
                on_click=add_task,
            )

    # Task Rows
    if not st.session_state.tasks:
        st.markdown(
            '<p style="color:#E8EBFF; text-align:center; margin-top:24px;">No tasks yet. Add one above!</p>',
            unsafe_allow_html=True,
        )
    else:
        for task in st.session_state.
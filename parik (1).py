from datetime import datetime
import streamlit as st

st.set_page_config(page_title="To Do List", page_icon="☀️", layout="centered")

# Initialize state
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

if "edit_id" not in st.session_state:
    st.session_state.edit_id = None


def add_task() -> None:
    text = st.session_state.get("new_task", "").strip()
    if text:
        new_item = {"id": st.session_state.next_id, "text": text, "done": False}
        st.session_state.tasks.insert(0, new_item)
        st.session_state.next_id += 1
        st.session_state.new_task = ""


def toggle_task(tid: int) -> None:
    for item in st.session_state.tasks:
        if item["id"] == tid:
            item["done"] = not item["done"]
            break


def delete_task(tid: int) -> None:
    st.session_state.tasks = [
        t for t in st.session_state.tasks if t["id"] != tid
    ]


def start_edit(tid: int) -> None:
    st.session_state.edit_id = tid


def cancel_edit() -> None:
    st.session_state.edit_id = None


def save_edit(tid: int) -> None:
    updated = st.session_state.get(f"edit_box_{tid}", "").strip()
    if updated:
        for item in st.session_state.tasks:
            if item["id"] == tid:
                item["text"] = updated
                break
    st.session_state.edit_id = None


# Styling
st.markdown(
    """
    <style>
    #MainMenu, header, footer {visibility: hidden;}
    .stApp {
        background: linear-gradient(180deg, #5A67E0 0%, #7C88F4 100%);
    }
    .block-container {
        max-width: 420px !important;
        padding-top: 2rem !important;
    }
    .todo-title {
        color: #FFFFFF;
        font-size: 1.55rem;
        font-weight: 700;
        margin: 0;
    }
    .todo-date {
        color: #E8EBFF;
        font-size: 0.85rem;
        margin: 4px 0 18px 0;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF;
        border-radius: 10px !important;
        border: none !important;
        box-shadow: 0 2px 6px rgba(34, 43, 105, 0.12);
        padding: 4px 8px;
        margin-bottom: 10px;
    }
    div[data-testid="stTextInput"] input {
        background-color: #FFFFFF !important;
        color: #333745 !important;
        border: 1px solid #D2D6E2 !important;
        border-radius: 6px !important;
    }
    button[kind="primary"] {
        background-color: #606EE2 !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
    }
    button[kind="secondary"] {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        padding: 2px 6px !important;
    }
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
    div[data-testid="stCheckbox"] {
        padding-top: 5px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

date_str = datetime.now().strftime("%A, %d %b %Y")
tasks_list = st.session_state.tasks

# Screen 2: Edit Task View
if st.session_state.edit_id is not None:
    current = next(
        (t for t in tasks_list if t["id"] == st.session_state.edit_id),
        None,
    )
    if current is None:
        st.session_state.edit_id = None
        st.rerun()

    if st.button("‹  Back", key="back_btn"):
        cancel_edit()
        st.rerun()

    st.markdown(f'<div class="todo-date">{date_str}</div>', unsafe_allow_html=True)

    with st.container(border=True):
        st.text_input(
            "Edit task",
            value=current["text"],
            key=f"edit_box_{current['id']}",
            label_visibility="collapsed",
        )
        _, btn_col = st.columns([3, 1])
        with btn_col:
            st.button(
                "Edit",
                type="primary",
                use_container_width=True,
                on_click=save_edit,
                args=(current["id"],),
            )

# Screen 1: Main To-Do List View
else:
    st.markdown('<div class="todo-title">☀️ To Do List</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="todo-date">{date_str}</div>', unsafe_allow_html=True)

    with st.container(border=True):
        st.text_input(
            "Add task",
            placeholder="Add task",
            key="new_task",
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

    if not tasks_list:
        st.markdown(
            '<p style="color:#E8EBFF; text-align:center;">No tasks yet.</p>',
            unsafe_allow_html=True,
        )
    else:
        for task in tasks_list:
            tid = task["id"]
            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([0.11, 0.67, 0.11, 0.11])

                with c1:
                    st.checkbox(
                        "Done",
                        value=task["done"],
                        key=f"cb_{tid}",
                        label_visibility="collapsed",
                        on_change=toggle_task,
                        args=(tid,),
                    )

                with c2:
                    style = "task-done" if task["done"] else "task-active"
                    st.markdown(
                        f'<div class="{style}">{task["text"]}</div>',
                        unsafe_allow_html=True,
                    )

                with c3:
                    st.button(
                        "📝",
                        key=f"ed_{tid}",
                        on_click=start_edit,
                        args=(tid,),
                    )

                with c4:
                    st.button(
                        "🗑️",
                        key=f"dl_{tid}",
                        on_click=delete_task,
                        args=(tid,),
                    )
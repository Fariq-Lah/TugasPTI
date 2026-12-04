from datetime import datetime
import json
from pathlib import Path
import sys
import threading
import time
import tkinter as tk
from tkinter import font as tkfont

try:
    import pyautogui
    pyautogui.FAILSAFE = True
except Exception:
    pyautogui = None


DATA_FILE = Path(__file__).with_name("tasks.json")


def draw_rounded_rect(canvas: tk.Canvas, x1: int, y1: int, x2: int, y2: int, r: int = 10, **kwargs) -> int:
    """Draws a smooth polygon-approximated rounded rectangle on a Tkinter Canvas."""
    points = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


class GradientCanvas(tk.Canvas):
    """Canvas that renders a vertical linear gradient background."""

    def __init__(self, parent, color_top: str = "#5A67E0", color_bottom: str = "#7C88F4", **kwargs):
        super().__init__(parent, highlightthickness=0, bd=0, **kwargs)
        self.color_top = color_top
        self.color_bottom = color_bottom
        self.bind("<Configure>", self._draw_gradient)

    def _draw_gradient(self, event=None) -> None:
        self.delete("gradient")
        width = self.winfo_width()
        height = self.winfo_height()
        if width <= 1 or height <= 1:
            return

        r1, g1, b1 = self.winfo_rgb(self.color_top)
        r2, g2, b2 = self.winfo_rgb(self.color_bottom)

        steps = max(height // 2, 1)
        for i in range(steps):
            ratio = i / steps
            r = int((r1 + (r2 - r1) * ratio) / 256)
            g = int((g1 + (g2 - g1) * ratio) / 256)
            b = int((b1 + (b2 - b1) * ratio) / 256)
            color = f"#{r:02x}{g:02x}{b:02x}"
            y0 = int(i * (height / steps))
            y1 = int((i + 1) * (height / steps)) + 1
            self.create_rectangle(0, y0, width, y1, fill=color, outline="", tags="gradient")
        self.tag_lower("gradient")


class TaskStorage:
    """Handles persistent JSON storage for tasks."""

    DEFAULT_TASKS = [
        {"id": 1, "text": "istirahat", "done": False},
        {"id": 2, "text": "kerja", "done": False},
        {"id": 3, "text": "sarapan", "done": False},
        {"id": 4, "text": "mandi", "done": True},
        {"id": 5, "text": "olahraga", "done": True},
        {"id": 6, "text": "bangun tidur", "done": True},
    ]

    def __init__(self, filepath: Path = DATA_FILE):
        self.filepath = filepath

    def load(self) -> list[dict]:
        if not self.filepath.exists():
            self.save(self.DEFAULT_TASKS)
            return [dict(item) for item in self.DEFAULT_TASKS]
        try:
            data = json.loads(self.filepath.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [
                    {
                        "id": int(item["id"]),
                        "text": str(item["text"]),
                        "done": bool(item.get("done", False)),
                    }
                    for item in data
                    if "id" in item and "text" in item
                ]
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return [dict(item) for item in self.DEFAULT_TASKS]

    def save(self, tasks: list[dict]) -> None:
        try:
            self.filepath.write_text(
                json.dumps(tasks, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError as exc:
            print(f"Warning: Unable to save tasks to {self.filepath}: {exc}")


class TodoApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("To Do List")
        self.win_width = 390
        self.win_height = 680
        self.root.resizable(False, False)
        self._center_window()

        # Persistent State
        self.storage = TaskStorage()
        self.tasks = self.storage.load()
        self._next_id = max((t["id"] for t in self.tasks), default=0) + 1
        self.editing_task_id: int | None = None
        self.scroll_offset = 0
        self.max_scroll = 0
        self.date_subtitle = datetime.now().strftime("%A, %d %b %Y")

        # Fonts
        self.font_header = tkfont.Font(family="Segoe UI", size=15, weight="bold")
        self.font_date = tkfont.Font(family="Segoe UI", size=9)
        self.font_input = tkfont.Font(family="Segoe UI", size=11)
        self.font_btn = tkfont.Font(family="Segoe UI", size=10, weight="bold")
        self.font_task = tkfont.Font(family="Segoe UI", size=11)
        self.font_task_done = tkfont.Font(family="Segoe UI", size=11, overstrike=True)
        self.font_empty = tkfont.Font(family="Segoe UI", size=10, slant="italic")

        # Root Gradient Canvas
        self.canvas = GradientCanvas(self.root, width=self.win_width, height=self.win_height)
        self.canvas.pack(fill="both", expand=True)

        # Mouse wheel scrolling support for long task lists
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)
        self.root.bind_all("<Button-4>", lambda _: self._scroll_by(-30))
        self.root.bind_all("<Button-5>", lambda _: self._scroll_by(30))

        self.render_main_view()

    def _center_window(self) -> None:
        """Uses pyautogui to query screen resolution and center the window."""
        if pyautogui is not None:
            screen_w, screen_h = pyautogui.size()
        else:
            screen_w = self.root.winfo_screenwidth()
            screen_h = self.root.winfo_screenheight()

        x = max((screen_w - self.win_width) // 2, 0)
        y = max((screen_h - self.win_height) // 2, 0)
        self.root.geometry(f"{self.win_width}x{self.win_height}+{x}+{y}")

    def _clear_ui(self) -> None:
        for widget in self.canvas.winfo_children():
            widget.destroy()
        self.canvas.delete("ui")

    def _on_mousewheel(self, event) -> None:
        if self.editing_task_id is not None:
            return
        delta = -1 * (event.delta // 120) * 30 if event.delta else 0
        if delta != 0:
            self._scroll_by(delta)

    def _scroll_by(self, delta: int) -> None:
        if self.editing_task_id is not None or self.max_scroll <= 0:
            return
        new_offset = max(0, min(self.scroll_offset + delta, self.max_scroll))
        if new_offset != self.scroll_offset:
            self.scroll_offset = new_offset
            self.render_main_view()


    def render_main_view(self) -> None:
        self._clear_ui()
        self.editing_task_id = None
        pad_x = 18

        # Scrollable Task List Area (drawn first so top header/card stays pinned on top)
        list_top = 200
        row_height = 48
        row_gap = 10
        visible_height = self.win_height - list_top - 14
        total_content_height = max(len(self.tasks) * (row_height + row_gap) - row_gap, 0)
        self.max_scroll = max(total_content_height - visible_height, 0)
        self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        if not self.tasks:
            self.canvas.create_text(
                self.win_width // 2, list_top + 40,
                text="No tasks yet. Add one above!",
                fill="#E8EBFF", font=self.font_empty, tags="ui"
            )
        else:
            for idx, task in enumerate(self.tasks):
                y1 = list_top + idx * (row_height + row_gap) - self.scroll_offset
                y2 = y1 + row_height
                if y2 < list_top - 10 or y1 > self.win_height:
                    continue
                self._render_task_row(task, pad_x, y1, self.win_width - pad_x, y2)

        # Top Pinned Header Backdrop (masks scrolled cards cleanly)
        self.canvas.create_rectangle(
            0, 0, self.win_width, list_top - 6,
            fill="#5E6BE3", outline="", tags="ui"
        )

        # Header: Sun icon + Title + Live Date
        self.canvas.create_text(
            pad_x, 26, anchor="w", text="☀  To Do List",
            fill="#FFFFFF", font=self.font_header, tags="ui"
        )
        self.canvas.create_text(
            pad_x, 50, anchor="w", text=self.date_subtitle,
            fill="#E8EBFF", font=self.font_date, tags="ui"
        )

        # Add-Task White Card
        card_top = 74
        card_bottom = 184
        draw_rounded_rect(
            self.canvas, pad_x, card_top, self.win_width - pad_x, card_bottom,
            r=10, fill="#FFFFFF", outline="", tags="ui"
        )

        # Input Box inside Add Card
        input_border = tk.Frame(self.canvas, bg="#D2D6E2", bd=0)
        self.task_entry = tk.Entry(
            input_border, font=self.font_input, fg="#8E93A6", bg="#FFFFFF",
            relief="flat", insertbackground="#333333"
        )
        self.task_entry.pack(fill="both", expand=True, padx=1, pady=1, ipady=6)
        self._set_placeholder()

        self.task_entry.bind("<FocusIn>", self._on_entry_focus_in)
        self.task_entry.bind("<FocusOut>", self._on_entry_focus_out)
        self.task_entry.bind("<Return>", lambda _: self.add_task())

        self.canvas.create_window(
            pad_x + 14, card_top + 16, anchor="nw",
            width=self.win_width - (pad_x * 2) - 28, height=36,
            window=input_border, tags="ui"
        )

        # "Add" Button
        add_btn = tk.Button(
            self.canvas, text="Add", font=self.font_btn,
            bg="#606EE2", fg="#FFFFFF", activebackground="#4F5DD1", activeforeground="#FFFFFF",
            relief="flat", cursor="hand2", command=self.add_task
        )
        self.canvas.create_window(
            self.win_width - pad_x - 14, card_bottom - 14, anchor="se",
            width=66, height=32, window=add_btn, tags="ui"
        )

    def _render_task_row(self, task: dict, x1: int, y1: int, x2: int, y2: int) -> None:
        mid_y = (y1 + y2) // 2
        draw_rounded_rect(
            self.canvas, x1, y1, x2, y2,
            r=8, fill="#FFFFFF", outline="", tags="ui"
        )

        # Custom Checkbox (16x16)
        cb_x1, cb_y1 = x1 + 14, mid_y - 8
        cb_x2, cb_y2 = cb_x1 + 16, cb_y1 + 16
        cb_tag = f"cb_{task['id']}"

        if task["done"]:
            draw_rounded_rect(
                self.canvas, cb_x1, cb_y1, cb_x2, cb_y2,
                r=4, fill="#1E88E5", outline="#1E88E5", tags=("ui", cb_tag)
            )
            self.canvas.create_text(
                (cb_x1 + cb_x2) // 2, mid_y, text="✓",
                fill="#FFFFFF", font=("Segoe UI", 9, "bold"), tags=("ui", cb_tag)
            )
        else:
            draw_rounded_rect(
                self.canvas, cb_x1, cb_y1, cb_x2, cb_y2,
                r=4, fill="#FFFFFF", outline="#B8BDCB", width=1, tags=("ui", cb_tag)
            )

        self.canvas.tag_bind(cb_tag, "<Button-1>", lambda _, tid=task["id"]: self.toggle_task(tid))

        # Task Label
        text_tag = f"txt_{task['id']}"
        self.canvas.create_text(
            cb_x2 + 10, mid_y, anchor="w", text=task["text"],
            fill="#B5B9C7" if task["done"] else "#333745",
            font=self.font_task_done if task["done"] else self.font_task,
            tags=("ui", text_tag)
        )
        self.canvas.tag_bind(text_tag, "<Button-1>", lambda _, tid=task["id"]: self.toggle_task(tid))

        # Delete Button (Red Trash Icon)
        del_btn = tk.Label(
            self.canvas, text="🗑", font=("Segoe UI", 11),
            fg="#E55353", bg="#FFFFFF", cursor="hand2"
        )
        del_btn.bind("<Button-1>", lambda _, tid=task["id"]: self.delete_task(tid))
        self.canvas.create_window(x2 - 14,
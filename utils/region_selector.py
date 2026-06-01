# region_selector.py
"""手动框选截图区域工具 - 新增逐个点击标记 A/B/C/D 选项位置"""

import tkinter as tk
from tkinter import font as tkfont
from PIL import Image, ImageTk
import pyautogui

HANDLE_SIZE = 8
MIN_SIZE = 20


class RegionSelector:
    """全屏选区工具：屏幕实景背景 + 拖拽框选"""

    def __init__(self, title="框选区域"):
        self._title = title
        self._bg_image = pyautogui.screenshot()
        self.root = tk.Tk()
        self.root.title(title)
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg="#000000")
        self._tk_bg = ImageTk.PhotoImage(self._bg_image)

        self.canvas = tk.Canvas(
            self.root, highlightthickness=0, bg="#000000", cursor="cross"
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self._bg_item = self.canvas.create_image(0, 0, anchor="nw", image=self._tk_bg)

        # 顶部标题
        self.title_frame = tk.Frame(self.root, bg="#1a1a2e", bd=0)
        self.title_frame.place(relx=0.5, rely=0, anchor="n", y=10, width=660, height=40)
        self.title_label = tk.Label(
            self.title_frame,
            text=f"  {self._title}",
            font=tkfont.Font(family="Microsoft YaHei", size=16, weight="bold"),
            fg="#00ff88", bg="#1a1a2e",
        )
        self.title_label.pack(expand=True)

        # 底部信息
        self.info_frame = tk.Frame(self.root, bg="#1a1a2e", bd=0)
        self.info_frame.place(relx=0.5, rely=1.0, anchor="s", y=-30, width=640, height=56)
        self.info_label = tk.Label(
            self.info_frame,
            text="拖拽框选  |  拖边/角调整  |  拖内部移动  |  Enter=确认  Esc=取消  ↑↓←→=微调",
            font=tkfont.Font(family="Consolas", size=12),
            fg="#00ff88", bg="#1a1a2e",
        )
        self.info_label.pack(expand=True)

        self.x1 = self.y1 = self.x2 = self.y2 = 0
        self.has_selection = False
        self._drag_mode = None
        self._drag_start_x = 0
        self._drag_start_y = 0
        self._drag_start_rect = (0, 0, 0, 0)
        self.region = None
        self._dim_fill = "#000000"
        self._dim_stipple = "gray50"
        self._border_color = "#00ff88"
        self._handle_fill = "#00ff88"
        self._handle_border = "#006633"

        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Motion>", self._on_motion)
        self.root.bind("<Return>", self._on_confirm)
        self.root.bind("<Escape>", self._on_cancel)
        self.root.bind("<KeyPress>", self._on_key)
        self.root.focus_force()
        self._redraw()

    def _on_press(self, event):
        wx, wy = event.x, event.y
        if not self.has_selection:
            self._drag_mode = "draw"
            self._drag_start_x, self._drag_start_y = wx, wy
            self.x1 = self.y1 = self.x2 = self.y2 = 0
        else:
            self._drag_mode = self._hit_test(wx, wy)
            self._drag_start_x, self._drag_start_y = wx, wy
            self._drag_start_rect = (self.x1, self.y1, self.x2, self.y2)
        self._redraw()

    def _on_drag(self, event):
        wx, wy = event.x, event.y
        dx = wx - self._drag_start_x
        dy = wy - self._drag_start_y
        if self._drag_mode == "draw":
            self.x1 = min(self._drag_start_x, wx)
            self.y1 = min(self._drag_start_y, wy)
            self.x2 = max(self._drag_start_x, wx)
            self.y2 = max(self._drag_start_y, wy)
            self.has_selection = (self.x2 - self.x1 >= MIN_SIZE and self.y2 - self.y1 >= MIN_SIZE)
        elif self._drag_mode == "move":
            ox1, oy1, ox2, oy2 = self._drag_start_rect
            rw, rh = ox2 - ox1, oy2 - oy1
            sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            self.x1 = max(0, min(ox1 + dx, sw - rw))
            self.y1 = max(0, min(oy1 + dy, sh - rh))
            self.x2, self.y2 = self.x1 + rw, self.y1 + rh
        elif self._drag_mode and self._drag_mode.startswith("resize"):
            ox1, oy1, ox2, oy2 = self._drag_start_rect
            sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            if "n" in self._drag_mode:
                ny = max(0, oy1 + dy)
                self.y1 = ny if ox2 - ny >= MIN_SIZE else ox2 - MIN_SIZE
            if "s" in self._drag_mode:
                ny = min(sh, oy2 + dy)
                self.y2 = ny if ny - oy1 >= MIN_SIZE else oy1 + MIN_SIZE
            if "w" in self._drag_mode:
                nx = max(0, ox1 + dx)
                self.x1 = nx if ox2 - nx >= MIN_SIZE else ox2 - MIN_SIZE
            if "e" in self._drag_mode:
                nx = min(sw, ox2 + dx)
                self.x2 = nx if nx - ox1 >= MIN_SIZE else ox1 + MIN_SIZE
        self._redraw()

    def _on_release(self, event):
        self._drag_mode = None
        self._redraw()

    def _on_motion(self, event):
        if not self.has_selection or self._drag_mode:
            return
        mode = self._hit_test(event.x, event.y)
        cursors = {
            "resize_n": "sb_v_double_arrow", "resize_s": "sb_v_double_arrow",
            "resize_w": "sb_h_double_arrow", "resize_e": "sb_h_double_arrow",
            "resize_nw": "size_nw_se", "resize_se": "size_nw_se",
            "resize_ne": "size_ne_sw", "resize_sw": "size_ne_sw",
            "move": "fleur",
        }
        self.canvas.config(cursor=cursors.get(mode, "cross"))

    def _on_key(self, event):
        if not self.has_selection:
            return
        step = 10 if event.state & 0x0004 else 1
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        moved = False
        if event.keysym == "Left" and self.x1 - step >= 0:
            self.x1 -= step; self.x2 -= step; moved = True
        elif event.keysym == "Right" and self.x2 + step <= sw:
            self.x1 += step; self.x2 += step; moved = True
        elif event.keysym == "Up" and self.y1 - step >= 0:
            self.y1 -= step; self.y2 -= step; moved = True
        elif event.keysym == "Down" and self.y2 + step <= sh:
            self.y1 += step; self.y2 += step; moved = True
        if moved:
            self._redraw()

    def _on_confirm(self, event):
        if self.has_selection:
            self.region = (self.x1, self.y1, self.x2 - self.x1, self.y2 - self.y1)
        else:
            print("请先框选一个区域")
        self.root.destroy()

    def _on_cancel(self, event):
        self.region = None
        self.root.destroy()

    def _hit_test(self, wx, wy):
        x1, y1, x2, y2 = self.x1, self.y1, self.x2, self.y2
        hm = HANDLE_SIZE
        if abs(wx - x1) <= hm and abs(wy - y1) <= hm: return "resize_nw"
        if abs(wx - x2) <= hm and abs(wy - y1) <= hm: return "resize_ne"
        if abs(wx - x1) <= hm and abs(wy - y2) <= hm: return "resize_sw"
        if abs(wx - x2) <= hm and abs(wy - y2) <= hm: return "resize_se"
        if abs(wx - x1) <= hm and y1 <= wy <= y2:       return "resize_w"
        if abs(wx - x2) <= hm and y1 <= wy <= y2:       return "resize_e"
        if abs(wy - y1) <= hm and x1 <= wx <= x2:       return "resize_n"
        if abs(wy - y2) <= hm and x1 <= wx <= x2:       return "resize_s"
        if x1 <= wx <= x2 and y1 <= wy <= y2:           return "move"
        return "draw"

    def _redraw(self):
        w, h = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        bg = self._bg_item
        for item in self.canvas.find_all():
            if item != bg:
                self.canvas.delete(item)
        if not self.has_selection:
            self.canvas.create_rectangle(
                0, 0, w, h, fill=self._dim_fill, outline="", stipple=self._dim_stipple,
            )
            return
        x1, y1, x2, y2 = self.x1, self.y1, self.x2, self.y2
        rw, rh = x2 - x1, y2 - y1
        df, ds = self._dim_fill, self._dim_stipple
        if y1 > 0:
            self.canvas.create_rectangle(0, 0, w, y1, fill=df, stipple=ds, outline="")
        if y2 < h:
            self.canvas.create_rectangle(0, y2, w, h, fill=df, stipple=ds, outline="")
        if x1 > 0:
            self.canvas.create_rectangle(0, y1, x1, y2, fill=df, stipple=ds, outline="")
        if x2 < w:
            self.canvas.create_rectangle(x2, y1, w, y2, fill=df, stipple=ds, outline="")
        self.canvas.create_rectangle(
            x1 - 1, y1 - 1, x2 + 1, y2 + 1,
            outline="#88ffcc", width=1, stipple="gray25",
        )
        self.canvas.create_rectangle(
            x1, y1, x2, y2, outline=self._border_color, width=2,
        )
        hs = HANDLE_SIZE
        handles = [
            (x1, y1), ((x1 + x2) // 2, y1), (x2, y1),
            (x1, (y1 + y2) // 2),           (x2, (y1 + y2) // 2),
            (x1, y2), ((x1 + x2) // 2, y2), (x2, y2),
        ]
        for hx, hy in handles:
            self.canvas.create_rectangle(
                hx - hs, hy - hs, hx + hs, hy + hs,
                fill=self._handle_fill, outline=self._handle_border, width=1,
            )
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        self.canvas.create_rectangle(
            cx - 55, cy - 13, cx + 55, cy + 13, fill=self._border_color, outline="",
        )
        self.canvas.create_text(
            cx, cy, text=f"{rw} × {rh}", fill="#000000", font=("Consolas", 12, "bold"),
        )
        fs = 9
        self.canvas.create_text(x1 - 4, y1 - 4, text=f"({x1},{y1})", anchor="se", fill="#ffffff", font=("Consolas", fs))
        self.canvas.create_text(x2 + 4, y1 - 4, text=f"({x2},{y1})", anchor="sw", fill="#ffffff", font=("Consolas", fs))
        self.canvas.create_text(x1 - 4, y2 + 4, text=f"({x1},{y2})", anchor="ne", fill="#ffffff", font=("Consolas", fs))
        self.canvas.create_text(x2 + 4, y2 + 4, text=f"({x2},{y2})", anchor="nw", fill="#ffffff", font=("Consolas", fs))

    def run(self):
        self.root.mainloop()
        return self.region


def select_region(title="框选区域"):
    """单次框选，返回 (x, y, width, height) 或 None"""
    print(f"\n  {title}")
    print("  拖拽鼠标框选 | 拖边/角调整 | Enter=确认  Esc=取消")
    selector = RegionSelector(title=title)
    result = selector.run()
    if result:
        print(f"  已选择: {result}")
    else:
        print("  已取消")
    return result


def select_setup_regions():
    """框选题目区域（含题目+选项，发给AI，AI自动识别答案和选项位置）

    Returns:
        dict: {
            "question": (x, y, w, h),  # 截图发给AI，AI自动识别答案+选项位置
        }
        选择 None 则返回 None
    """
    regions = {}

    r = select_region("框选题目区域（题目+选项，AI 将自动识别答案和点击位置）")
    if r is None:
        return None
    regions["question"] = r

    return regions


if __name__ == "__main__":
    result = select_setup_regions()
    if result:
        print(f"\n配置完成:")
        print(f"  题目区域:  {result['question']}")
        print(f"  下一题按钮: {result['next_btn']}")
    else:
        print("未完成配置")
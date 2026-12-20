import ctypes
import json
import math
import os
from pathlib import Path
import subprocess
import threading
import time
import tkinter as tk
from typing import Callable, Optional


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_ulong),
        ("wParamL", ctypes.c_ushort),
        ("wParamH", ctypes.c_ushort),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_ulong),
        ("union", _INPUT_UNION),
    ]


MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010

DEFAULT_RADIAL_CONFIG_PATH = Path("radial_menu_config.json")


def get_cursor_pos() -> tuple[int, int]:
    pt = POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return int(pt.x), int(pt.y)


def set_cursor_pos(x: int, y: int) -> None:
    ctypes.windll.user32.SetCursorPos(int(x), int(y))


def _send_mouse_flags(flags: int) -> None:
    user32 = ctypes.windll.user32
    inp = INPUT(type=0, union=_INPUT_UNION(mi=MOUSEINPUT(0, 0, 0, flags, 0, 0)))
    sent = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    if sent == 0:
        user32.mouse_event(flags, 0, 0, 0, 0)


def start_windows_drag(x: Optional[int] = None, y: Optional[int] = None) -> None:
    """Presses and holds the left mouse button to start dragging."""
    if x is not None and y is not None:
        set_cursor_pos(x, y)
        time.sleep(0.015)
    _send_mouse_flags(MOUSEEVENTF_LEFTDOWN)


def end_windows_drag(x: Optional[int] = None, y: Optional[int] = None) -> None:
    """Releases the left mouse button to drop the dragged item."""
    if x is not None and y is not None:
        set_cursor_pos(x, y)
        time.sleep(0.015)
    _send_mouse_flags(MOUSEEVENTF_LEFTUP)


def launch_windows_app(target: str) -> bool:
    """Launches a Windows executable, URI scheme (e.g., ms-settings:), file, or URL."""
    cmd = target.strip()
    if not cmd:
        return False
    try:
        if cmd.startswith(("http://", "https://", "ms-")) or os.path.exists(cmd):
            os.startfile(cmd)
            return True
        subprocess.Popen(cmd, shell=True)
        return True
    except Exception as exc:
        print(f"[RadialMenu] Failed to launch '{cmd}': {exc}")
        return False


def execute_windows_mouse_action(
    action: str,
    x: Optional[int] = None,
    y: Optional[int] = None,
) -> None:
    """Dispatches a native Win32 mouse action or launches an application."""
    if action.startswith("app:"):
        launch_windows_app(action[4:])
        return

    if x is not None and y is not None:
        set_cursor_pos(x, y)
        time.sleep(0.015)

    if action == "left_click":
        _send_mouse_flags(MOUSEEVENTF_LEFTDOWN)
        time.sleep(0.015)
        _send_mouse_flags(MOUSEEVENTF_LEFTUP)
    elif action == "double_click":
        for _ in range(2):
            _send_mouse_flags(MOUSEEVENTF_LEFTDOWN)
            time.sleep(0.015)
            _send_mouse_flags(MOUSEEVENTF_LEFTUP)
            time.sleep(0.045)
    elif action == "right_click":
        _send_mouse_flags(MOUSEEVENTF_RIGHTDOWN)
        time.sleep(0.015)
        _send_mouse_flags(MOUSEEVENTF_RIGHTUP)


def get_default_radial_pages() -> list[dict]:
    """Returns the default 3-page radial menu definition (Mouse, Edit, Apps)."""
    return [
        {
            "name": "MOUSE",
            "items": [
                {"action": "scroll_toggle", "display": "Scroll Mode", "title": "SCROLL", "subtitle": "Up/Down"},
                {"action": "double_click", "display": "Double Click", "title": "2x CLICK", "subtitle": "Double"},
                {"action": "left_click", "display": "Left Click", "title": "CLICK", "subtitle": "Left"},
                {"action": "right_click", "display": "Right Click", "title": "RIGHT", "subtitle": "Click"},
                {"action": "drag_drop", "display": "Drag & Drop", "title": "DRAG", "subtitle": "Grab/Drop"},
            ],
        },
        {
            "name": "EDIT",
            "items": [
                {"action": "cut", "display": "Cut", "title": "CUT", "subtitle": "Ctrl+X"},
                {"action": "copy", "display": "Copy", "title": "COPY", "subtitle": "Ctrl+C"},
                {"action": "paste", "display": "Paste", "title": "PASTE", "subtitle": "Ctrl+V"},
                {"action": "delete", "display": "Delete", "title": "DELETE", "subtitle": "Del"},
            ],
        },
        {
            "name": "APPS",
            "items": [
                {"action": "app:explorer.exe", "display": "File Explorer", "title": "FILES", "subtitle": "Explorer"},
                {"action": "app:osk.exe", "display": "On-Screen Keyboard", "title": "KEYBOARD", "subtitle": "OSK"},
                {"action": "app:notepad.exe", "display": "Notepad", "title": "NOTEPAD", "subtitle": "Notes"},
                {"action": "app:calc.exe", "display": "Calculator", "title": "CALC", "subtitle": "Math"},
                {"action": "shortcut:voice_typing", "display": "Voice Typing", "title": "DICTATE", "subtitle": "Win+H"},
                {"action": "app:ms-settings:", "display": "Settings", "title": "SETTINGS", "subtitle": "System"},
            ],
        },
    ]


class CrysisRadialMenu:
    """
    Transparent, always-on-top Crysis-style multi-page hexagonal radial HUD centered on the locked cursor.
    - Maximum 7 selections per page (up to 6 action hexagons + 1 always-present Page Change hexagon).
    - Circular page navigation: 1 -> 2 -> 3 -> 1 (or 1 -> 2 -> 3 -> 4 -> 5 -> 1 when pages are added).
    - Hold 2.0s to switch screens or select an action without recalibrating head center.
    """

    WINDOW_SIZE = 360
    HALF_SIZE = WINDOW_SIZE // 2
    HEX_OFFSET = 112
    HEX_RADIUS = 37
    MAX_ACTIONS_PER_PAGE = 6  # + 1 Page Change button = 7 total selections max per page
    TRANSPARENT_KEY = "#010203"
    HOLD_SECONDS = 2.0

    def __init__(
        self,
        on_action_selected: Optional[Callable[[str, int, int], None]] = None,
        on_selection_changed: Optional[Callable[[Optional[str]], None]] = None,
        angle_deadzone: float = 0.75,
        max_tilt_angle: float = 3.2,
        config_path: Optional[Path] = DEFAULT_RADIAL_CONFIG_PATH,
    ):
        self.on_action_selected = on_action_selected
        self.on_selection_changed = on_selection_changed
        self.angle_deadzone = angle_deadzone
        self.max_tilt_angle = max_tilt_angle
        self.config_path = config_path

        self._lock = threading.Lock()
        self._is_open: bool = False
        self._current_page: int = 0
        self._anchor_x: int = 0
        self._anchor_y: int = 0
        self._anchor_pitch: float = 0.0
        self._anchor_yaw: float = 0.0
        self._latest_pitch: float = 0.0
        self._latest_yaw: float = 0.0
        self._tilt_norm_x: float = 0.0
        self._tilt_norm_y: float = 0.0

        self._hover_sector: Optional[str] = None
        self._locked_sector: Optional[str] = None
        self._hover_since: Optional[float] = None
        self._hold_progress: float = 0.0
        self._dirty: bool = False
        self._running: bool = True

        self._page_configs: list[dict] = self._load_pages_from_disk()
        self._compiled_pages: list[dict] = self._compile_pages(self._page_configs)

        self._thread = threading.Thread(target=self._tk_loop, daemon=True)
        self._thread.start()

    def _load_pages_from_disk(self) -> list[dict]:
        if self.config_path is not None and self.config_path.exists():
            try:
                raw = json.loads(self.config_path.read_text(encoding="utf-8"))
                if isinstance(raw, list) and len(raw) >= 1:
                    return self._sanitize_page_configs(raw)
            except Exception as exc:
                print(f"[RadialMenu] Could not read {self.config_path}: {exc}")
        return get_default_radial_pages()

    def _save_pages_to_disk(self, pages: list[dict]) -> None:
        if self.config_path is None:
            return
        try:
            self.config_path.write_text(json.dumps(pages, indent=2), encoding="utf-8")
        except Exception as exc:
            print(f"[RadialMenu] Could not save {self.config_path}: {exc}")

    @classmethod
    def _sanitize_page_configs(cls, pages: list[dict]) -> list[dict]:
        cleaned: list[dict] = []
        for idx, page in enumerate(pages):
            name = str(page.get("name", f"PAGE {idx + 1}")).strip().upper() or f"PAGE {idx + 1}"
            raw_items = page.get("items", [])
            items: list[dict] = []
            for item in raw_items[: cls.MAX_ACTIONS_PER_PAGE]:
                action = str(item.get("action", "left_click")).strip()
                display = str(item.get("display", "Left Click")).strip()
                title = str(item.get("title", display[:8])).strip().upper() or "ACTION"
                subtitle = str(item.get("subtitle", "")).strip()
                items.append({
                    "action": action,
                    "display": display,
                    "title": title,
                    "subtitle": subtitle,
                })
            cleaned.append({"name": name, "items": items})
        return cleaned or get_default_radial_pages()

    @classmethod
    def _compile_pages(cls, page_configs: list[dict]) -> list[dict]:
        """
        Builds symmetrical radial coordinates for each page:
        - Bottom sector (+90 deg) is ALWAYS the circular Page Change button (1->2, 2->3, ..., N->1).
        - Up to 6 action items are spaced evenly around the remaining circle (max 7 selections total).
        """
        compiled: list[dict] = []
        total_pages = len(page_configs)

        for p_idx, page in enumerate(page_configs):
            items = page.get("items", [])[: cls.MAX_ACTIONS_PER_PAGE]
            total_slots = len(items) + 1  # +1 for the mandatory page switch button (max 7)
            step_deg = 360.0 / max(2, total_slots)

            sectors: dict[str, dict] = {}
            for j, item in enumerate(items):
                angle_deg = 90.0 + (j + 1) * step_deg
                rad = math.radians(angle_deg)
                sectors[f"SLOT_{j}"] = {
                    "dx": int(round(cls.HEX_OFFSET * math.cos(rad))),
                    "dy": int(round(cls.HEX_OFFSET * math.sin(rad))),
                    "action": item["action"],
                    "display": item["display"],
                    "title": item["title"],
                    "subtitle": item["subtitle"],
                    "is_page_switch": False,
                }

            next_page_num = ((p_idx + 1) % total_pages) + 1
            sectors["PAGE_NEXT"] = {
                "dx": 0,
                "dy": cls.HEX_OFFSET,
                "action": "next_page",
                "display": f"Page {next_page_num}",
                "title": f"PAGE {next_page_num}",
                "subtitle": "Hold 2s",
                "is_page_switch": True,
            }

            compiled.append({
                "name": page["name"],
                "sectors": sectors,
            })

        return compiled

    def get_pages(self) -> list[dict]:
        """Returns a deep copy of the current page definitions."""
        with self._lock:
            return json.loads(json.dumps(self._page_configs))

    def set_pages(self, pages: list[dict], persist: bool = True) -> list[dict]:
        """Updates all radial menu pages (enforcing max 6 actions + 1 page switch = 7 slots per page)."""
        sanitized = self._sanitize_page_configs(pages)
        compiled = self._compile_pages(sanitized)
        with self._lock:
            self._page_configs = sanitized
            self._compiled_pages = compiled
            if self._current_page >= len(compiled):
                self._current_page = 0
            self._hover_sector = None
            self._locked_sector = None
            self._hover_since = None
            self._hold_progress = 0.0
            self._dirty = True
        if persist:
            self._save_pages_to_disk(sanitized)
        return self.get_pages()

    def add_page(self, name: Optional[str] = None, items: Optional[list[dict]] = None) -> list[dict]:
        """Appends a new page (e.g. Page 4 or Page 5) and updates circular page links automatically."""
        pages = self.get_pages()
        new_num = len(pages) + 1
        page_name = (name or f"CUSTOM {new_num}").strip().upper()
        default_items = items if items is not None else [
            {"action": "left_click", "display": "Left Click", "title": "CLICK", "subtitle": "Left"},
        ]
        pages.append({"name": page_name, "items": default_items[: self.MAX_ACTIONS_PER_PAGE]})
        return self.set_pages(pages, persist=True)

    def remove_page(self, page_index: int) -> list[dict]:
        """Removes a page by index (keeps at least 1 page)."""
        pages = self.get_pages()
        if len(pages) <= 1 or not (0 <= page_index < len(pages)):
            return pages
        pages.pop(page_index)
        return self.set_pages(pages, persist=True)

    def reset_default_pages(self) -> list[dict]:
        """Restores the default 3-page layout (Mouse, Edit, Apps)."""
        return self.set_pages(get_default_radial_pages(), persist=True)

    @property
    def is_open(self) -> bool:
        with self._lock:
            return self._is_open

    def set_tilt_sensitivity(self, deadzone: float = 0.75, max_tilt: float = 3.2) -> None:
        """Adjusts how little head tilt (in degrees) is needed to aim at a sector."""
        with self._lock:
            self.angle_deadzone = max(0.3, float(deadzone))
            self.max_tilt_angle = max(1.2, float(max_tilt))

    def open_at(
        self,
        x: Optional[int] = None,
        y: Optional[int] = None,
        pitch: float = 0.0,
        yaw: float = 0.0,
    ) -> None:
        """Opens the radial menu on Page 1 at (x, y) and locks the neutral head calibration."""
        if x is None or y is None:
            x, y = get_cursor_pos()
        with self._lock:
            self._anchor_x = int(x)
            self._anchor_y = int(y)
            self._anchor_pitch = float(pitch)
            self._anchor_yaw = float(yaw)
            self._latest_pitch = float(pitch)
            self._latest_yaw = float(yaw)
            self._current_page = 0
            self._tilt_norm_x = 0.0
            self._tilt_norm_y = 0.0
            self._hover_sector = None
            self._locked_sector = None
            self._hover_since = None
            self._hold_progress = 0.0
            self._is_open = True
            self._dirty = True

    def _find_best_sector(self, sectors: dict, tx: float, ty: float, mag: float) -> Optional[str]:
        if mag < self.angle_deadzone:
            return None
        best_key = None
        best_score = -1e9
        for key, cfg in sectors.items():
            s_len = max(1e-6, math.hypot(cfg["dx"], cfg["dy"]))
            score = (tx * cfg["dx"] + ty * cfg["dy"]) / s_len
            if score > best_score:
                best_score = score
                best_key = key
        return best_key

    def toggle_page(self, pitch: Optional[float] = None, yaw: Optional[float] = None) -> int:
        """Advances circularly to the next page (1->2->3->...->1) while preserving head-center calibration."""
        now = time.monotonic()
        notify_label: Optional[str] = None

        with self._lock:
            if not self._is_open or not self._compiled_pages:
                return self._current_page

            if pitch is not None:
                self._latest_pitch = float(pitch)
            if yaw is not None:
                self._latest_yaw = float(yaw)

            self._current_page = (self._current_page + 1) % len(self._compiled_pages)
            self._locked_sector = None

            dyaw = self._latest_yaw - self._anchor_yaw
            raw_dpitch = self._latest_pitch - self._anchor_pitch
            dpitch = raw_dpitch * 1.3 if raw_dpitch < 0 else raw_dpitch
            tx, ty = -dyaw, dpitch
            mag = math.hypot(tx, ty)

            new_sectors = self._compiled_pages[self._current_page]["sectors"]
            landed_sector = self._find_best_sector(new_sectors, tx, ty, mag)
            self._hover_sector = landed_sector
            self._hover_since = now if landed_sector is not None else None
            self._hold_progress = 0.0

            if landed_sector:
                sector_cfg = new_sectors[landed_sector]
                notify_label = f"{sector_cfg.get('display', sector_cfg['title'])} (Hold 2s...)"

            self._dirty = True
            new_page = self._current_page

        if self.on_selection_changed is not None:
            self.on_selection_changed(notify_label)
        return new_page

    def update_head_angle(self, pitch: float, yaw: float) -> Optional[str]:
        """
        Tracks head tilt relative to initial calibration:
        - Hold 2.0s on the Page Change hexagon to advance circularly (1 -> 2 -> 3 -> ... -> 1).
        - Hold 2.0s on any action hexagon to lock/select it.
        - Hold 2.0s in center CANCEL ring to clear a locked selection.
        """
        notify_label: Optional[str] = None
        should_notify = False
        now = time.monotonic()

        with self._lock:
            if not self._is_open or not self._compiled_pages:
                return None

            self._latest_pitch = float(pitch)
            self._latest_yaw = float(yaw)

            dyaw = self._latest_yaw - self._anchor_yaw
            raw_dpitch = self._latest_pitch - self._anchor_pitch
            dpitch = raw_dpitch * 1.3 if raw_dpitch < 0 else raw_dpitch

            tx = -dyaw
            ty = dpitch
            mag = math.hypot(tx, ty)

            norm_x = max(-1.0, min(1.0, tx / max(1e-6, self.max_tilt_angle)))
            norm_y = max(-1.0, min(1.0, ty / max(1e-6, self.max_tilt_angle)))

            sectors = self._compiled_pages[self._current_page]["sectors"]
            new_hover = self._find_best_sector(sectors, tx, ty, mag)

            moved_indicator = (
                abs(norm_x - self._tilt_norm_x) > 0.03
                or abs(norm_y - self._tilt_norm_y) > 0.03
            )

            if new_hover != self._hover_sector:
                self._hover_sector = new_hover
                self._hold_progress = 0.0
                self._dirty = True
                should_notify = True

                if new_hover is not None and new_hover != self._locked_sector:
                    self._hover_since = now
                    cfg = sectors[new_hover]
                    notify_label = f"{cfg.get('display', cfg['title'])} (Hold 2s...)"
                elif new_hover is None and self._locked_sector is not None:
                    self._hover_since = now
                    locked_cfg = sectors[self._locked_sector]
                    notify_label = f"{locked_cfg.get('display', locked_cfg['title'])} (Selected)"
                else:
                    self._hover_since = None
                    if self._locked_sector is not None:
                        locked_cfg = sectors[self._locked_sector]
                        notify_label = f"{locked_cfg.get('display', locked_cfg['title'])} (Selected)"
                    else:
                        notify_label = None

            if self._hover_since is not None:
                elapsed = now - self._hover_since
                progress = min(1.0, elapsed / self.HOLD_SECONDS)
                if abs(progress - self._hold_progress) > 0.02:
                    self._hold_progress = progress
                    self._dirty = True

                if elapsed >= self.HOLD_SECONDS:
                    self._hover_since = None
                    self._hold_progress = 0.0
                    self._dirty = True
                    should_notify = True

                    if self._hover_sector is not None and self._hover_sector in sectors:
                        cfg = sectors[self._hover_sector]
                        if cfg.get("is_page_switch", False):
                            # Circular page advance: 1 -> 2 -> 3 -> ... -> 1
                            self._current_page = (self._current_page + 1) % len(self._compiled_pages)
                            self._locked_sector = None
                            new_sectors = self._compiled_pages[self._current_page]["sectors"]
                            landed = self._find_best_sector(new_sectors, tx, ty, mag)
                            self._hover_sector = landed
                            if landed is not None:
                                self._hover_since = now
                                l_cfg = new_sectors[landed]
                                notify_label = f"{l_cfg.get('display', l_cfg['title'])} (Hold 2s...)"
                            else:
                                notify_label = None
                        else:
                            self._locked_sector = self._hover_sector
                            notify_label = f"{cfg.get('display', cfg['title'])} (Selected)"
                    else:
                        self._locked_sector = None
                        notify_label = None

            if moved_indicator:
                self._tilt_norm_x = norm_x
                self._tilt_norm_y = norm_y
                self._dirty = True

            active_result = self._locked_sector or self._hover_sector

        if should_notify and self.on_selection_changed is not None:
            self.on_selection_changed(notify_label)

        return active_result

    def close_and_execute(self) -> Optional[str]:
        """Hides the overlay and executes the action that was locked after the 2.0s hold."""
        with self._lock:
            if not self._is_open:
                return None
            self._is_open = False
            self._dirty = True
            page_idx = self._current_page
            sector = self._locked_sector
            ax, ay = self._anchor_x, self._anchor_y
            self._hover_sector = None
            self._locked_sector = None
            self._hover_since = None
            self._hold_progress = 0.0
            self._tilt_norm_x = 0.0
            self._tilt_norm_y = 0.0

        time.sleep(0.025)
        set_cursor_pos(ax, ay)

        sectors = self._compiled_pages[page_idx]["sectors"]
        if sector is None or sector not in sectors or sectors[sector].get("is_page_switch", False):
            if self.on_selection_changed is not None:
                self.on_selection_changed(None)
            return None

        action = sectors[sector]["action"]
        if self.on_action_selected is not None:
            self.on_action_selected(action, ax, ay)
        else:
            execute_windows_mouse_action(action, ax, ay)
        return action

    def cancel(self) -> None:
        """Dismisses the radial menu without triggering any action."""
        with self._lock:
            if not self._is_open:
                return
            self._is_open = False
            self._dirty = True
            self._hover_sector = None
            self._locked_sector = None
            self._hover_since = None
            self._hold_progress = 0.0
            self._tilt_norm_x = 0.0
            self._tilt_norm_y = 0.0

    @staticmethod
    def _hex_points(cx: float, cy: float, radius: float) -> list[float]:
        """Returns flat-topped hexagon vertices matching the Crysis Nanosuit HUD."""
        pts: list[float] = []
        for i in range(6):
            angle = math.radians(60 * i)
            pts.extend([cx + radius * math.cos(angle), cy + radius * math.sin(angle)])
        return pts

    def _tk_loop(self) -> None:
        root = tk.Tk()
        root.overrideredirect(True)
        root.wm_attributes("-topmost", True)
        root.wm_attributes("-transparentcolor", self.TRANSPARENT_KEY)
        root.configure(bg=self.TRANSPARENT_KEY)
        root.withdraw()

        canvas = tk.Canvas(
            root,
            width=self.WINDOW_SIZE,
            height=self.WINDOW_SIZE,
            bg=self.TRANSPARENT_KEY,
            highlightthickness=0,
        )
        canvas.pack()

        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        last_visible = False

        def _redraw(
            page_idx: int,
            total_pages: int,
            page_name: str,
            sectors: dict,
            hover_sec: Optional[str],
            locked_sec: Optional[str],
            nx: float,
            ny: float,
            progress: float,
            remaining_s: float,
        ) -> None:
            canvas.delete("all")
            c = self.HALF_SIZE

            page_badge = f"{page_idx + 1}/{total_pages} {page_name}"
            canvas.create_text(
                c, c - 44, text=page_badge, fill="#99F6E4", font=("Segoe UI", 8, "bold")
            )

            if locked_sec is not None:
                ring_color = "#10B981"
            elif hover_sec is not None:
                ring_color = "#F59E0B"
            else:
                ring_color = "#5EEAD4"

            canvas.create_oval(c - 34, c - 34, c + 34, c + 34, outline="#134E4A", width=5)
            canvas.create_oval(c - 30, c - 30, c + 30, c + 30, outline=ring_color, width=2)

            if progress > 0.0:
                is_page_hover = bool(
                    hover_sec and hover_sec in sectors and sectors[hover_sec].get("is_page_switch", False)
                )
                if is_page_hover:
                    arc_color = "#38BDF8"
                elif hover_sec is None and locked_sec is not None:
                    arc_color = "#F87171"
                else:
                    arc_color = "#FBBF24"

                canvas.create_arc(
                    c - 34,
                    c - 34,
                    c + 34,
                    c + 34,
                    start=90,
                    extent=-360.0 * progress,
                    style=tk.ARC,
                    outline=arc_color,
                    width=4,
                )

            canvas.create_line(c - 12, c, c - 5, c, fill="#99F6E4", width=1)
            canvas.create_line(c + 5, c, c + 12, c, fill="#99F6E4", width=1)
            canvas.create_line(c, c - 12, c, c - 5, fill="#99F6E4", width=1)
            canvas.create_line(c, c + 5, c, c + 12, fill="#99F6E4", width=1)

            ix = c + (nx * 22.0)
            iy = c + (ny * 22.0)
            if math.hypot(ix - c, iy - c) > 5.0:
                canvas.create_oval(ix - 4, iy - 4, ix + 4, iy + 4, fill="#FBBF24", outline="")

            if progress > 0.0 and remaining_s > 0.0:
                canvas.create_text(
                    c, c + 18, text=f"{remaining_s:.1f}s", fill="#FDE68A", font=("Segoe UI", 8, "bold")
                )
            elif locked_sec is not None:
                canvas.create_text(
                    c, c + 18, text="LOCKED", fill="#6EE7B7", font=("Segoe UI", 7, "bold")
                )
            else:
                canvas.create_text(
                    c, c + 18, text="CANCEL", fill="#CCFBF1", font=("Segoe UI", 7, "bold")
                )

            for key, cfg in sectors.items():
                hx = c + cfg["dx"]
                hy = c + cfg["dy"]
                is_locked = (key == locked_sec)
                is_hovered = (key == hover_sec)
                is_switch = cfg.get("is_page_switch", False)

                if is_locked:
                    dist = max(1e-6, math.hypot(cfg["dx"], cfg["dy"]))
                    ux = cfg["dx"] / dist
                    uy = cfg["dy"] / dist
                    canvas.create_line(
                        c + ux * 32, c + uy * 32, hx, hy, fill="#10B981", width=3
                    )
                    fill_col = "#065F46"
                    outer_col = "#6EE7B7"
                    inner_col = "#10B981"
                    text_col = "#FFFFFF"
                    sub_col = "#A7F3D0"
                    subtitle_text = "SELECTED"
                    radius = self.HEX_RADIUS + 4
                elif is_hovered:
                    dist = max(1e-6, math.hypot(cfg["dx"], cfg["dy"]))
                    ux = cfg["dx"] / dist
                    uy = cfg["dy"] / dist
                    canvas.create_line(
                        c + ux * 32, c + uy * 32, hx, hy, fill="#F59E0B", width=3
                    )
                    fill_col = "#B45309"
                    outer_col = "#FDE68A"
                    inner_col = "#F59E0B"
                    text_col = "#FFFFFF"
                    sub_col = "#FEF3C7"
                    subtitle_text = cfg["subtitle"]
                    radius = self.HEX_RADIUS + 2
                elif is_switch:
                    fill_col = "#162A3A"
                    outer_col = "#38BDF8"
                    inner_col = "#0284C7"
                    text_col = "#E0F2FE"
                    sub_col = "#7DD3FC"
                    subtitle_text = cfg["subtitle"]
                    radius = self.HEX_RADIUS
                else:
                    fill_col = "#112428"
                    outer_col = "#5EEAD4"
                    inner_col = "#1D4E56"
                    text_col = "#E6FFFA"
                    sub_col = "#81E6D9"
                    subtitle_text = cfg["subtitle"]
                    radius = self.HEX_RADIUS

                canvas.create_polygon(
                    self._hex_points(hx, hy, radius),
                    fill=fill_col,
                    outline=outer_col,
                    width=3 if (is_locked or is_hovered) else 2,
                )
                canvas.create_polygon(
                    self._hex_points(hx, hy, radius - 5),
                    fill="",
                    outline=inner_col,
                    width=1,
                )
                canvas.create_text(
                    hx, hy - 6, text=cfg["title"], fill=text_col, font=("Segoe UI", 8, "bold")
                )
                canvas.create_text(
                    hx, hy + 10, text=subtitle_text, fill=sub_col, font=("Segoe UI", 7, "bold")
                )

        def _poll() -> None:
            nonlocal last_visible
            if not self._running:
                root.destroy()
                return

            now = time.monotonic()
            with self._lock:
                visible = self._is_open
                page_idx = self._current_page
                total_pages = len(self._compiled_pages)
                page_data = self._compiled_pages[page_idx]
                page_name = page_data["name"]
                sectors = page_data["sectors"]
                ax, ay = self._anchor_x, self._anchor_y
                hover_sec = self._hover_sector
                locked_sec = self._locked_sector
                nx, ny = self._tilt_norm_x, self._tilt_norm_y
                hover_since = self._hover_since
                dirty = self._dirty
                self._dirty = False

            if visible:
                if hover_since is not None:
                    elapsed = max(0.0, now - hover_since)
                    live_progress = min(1.0, elapsed / self.HOLD_SECONDS)
                    remaining_s = max(0.0, self.HOLD_SECONDS - elapsed)
                    dirty = True
                else:
                    live_progress = 0.0
                    remaining_s = 0.0

                if not last_visible or dirty:
                    left = max(0, min(screen_w - self.WINDOW_SIZE, ax - self.HALF_SIZE))
                    top = max(0, min(screen_h - self.WINDOW_SIZE, ay - self.HALF_SIZE))
                    root.geometry(f"{self.WINDOW_SIZE}x{self.WINDOW_SIZE}+{left}+{top}")
                    _redraw(
                        page_idx,
                        total_pages,
                        page_name,
                        sectors,
                        hover_sec,
                        locked_sec,
                        nx,
                        ny,
                        live_progress,
                        remaining_s,
                    )
                if not last_visible:
                    root.deiconify()
                    root.lift()
                last_visible = True
            else:
                if last_visible:
                    root.withdraw()
                    last_visible = False

            root.after(16, _poll)

        root.after(16, _poll)
        root.mainloop()
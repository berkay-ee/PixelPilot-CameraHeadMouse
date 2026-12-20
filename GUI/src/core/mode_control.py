import ctypes
from ctypes import wintypes
import os
import subprocess
import time
from typing import Callable, Optional
import pyautogui

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0

# Win32 Virtual-Key constants for reliable Windows & Media shortcuts
VK_CONTROL = 0x11
VK_UP = 0x26
VK_DOWN = 0x28
VK_D = 0x44
VK_H = 0x48
VK_LWIN = 0x5B
VK_VOLUME_MUTE = 0xAD
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_UP = 0xAF
VK_OEM_PLUS = 0xBB
VK_OEM_MINUS = 0xBD
KEYEVENTF_KEYUP = 0x0002
CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002


def _tap_vk(vk_code: int) -> None:
    user32 = ctypes.windll.user32
    user32.keybd_event(vk_code, 0, 0, 0)
    time.sleep(0.015)
    user32.keybd_event(vk_code, 0, KEYEVENTF_KEYUP, 0)


def _send_vk_combo(modifier_vk: int, key_vk: int) -> None:
    user32 = ctypes.windll.user32
    user32.keybd_event(modifier_vk, 0, 0, 0)
    time.sleep(0.02)
    user32.keybd_event(key_vk, 0, 0, 0)
    time.sleep(0.02)
    user32.keybd_event(key_vk, 0, KEYEVENTF_KEYUP, 0)
    time.sleep(0.015)
    user32.keybd_event(modifier_vk, 0, KEYEVENTF_KEYUP, 0)


def _set_clipboard_unicode(text: str) -> bool:
    """Copies arbitrary UTF-16LE Unicode text to the Windows clipboard safely."""
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = wintypes.LPVOID
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE

    encoded = text.encode("utf-16-le") + b"\x00\x00"
    if not user32.OpenClipboard(None):
        return False
    try:
        user32.EmptyClipboard()
        h_mem = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(encoded))
        if not h_mem:
            return False
        ptr = kernel32.GlobalLock(h_mem)
        if not ptr:
            return False
        ctypes.memmove(ptr, encoded, len(encoded))
        kernel32.GlobalUnlock(h_mem)
        user32.SetClipboardData(CF_UNICODETEXT, h_mem)
        return True
    finally:
        user32.CloseClipboard()


class InteractionModeController:
    """
    Manages persistent hands-free cursor modes (Left/Right/Double Click, Drag & Drop, Scroll Mode,
    Copy/Paste/Cut/Delete), quick text snippets, OS shortcuts, and application launches.
    """

    CYCLE_MODES = (
        "Left Click",
        "Right Click",
        "Double Click",
        "Drag & Drop",
        "Scroll Mode",
        "Copy",
        "Paste",
        "Cut",
        "Delete",
    )

    RADIAL_ACTION_MAP = {
        "left_click": "Left Click",
        "right_click": "Right Click",
        "double_click": "Double Click",
        "drag_drop": "Drag & Drop",
        "copy": "Copy",
        "paste": "Paste",
        "cut": "Cut",
        "delete": "Delete",
    }

    SHORTCUT_LABELS = {
        "voice_typing": "Voice Typing (Win+H)",
        "browser_back": "Browser: Back",
        "browser_forward": "Browser: Forward",
        "close_tab": "Browser: Close Tab",
        "refresh": "Browser: Refresh",
        "zoom_in": "Browser: Zoom In",
        "zoom_out": "Browser: Zoom Out",
        "switch_window": "Switch Window",
        "show_desktop": "Show Desktop",
        "maximize": "Maximize Window",
        "minimize": "Minimize Window",
        "vol_up": "Volume Up",
        "vol_down": "Volume Down",
        "vol_mute": "Volume Mute",
    }

    APP_DISPLAY_NAMES = {
        "notepad.exe": "Notepad",
        "calc.exe": "Calculator",
        "explorer.exe": "File Explorer",
        "mspaint.exe": "Paint",
        "osk.exe": "On-Screen Keyboard",
        "cmd.exe": "Command Prompt",
        "ms-settings:": "Settings",
    }

    EDIT_MODES = ("Copy", "Paste", "Cut", "Delete")

    def __init__(
        self,
        mouse_controller,
        dwell_clicker=None,
        on_mode_changed: Optional[Callable[[str], None]] = None,
    ):
        self.mouse_controller = mouse_controller
        self.dwell_clicker = dwell_clicker
        self.on_mode_changed = on_mode_changed
        self.active_click_method: str = "dwell"  # "dwell", "blink", or "none"
        self._mode_index: int = 0
        self._is_dragging: bool = False
        self.is_radial_menu_open: bool = False
        self._pending_immediate_exec: bool = False

        if self.dwell_clicker is not None:
            self.dwell_clicker._on_click = self.execute_active_mode

    @property
    def current_mode(self) -> str:
        return self.CYCLE_MODES[self._mode_index]

    @property
    def is_dragging(self) -> bool:
        return self._is_dragging

    def get_current_mode_name(self) -> str:
        if self.current_mode == "Drag & Drop":
            return "Drag & Drop (Holding)" if self._is_dragging else "Drag & Drop (Ready)"
        return self.current_mode

    def _reset_dwell_timer(self) -> None:
        """Clears any active dwell countdown so nothing triggers during or right after menu selection."""
        dc = self.dwell_clicker
        if dc is None:
            return
        if hasattr(dc, "reset") and callable(dc.reset):
            try:
                dc.reset()
            except Exception:
                pass
        for attr in (
            "start_time",
            "_start_time",
            "dwell_start_time",
            "_dwell_start_time",
            "anchor_pos",
            "_anchor_pos",
        ):
            if hasattr(dc, attr):
                setattr(dc, attr, None)

    def set_radial_menu_open(self, is_open: bool) -> None:
        """Deactivates all click, drag/drop, edit, and dwell triggers while the radial menu is open."""
        self.is_radial_menu_open = bool(is_open)
        self._reset_dwell_timer()

        if self.is_radial_menu_open:
            self._pending_immediate_exec = False
            if self.dwell_clicker is not None:
                self.dwell_clicker.enabled = False
        else:
            self._apply_mode_state()
            if self._pending_immediate_exec:
                self._pending_immediate_exec = False
                self.execute_active_mode()

    def release_drag(self) -> None:
        """Releases the left mouse button if a drag-and-drop hold is currently active."""
        if self._is_dragging:
            pyautogui.mouseUp(button="left")
            self._is_dragging = False

    def _launch_application(self, target: str) -> str:
        """Launches a Windows executable, URI scheme, file, or URL and returns a status label."""
        cmd = target.strip()
        if not cmd:
            return self.get_current_mode_name()

        self.release_drag()

        try:
            if cmd.lower() == "osk.exe":
                sys_osk = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "osk.exe")
                os.startfile(sys_osk if os.path.exists(sys_osk) else "osk.exe")
            elif cmd.startswith(("http://", "https://", "ms-")) or os.path.exists(cmd):
                os.startfile(cmd)
            else:
                subprocess.Popen(cmd, shell=True)
        except Exception as exc:
            print(f"[InteractionModeController] Failed to launch '{cmd}': {exc}")

        lower_cmd = cmd.lower()
        if lower_cmd in self.APP_DISPLAY_NAMES:
            friendly = self.APP_DISPLAY_NAMES[lower_cmd]
        elif lower_cmd.startswith(("http://", "https://")):
            friendly = "Web Browser"
        else:
            stem = os.path.splitext(os.path.basename(cmd))[0]
            friendly = stem.capitalize() if stem else cmd

        status_label = f"Opened: {friendly}"
        if self.on_mode_changed:
            self.on_mode_changed(status_label)
        return status_label

    def _execute_shortcut(self, shortcut_key: str) -> str:
        """Dispatches Voice Typing, Browser, Windows, or Media shortcuts immediately on selection."""
        self.release_drag()
        key = shortcut_key.strip().lower()

        if key == "voice_typing":
            _send_vk_combo(VK_LWIN, VK_H)
        elif key == "browser_back":
            pyautogui.hotkey("alt", "left")
        elif key == "browser_forward":
            pyautogui.hotkey("alt", "right")
        elif key == "close_tab":
            pyautogui.hotkey("ctrl", "w")
        elif key == "refresh":
            pyautogui.press("f5")
        elif key == "zoom_in":
            _send_vk_combo(VK_CONTROL, VK_OEM_PLUS)
        elif key == "zoom_out":
            _send_vk_combo(VK_CONTROL, VK_OEM_MINUS)
        elif key == "switch_window":
            pyautogui.hotkey("alt", "tab")
        elif key == "show_desktop":
            _send_vk_combo(VK_LWIN, VK_D)
        elif key == "maximize":
            _send_vk_combo(VK_LWIN, VK_UP)
        elif key == "minimize":
            _send_vk_combo(VK_LWIN, VK_DOWN)
        elif key == "vol_up":
            _tap_vk(VK_VOLUME_UP)
        elif key == "vol_down":
            _tap_vk(VK_VOLUME_DOWN)
        elif key == "vol_mute":
            _tap_vk(VK_VOLUME_MUTE)

        status_label = self.SHORTCUT_LABELS.get(key, f"Shortcut: {shortcut_key}")
        if self.on_mode_changed:
            self.on_mode_changed(status_label)
        return status_label

    def _paste_text_snippet(self, snippet_text: str) -> str:
        """Copies a custom text snippet to the clipboard and pastes it into the active window."""
        self.release_drag()
        if snippet_text and _set_clipboard_unicode(snippet_text):
            time.sleep(0.03)
            pyautogui.hotkey("ctrl", "v")

        preview = snippet_text.strip().splitlines()[0] if snippet_text.strip() else "Text"
        if len(preview) > 18:
            preview = preview[:18] + "..."
        status_label = f"Snippet: {preview}"
        if self.on_mode_changed:
            self.on_mode_changed(status_label)
        return status_label

    def set_mode(self, mode_name: str) -> str:
        """Sets the persistent cursor mode chosen from the radial menu."""
        if mode_name not in self.CYCLE_MODES:
            return self.get_current_mode_name()

        if mode_name != "Drag & Drop":
            self.release_drag()

        self._mode_index = self.CYCLE_MODES.index(mode_name)
        self._apply_mode_state()

        if self.active_click_method == "none" and (
            mode_name in self.EDIT_MODES or mode_name == "Drag & Drop"
        ):
            if self.is_radial_menu_open:
                self._pending_immediate_exec = True
            else:
                self.execute_active_mode()

        return self.get_current_mode_name()

    def set_radial_action(self, action_key: str) -> str:
        """Maps a CrysisRadialMenu action key to mode state, snippet, shortcut, or app."""
        if action_key.startswith("snippet:"):
            return self._paste_text_snippet(action_key[8:])
        if action_key.startswith("shortcut:"):
            return self._execute_shortcut(action_key[9:])
        if action_key.startswith("app:"):
            return self._launch_application(action_key[4:])
        if action_key == "scroll_toggle":
            next_mode = "Left Click" if self.current_mode == "Scroll Mode" else "Scroll Mode"
            return self.set_mode(next_mode)

        target_mode = self.RADIAL_ACTION_MAP.get(action_key, "Left Click")
        return self.set_mode(target_mode)

    def handle_gesture(self, gesture: Optional[str]) -> None:
        if not gesture or self.is_radial_menu_open:
            return

        if gesture in ("left_wink", "right_wink", "both_blink"):
            if self.active_click_method == "blink" and self.current_mode != "Scroll Mode":
                self.execute_active_mode()

    def _apply_mode_state(self) -> None:
        mode = self.current_mode
        is_scroll = (mode == "Scroll Mode")

        if self.mouse_controller is not None:
            self.mouse_controller.is_scrolling = is_scroll
            self.mouse_controller.is_app_switching = False
            self.mouse_controller.scroll_baseline_pitch = None
            self.mouse_controller.switch_baseline_yaw = None

        if self.dwell_clicker is not None:
            self.dwell_clicker._on_click = self.execute_active_mode
            self.dwell_clicker.enabled = (
                not self.is_radial_menu_open
                and self.active_click_method == "dwell"
                and not is_scroll
            )

        if self.on_mode_changed:
            self.on_mode_changed(self.get_current_mode_name())

    def execute_active_mode(self) -> None:
        """Executes the active persistent mode at the cursor only when the radial menu is closed."""
        if self.is_radial_menu_open:
            return

        action = self.current_mode
        if action == "Scroll Mode":
            return

        if action == "Left Click":
            pyautogui.click()
        elif action == "Right Click":
            pyautogui.rightClick()
        elif action == "Double Click":
            pyautogui.doubleClick()
        elif action == "Drag & Drop":
            if not self._is_dragging:
                pyautogui.mouseDown(button="left")
                self._is_dragging = True
            else:
                pyautogui.mouseUp(button="left")
                self._is_dragging = False

            if self.on_mode_changed:
                self.on_mode_changed(self.get_current_mode_name())
        elif action == "Copy":
            pyautogui.hotkey("ctrl", "c")
        elif action == "Paste":
            pyautogui.click()
            time.sleep(0.02)
            pyautogui.hotkey("ctrl", "v")
        elif action == "Cut":
            pyautogui.hotkey("ctrl", "x")
        elif action == "Delete":
            pyautogui.click()
            time.sleep(0.02)
            pyautogui.press("delete")
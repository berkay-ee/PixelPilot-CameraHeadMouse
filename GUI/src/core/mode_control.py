from typing import Callable, Optional
import pyautogui

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0


class InteractionModeController:
    """
    Manages hands-free interaction modes and OS click execution without GUI dependencies.
    Notifies UI layers via the optional `on_mode_changed` callback.
    """

    CYCLE_MODES = ("Left Click", "Right Click", "Double Click", "Scroll Mode", "App Switcher")

    def __init__(
        self,
        mouse_controller,
        dwell_clicker=None,
        on_mode_changed: Optional[Callable[[str], None]] = None,
    ):
        self.mouse_controller = mouse_controller
        self.dwell_clicker = dwell_clicker
        self.on_mode_changed = on_mode_changed
        self.active_click_method: str = "dwell"  # "dwell" or "blink"
        self._mode_index: int = 0

        if self.dwell_clicker is not None:
            self.dwell_clicker._on_click = self.execute_active_mode

    @property
    def current_mode(self) -> str:
        return self.CYCLE_MODES[self._mode_index]

    def get_current_mode_name(self) -> str:
        return self.current_mode

    def handle_gesture(self, gesture: Optional[str]) -> None:
        if not gesture:
            return

        if gesture == "mouth_open":
            if self.current_mode == "App Switcher":
                pyautogui.press("enter")
            self._mode_index = (self._mode_index + 1) % len(self.CYCLE_MODES)
            self._apply_mode_state()
            return

        if gesture in ("left_wink", "right_wink", "both_blink"):
            if self.current_mode == "App Switcher":
                pyautogui.press("enter")
                self._mode_index = 0
                self._apply_mode_state()
            elif self.active_click_method == "blink":
                self.execute_active_mode()

    def _apply_mode_state(self) -> None:
        mode = self.current_mode
        is_scroll = (mode == "Scroll Mode")
        is_app_switch = (mode == "App Switcher")

        if self.mouse_controller is not None:
            self.mouse_controller.is_scrolling = is_scroll
            self.mouse_controller.is_app_switching = is_app_switch
            self.mouse_controller.scroll_baseline_pitch = None
            self.mouse_controller.switch_baseline_yaw = None

        if self.dwell_clicker is not None and self.active_click_method == "dwell":
            self.dwell_clicker.enabled = not (is_scroll or is_app_switch)

        if is_app_switch:
            pyautogui.hotkey("win", "tab")

        if self.on_mode_changed:
            self.on_mode_changed(mode)

    def execute_active_mode(self) -> None:
        action = self.current_mode
        if action in ("Scroll Mode", "App Switcher"):
            return

        if action == "Left Click":
            pyautogui.click()
        elif action == "Right Click":
            pyautogui.rightClick()
        elif action == "Double Click":
            pyautogui.doubleClick()
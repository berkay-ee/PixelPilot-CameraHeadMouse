from dataclasses import dataclass
import ctypes
import math
import threading
import time
import tkinter as tk
from typing import Callable, Optional
import pyautogui

pyautogui.FAILSAFE = False


@dataclass(frozen=True)
class DwellState:
    """Immutable snapshot of the dwell-click state machine."""
    active: bool
    progress: float          # 0.0 to 1.0
    x: int
    y: int
    triggered: bool = False


class DwellStateMachine:
    """
    Pure, UI-independent dwell-click state machine.
    Can be driven by live OS cursor coordinates or synthetic test trajectories.
    """

    def __init__(
        self,
        dwell_time_s: float = 1.5,
        click_radius_px: float = 20.0,
        show_delay_s: float = 0.10,
    ):
        self.dwell_time_s = max(0.05, float(dwell_time_s))
        self.click_radius_px = max(1.0, float(click_radius_px))
        self.show_delay_s = show_delay_s

        self._anchor_x: Optional[int] = None
        self._anchor_y: Optional[int] = None
        self._start_time: float = time.monotonic()
        self._clicked: bool = False

    def reset(self, x: Optional[int] = None, y: Optional[int] = None) -> None:
        """Resets dwell timer and anchor."""
        self._anchor_x = x
        self._anchor_y = y
        self._start_time = time.monotonic()
        self._clicked = False

    def update(self, x: int, y: int, now: Optional[float] = None) -> DwellState:
        """Advances the dwell state machine for cursor position (x, y)."""
        t = time.monotonic() if now is None else now

        if self._anchor_x is None or self._anchor_y is None:
            self._anchor_x, self._anchor_y = x, y
            self._start_time = t
            self._clicked = False
            return DwellState(active=False, progress=0.0, x=x, y=y)

        dist = math.hypot(x - self._anchor_x, y - self._anchor_y)
        if dist > self.click_radius_px:
            self._anchor_x, self._anchor_y = x, y
            self._start_time = t
            self._clicked = False
            return DwellState(active=False, progress=0.0, x=x, y=y)

        if self._clicked:
            return DwellState(active=False, progress=0.0, x=x, y=y)

        elapsed = t - self._start_time
        dwell_duration = max(0.05, float(self.dwell_time_s))
        progress = min(1.0, elapsed / dwell_duration)

        if progress >= 1.0:
            self._clicked = True
            return DwellState(active=False, progress=1.0, x=x, y=y, triggered=True)

        return DwellState(
            active=(elapsed > self.show_delay_s),
            progress=progress,
            x=x,
            y=y,
            triggered=False,
        )


class DwellClicker:
    """
    Facade combining DwellStateMachine with a click-through Tkinter progress ring.
    Maintains compatibility with existing GUI properties: enabled, dwell_time, click_radius.
    """

    def __init__(
        self,
        dwell_time: float = 1.5,
        click_radius: float = 20.0,
        position_provider: Optional[Callable[[], tuple[int, int]]] = None,
        click_callback: Optional[Callable[[], None]] = None,
    ):
        self.enabled: bool = False
        self._is_running: bool = True

        self._machine = DwellStateMachine(dwell_time_s=dwell_time, click_radius_px=click_radius)
        self._get_position = position_provider or (lambda: tuple(pyautogui.position()))
        self._on_click = click_callback or pyautogui.click

        self._root: Optional[tk.Tk] = None
        self._canvas: Optional[tk.Canvas] = None
        self._arc: Optional[int] = None

        self._thread = threading.Thread(target=self._run_overlay, daemon=True)
        self._thread.start()

    @property
    def dwell_time(self) -> float:
        return self._machine.dwell_time_s

    @dwell_time.setter
    def dwell_time(self, value: float) -> None:
        self._machine.dwell_time_s = max(0.05, float(value))

    @property
    def click_radius(self) -> float:
        return self._machine.click_radius_px

    @click_radius.setter
    def click_radius(self, value: float) -> None:
        self._machine.click_radius_px = max(1.0, float(value))

    def reset(self) -> None:
        self._machine.reset()

    def stop(self) -> None:
        """Signals the background overlay loop to shut down cleanly."""
        self._is_running = False

    @staticmethod
    def _set_clickthrough(hwnd: int) -> None:
        """Makes the overlay window completely transparent to mouse events on Windows."""
        try:
            WS_EX_TRANSPARENT = 0x00000020
            WS_EX_LAYERED = 0x00080000
            GWL_EXSTYLE = -20
            user32 = ctypes.windll.user32
            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TRANSPARENT)
        except Exception as e:
            print(f"[DwellClicker] Clickthrough setup error: {e}")

    def _hide_overlay(self) -> None:
        if self._canvas and self._arc is not None:
            self._canvas.itemconfig(self._arc, extent=0)
        if self._root:
            self._root.geometry("10x10+-200+-200")

    def _run_overlay(self) -> None:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

        self._root = tk.Tk()
        self._root.overrideredirect(True)
        self._root.attributes("-topmost", True)
        self._root.attributes("-transparentcolor", "black")
        self._root.config(bg="black")
        self._root.geometry("100x100+-200+-200")

        self._root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(self._root.winfo_id()) or self._root.winfo_id()
        self._set_clickthrough(hwnd)

        self._canvas = tk.Canvas(self._root, width=100, height=100, bg="black", highlightthickness=0)
        self._canvas.pack()
        self._arc = self._canvas.create_arc(
            10, 10, 90, 90, start=90, extent=0, outline="#00ff00", width=6, style=tk.ARC
        )

        self._update_loop()
        self._root.mainloop()

    def _update_loop(self) -> None:
        if not self._is_running:
            if self._root:
                self._root.destroy()
            return

        if not self.enabled:
            self._machine.reset()
            self._hide_overlay()
            self._root.after(100, self._update_loop)
            return

        try:
            curr_x, curr_y = self._get_position()
            state = self._machine.update(curr_x, curr_y)

            if state.triggered:
                self._hide_overlay()
                self._root.update()
                self._on_click()
            elif state.active:
                self._root.geometry(f"100x100+{state.x - 50}+{state.y - 50}")
                color = "#ff3300" if state.progress > 0.8 else "#00ff00"
                self._canvas.itemconfig(self._arc, extent=-360 * state.progress, outline=color)
            else:
                self._hide_overlay()

        except Exception as e:
            print(f"[DwellClicker Error]: {e}")

        self._root.after(30, self._update_loop)
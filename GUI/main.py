from enum import Enum
import os
import sys
import threading
import time
import flet as ft

from src.gui.side_bar import Sidebar
from src.gui.desktop import DesktopPage
from src.gui.scroll import AccessibleScrollContainer
from src.gui.template import COLOR_TEMPLATES
from src.core.dwell_clicker import DwellClicker

APP_NAME = "Pixel Pilot"
APP_VERSION = "v1.0.1-beta"
RELEASE_DATE = "2026-12-12"


class Route(str, Enum):
    DESKTOP = "Desktop"
    CAMERA = "Camera"
    CURSOR_CONTROL = "Cursor Control"
    MOUSE_BINDINGS = "Mouse Bindings"
    RADIAL_MENU = "Radial Menu"
    APPS = "Apps"
    FACE_GESTURE = "Face Gesture"
    TEMPLATES = "Templates"


class SystemProfiler:
    """Background CPU/RAM profiler that exports a headless PDF report."""

    def __init__(self, duration_seconds: int = 60, output_path: str = "system_performance.pdf"):
        self.duration_seconds = duration_seconds
        self.output_path = output_path

    def start_async(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        os.environ["MPLBACKEND"] = "Agg"
        import psutil
        import matplotlib.pyplot as plt

        process = psutil.Process()
        logical_cores = psutil.cpu_count(logical=True) or 1

        cpu_records: list[float] = []
        ram_records: list[float] = []
        time_axis = list(range(self.duration_seconds))

        print(f"\n[System] Hardware detected: {logical_cores} logical threads.")
        print(f"[System] Starting {self.duration_seconds}-second benchmark...")

        for _ in range(self.duration_seconds):
            raw_cpu = process.cpu_percent(interval=1.0)
            cpu_records.append(raw_cpu / logical_cores)
            ram_records.append(process.memory_info().rss / (1024 * 1024))

        avg_cpu = sum(cpu_records) / len(cpu_records)
        peak_ram = max(ram_records)

        print("\n--- BENCHMARK RESULTS ---")
        print(f"Average CPU Utilization: {avg_cpu:.1f}%")
        print(f"Peak Memory (RAM) Footprint: {peak_ram:.1f} MB")
        print("-------------------------\n")

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 5))
        ax1.plot(time_axis, cpu_records, color="#1f77b4", linewidth=2, label="CPU Usage")
        ax1.set_ylabel("CPU Usage (%)", fontweight="bold")
        ax1.set_ylim(0, max(100, max(cpu_records) + 10))
        ax1.grid(True, linestyle="--", alpha=0.7)
        ax1.legend(loc="upper right")

        ax2.plot(time_axis, ram_records, color="#d62728", linewidth=2, label="RAM Footprint")
        ax2.set_xlabel("Time (Seconds)", fontweight="bold")
        ax2.set_ylabel("Memory (MB)", fontweight="bold")
        ax2.grid(True, linestyle="--", alpha=0.7)
        ax2.legend(loc="upper right")

        fig.tight_layout()
        fig.savefig(self.output_path, format="pdf", dpi=300)
        plt.close(fig)
        print(f"[Graph] Saved successfully as '{self.output_path}'")


class PixelPilotApp:
    """Application composition root for the camera-based head-mouse system."""

    def __init__(self, page: ft.Page, mouse_controller=None, profiler: SystemProfiler | None = None):
        t0 = time.perf_counter()
        self.page = page
        self.mouse_controller = mouse_controller
        self.profiler = profiler
        self._secondary_ready = False

        self.current_theme = COLOR_TEMPLATES["light"]
        self._configure_window()

        # 1. Lightweight core service & initial landing view
        self.dwell_clicker = DwellClicker()
        self.dwell_clicker.enabled = False

        self.desktop_page = DesktopPage(
            mouse_controller=self.mouse_controller,
            dwell_clicker=self.dwell_clicker,
            camera_page=None,
            current_theme=self.current_theme,
        )
        self.pages: dict[Route, ft.Control] = {Route.DESKTOP: self.desktop_page}

        # 2. Render window immediately before importing cv2/mediapipe or probing cameras
        self.sidebar = Sidebar(
            on_menu_click=self.change_page,
            current_theme=self.current_theme,
            app_version=APP_VERSION,
            release_date=RELEASE_DATE,
        )
        self.content_area = AccessibleScrollContainer(
            content=self.desktop_page,
            current_theme=self.current_theme,
            padding=30,
        )
        self.main_layout = ft.Row(
            [self.sidebar, self.content_area],
            expand=True,
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        self.page.add(self.main_layout)
        self.page.update()
        print(f"[Startup] Window visible in {time.perf_counter() - t0:.2f}s")

        # 3. Initialize remaining pages after first paint, then load tracker in background
        self._ensure_secondary_pages(t0)

        if self.mouse_controller is None:
            self._init_tracker_async(t0)

        if self.profiler is not None:
            self.profiler.start_async()

    def _ensure_secondary_pages(self, t0: float | None = None) -> None:
        if self._secondary_ready:
            return

        t_step = time.perf_counter()
        from src.gui.mouse_bindings import MouseBindingsPage
        from src.gui.camera_page import CameraPage
        from src.gui.radial_menu_page import RadialMenuPage
        from src.gui.gesture_determine import GestureDeterminePage
        from src.gui.CamCursor_control import CursorControlPage
        from src.gui.apps import AppsPage
        from src.gui.template import TemplatePage

        self.mouse_bindings_page = MouseBindingsPage(
            dwell_clicker=self.dwell_clicker,
            on_click_method_changed=self._on_click_method_changed,
            current_theme=self.current_theme,
        )
        if hasattr(self.mouse_bindings_page, "select_click_method"):
            self.mouse_bindings_page.select_click_method("none")
        else:
            self.mouse_bindings_page.active_click_method = "none"
        if hasattr(self.mouse_bindings_page, "build_ui"):
            self.mouse_bindings_page.build_ui()
        self.dwell_clicker.enabled = False

        self.camera_page = CameraPage(
            main_page=self.page,
            mouse_controller=self.mouse_controller,
            mouse_bindings_page=self.mouse_bindings_page,
            current_theme=self.current_theme,
        )
        self.camera_page.executor.active_click_method = "none"
        self.camera_page.desktop_page = self.desktop_page
        self.desktop_page.camera_page = self.camera_page

        if hasattr(self.desktop_page, "update_radial_action"):
            self.desktop_page.update_radial_action(self.camera_page.active_radial_action_label)

        self.radial_menu_page = RadialMenuPage(
            radial_menu=self.camera_page.radial_menu,
            current_theme=self.current_theme,
        )

        self.gesture_determine_page = GestureDeterminePage(
            mouse_controller=self.mouse_controller,
            gesture_engine=self.camera_page.gesture_engine,
            current_theme=self.current_theme,
        )
        self.camera_page.gesture_determine_page = self.gesture_determine_page

        self.cursor_control_page = CursorControlPage(
            mouse_controller=self.mouse_controller,
            current_theme=self.current_theme,
        )

        self.pages.update({
            Route.CAMERA: self.camera_page,
            Route.CURSOR_CONTROL: self.cursor_control_page,
            Route.MOUSE_BINDINGS: self.mouse_bindings_page,
            Route.RADIAL_MENU: self.radial_menu_page,
            Route.APPS: AppsPage(self.page, current_theme=self.current_theme),
            Route.FACE_GESTURE: self.gesture_determine_page,
            Route.TEMPLATES: TemplatePage(
                on_theme_select=self.apply_theme,
                on_preset_select=self.apply_preset,
                current_theme_key=self.current_theme["id"],
            ),
        })
        self._secondary_ready = True
        if t0 is not None:
            print(f"[Startup] Secondary pages loaded in {time.perf_counter() - t_step:.2f}s")

    def _init_tracker_async(self, t0: float) -> None:
        def _worker() -> None:
            t_step = time.perf_counter()
            from src.core.head_tracker import HeadMouseController

            controller = HeadMouseController()
            if hasattr(controller, "dwell_clicker") and self.dwell_clicker is not None:
                controller.dwell_clicker = self.dwell_clicker

            self.mouse_controller = controller
            self.camera_page.mouse_controller = controller
            self.gesture_determine_page.mouse_controller = controller
            self.cursor_control_page.mouse_controller = controller
            self.desktop_page.mouse_controller = controller

            if hasattr(self.desktop_page, "update_dashboard"):
                try:
                    self.desktop_page.update_dashboard()
                except Exception:
                    pass
            print(
                f"[Startup] HeadMouseController ready in {time.perf_counter() - t_step:.2f}s "
                f"(total {time.perf_counter() - t0:.2f}s)"
            )

        threading.Thread(target=_worker, daemon=True).start()

    def _configure_window(self) -> None:
        self.page.title = f"{APP_NAME} {APP_VERSION} ({RELEASE_DATE})"
        self.page.padding = 0
        self.page.window.width = 1100
        self.page.window.height = 700
        self.page.theme_mode = self.current_theme["theme_mode"]
        self.page.bgcolor = self.current_theme["bg"]

    def _on_click_method_changed(self, method: str) -> None:
        if hasattr(self, "camera_page") and self.camera_page is not None:
            self.camera_page.executor.active_click_method = method
            if hasattr(self.camera_page, "_bind_dwell_clicker_hook"):
                self.camera_page._bind_dwell_clicker_hook()
        if method == "none" and self.dwell_clicker is not None:
            self.dwell_clicker.enabled = False

    def apply_theme(self, theme_dict: dict) -> None:
        self._ensure_secondary_pages()
        self.current_theme = theme_dict
        self.page.theme_mode = theme_dict["theme_mode"]
        self.page.bgcolor = theme_dict["bg"]

        self.sidebar.apply_theme(theme_dict)
        for view in self.pages.values():
            view.apply_theme(theme_dict)

        self.content_area.apply_theme(theme_dict)
        self.page.update()

    def apply_preset(self, preset_dict: dict) -> None:
        self._ensure_secondary_pages()
        if self.mouse_controller is not None:
            speed = preset_dict.get("speed", 5)
            smoothing = preset_dict.get("smoothing", 0.25)
            if hasattr(self.mouse_controller, "sensitivity_x"):
                self.mouse_controller.sensitivity_x = speed * 15.0
                self.mouse_controller.sensitivity_y = speed * 10.0
            if hasattr(self.mouse_controller, "smoothing_factor"):
                self.mouse_controller.smoothing_factor = smoothing

        self.page.snack_bar = ft.SnackBar(
            content=ft.Text(f"'{preset_dict['name']}' önayarı yüklendi! (Hız: {preset_dict['speed']}x)"),
            bgcolor=self.current_theme["primary"],
        )
        self.page.snack_bar.open = True
        self.page.update()

    def change_page(self, route_name: str) -> None:
        self._ensure_secondary_pages()
        try:
            route = Route(route_name.strip())
        except ValueError:
            self.content_area.set_content(ft.Text(f"{route_name} Ekranı", size=20), show_rail=False)
            self.page.update()
            return

        target_page = self.pages[route]
        if route == Route.DESKTOP:
            if hasattr(self.desktop_page, "update_radial_action"):
                self.desktop_page.update_radial_action(self.camera_page.active_radial_action_label)
            if hasattr(target_page, "on_enter"):
                target_page.on_enter()
        elif route == Route.MOUSE_BINDINGS:
            self.mouse_bindings_page.update_active_mode_text(
                self.camera_page.active_radial_action_label
            )
        elif hasattr(target_page, "on_enter"):
            target_page.on_enter()

        show_rail = route not in (Route.CAMERA,)
        self.content_area.set_content(target_page, show_rail=show_rail)
        self.page.update()


def main(page: ft.Page) -> None:
    is_frozen_exe = getattr(sys, "frozen", False)
    profiler = None if is_frozen_exe else SystemProfiler(duration_seconds=60, output_path="system_performance.pdf")
    PixelPilotApp(page, mouse_controller=None, profiler=profiler)


if __name__ == "__main__":
    ft.run(main)
from enum import Enum
import threading
import psutil
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import flet as ft

from src.gui.side_bar import Sidebar
from src.gui.desktop import DesktopPage
from src.gui.camera_page import CameraPage
from src.gui.CamCursor_control import CursorControlPage
from src.gui.mouse_bindings import MouseBindingsPage
from src.gui.apps import AppsPage
from src.gui.gesture_determine import GestureDeterminePage
from src.gui.template import TemplatePage, COLOR_TEMPLATES
from src.gui.scroll import AccessibleScrollContainer
from src.core.dwell_clicker import DwellClicker
from src.core.head_tracker import HeadMouseController


class Route(str, Enum):
    DESKTOP = "Desktop"
    CAMERA = "Camera"
    CURSOR_CONTROL = "Cursor Control"
    MOUSE_BINDINGS = "Mouse Bindings"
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
        self.page = page
        self.mouse_controller = mouse_controller
        self.profiler = profiler
        self.is_mini_hud = False

        self.current_theme = COLOR_TEMPLATES["light"]
        self._configure_window()

        # 1. Core services
        self.dwell_clicker = DwellClicker()

        # 2. Views (Dependency Injection)
        self.mouse_bindings_page = MouseBindingsPage(
            dwell_clicker=self.dwell_clicker,
            on_click_method_changed=self._on_click_method_changed,
            current_theme=self.current_theme,
        )
        self.camera_page = CameraPage(
            main_page=self.page,
            mouse_controller=self.mouse_controller,
            mouse_bindings_page=self.mouse_bindings_page,
            current_theme=self.current_theme,
        )
        self.gesture_determine_page = GestureDeterminePage(
            mouse_controller=self.mouse_controller,
            gesture_engine=self.camera_page.gesture_engine,
            current_theme=self.current_theme,
        )
        self.camera_page.gesture_determine_page = self.gesture_determine_page

        self.desktop_page = DesktopPage(
            mouse_controller=self.mouse_controller,
            dwell_clicker=self.dwell_clicker,
            camera_page=self.camera_page,
            current_theme=self.current_theme,
        )

        # 3. Single polymorphic page registry
        self.pages: dict[Route, ft.Control] = {
            Route.DESKTOP: self.desktop_page,
            Route.CAMERA: self.camera_page,
            Route.CURSOR_CONTROL: CursorControlPage(
                mouse_controller=self.mouse_controller,
                current_theme=self.current_theme,
            ),
            Route.MOUSE_BINDINGS: self.mouse_bindings_page,
            Route.APPS: AppsPage(self.page, current_theme=self.current_theme),
            Route.FACE_GESTURE: self.gesture_determine_page,
            Route.TEMPLATES: TemplatePage(
                on_theme_select=self.apply_theme,
                on_preset_select=self.apply_preset,
                current_theme_key=self.current_theme["id"],
            ),
        }

        # 4. Layout (with Accessible Up/Down Scroll Rail)
        self.sidebar = Sidebar(on_menu_click=self.change_page, current_theme=self.current_theme)
        self.content_area = AccessibleScrollContainer(
            content=self.pages[Route.DESKTOP],
            current_theme=self.current_theme,
            padding=30,
        )
        self.main_layout = ft.Row([self.sidebar, self.content_area], expand=True, spacing=0)
        self.page.add(self.main_layout)

        # Mini HUD status labels
        self.hud_mode_text = ft.Text("Left Click", size=14, weight=ft.FontWeight.BOLD)
        self.hud_method_text = ft.Text("Trigger: Dwell", size=12)

        if self.profiler is not None:
            self.profiler.start_async()

    def _configure_window(self) -> None:
        self.page.title = "PixelPilot - Camera-Based Head Mouse"
        self.page.padding = 0
        self.page.window.width = 1100
        self.page.window.height = 700
        self.page.theme_mode = self.current_theme["theme_mode"]
        self.page.bgcolor = self.current_theme["bg"]

    def _on_click_method_changed(self, method: str) -> None:
        self.camera_page.executor.active_click_method = method

    def enter_mini_hud(self) -> None:
        self.is_mini_hud = True
        theme = self.current_theme

        self.hud_mode_text.value = self.camera_page.executor.get_current_mode_name()
        self.hud_mode_text.color = theme["text"]
        self.hud_method_text.value = f"Trigger: {self.mouse_bindings_page.active_click_method}"
        self.hud_method_text.color = theme["text_secondary"]

        mini_hud_view = ft.Container(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.NAVIGATION, color=theme["primary"], size=24),
                    ft.Column([self.hud_mode_text, self.hud_method_text], spacing=2, expand=True),
                    ft.FilledButton(
                        "Expand",
                        icon=ft.Icons.FULLSCREEN,
                        on_click=lambda _e: self.exit_mini_hud(),
                        style=ft.ButtonStyle(
                            bgcolor=theme["primary"],
                            color="#FFFFFF",
                            padding=ft.Padding.symmetric(horizontal=14, vertical=12),
                            shape=ft.RoundedRectangleBorder(radius=8),
                        ),
                    ),
                ],
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=14,
            bgcolor=theme["surface"],
            expand=True,
        )

        self.page.window.width = 400
        self.page.window.height = 120
        self.page.window.always_on_top = True
        self.page.controls.clear()
        self.page.add(mini_hud_view)
        self.page.update()

    def exit_mini_hud(self) -> None:
        self.is_mini_hud = False
        self.page.window.always_on_top = False
        self.page.window.width = 1100
        self.page.window.height = 700
        self.page.controls.clear()
        self.page.add(self.main_layout)
        self.desktop_page.update_dashboard()
        self.page.update()

    def apply_theme(self, theme_dict: dict) -> None:
        self.current_theme = theme_dict
        self.page.theme_mode = theme_dict["theme_mode"]
        self.page.bgcolor = theme_dict["bg"]

        self.sidebar.apply_theme(theme_dict)
        for view in self.pages.values():
            view.apply_theme(theme_dict)

        self.content_area.apply_theme(theme_dict)
        self.page.update()

    def apply_preset(self, preset_dict: dict) -> None:
        if self.mouse_controller is not None:
            speed = preset_dict.get("speed", 5)
            smoothing = preset_dict.get("smoothing", 0.25)
            if hasattr(self.mouse_controller, "sensitivity_x"):
                self.mouse_controller.sensitivity_x = speed * 15.0
                self.mouse_controller.sensitivity_y = speed * 10.0
            if hasattr(self.mouse_controller, "smoothing_factor"):
                self.mouse_controller.smoothing_factor = smoothing

        self.page.snack_bar = ft.SnackBar(
            content=ft.Text(f"'{preset_dict['name']}' profili yüklendi! (Hız: {preset_dict['speed']}x)"),
            bgcolor=self.current_theme["primary"],
        )
        self.page.snack_bar.open = True
        self.page.update()

    def change_page(self, route_name: str) -> None:
        try:
            route = Route(route_name.strip())
        except ValueError:
            self.content_area.set_content(ft.Text(f"{route_name} Ekranı", size=20), show_rail=False)
            self.page.update()
            return

        target_page = self.pages[route]
        if route == Route.MOUSE_BINDINGS:
            self.mouse_bindings_page.update_active_mode_text(
                self.camera_page.executor.get_current_mode_name()
            )
        elif hasattr(target_page, "on_enter"):
            target_page.on_enter()

        show_rail = route not in (Route.CAMERA,)
        self.content_area.set_content(target_page, show_rail=show_rail)
        self.page.update()


def main(page: ft.Page) -> None:
    controller = HeadMouseController()
    profiler = SystemProfiler(duration_seconds=60, output_path="system_performance.pdf")
    PixelPilotApp(page, mouse_controller=controller, profiler=profiler)


if __name__ == "__main__":
    ft.run(main)
import os
import flet as ft
import tkinter as tk
from tkinter import filedialog


def make_border(width: int = 1, color: str = "#CCCCCC"):
    """Creates a uniform Flet border compatible with current Flet versions."""
    try:
        return ft.Border.all(width, color)
    except Exception:
        side = ft.BorderSide(width, color)
        return ft.Border(top=side, right=side, bottom=side, left=side)


class AppsPage(ft.Column):
    """Hands-free application launcher page with built-in icons and custom shortcuts."""

    DEFAULT_APPS = (
        ("Notebook", "notepad.exe", "Notebook", ft.Icons.EDIT_NOTE),
        ("Calculator", "calc.exe", "Calculator", ft.Icons.CALCULATE),
        ("Screen Keyboard", "osk.exe", "Screen Keyboard", ft.Icons.KEYBOARD),
        ("Calendar", "outlookcal:", "Calendar", ft.Icons.CALENDAR_MONTH),
        ("Paint", "mspaint.exe", "Paint", ft.Icons.BRUSH),
        ("Files", "explorer.exe", "File Explorer", ft.Icons.FOLDER_OPEN),
        ("Task Manager", "taskmgr.exe", "Task Manager", ft.Icons.MONITOR_HEART),
    )

    CATALOG_ITEMS = (
        ("Google Chrome", ft.Icons.PUBLIC),
        ("Steam", ft.Icons.SPORTS_ESPORTS),
        ("Spotify", ft.Icons.MUSIC_NOTE),
        ("Klasör (Folder)", ft.Icons.FOLDER),
        ("Özel (Custom)", ft.Icons.APPS),
    )

    def __init__(self, page=None, current_theme=None):
        super().__init__()
        self.expand = True
        self.spacing = 20

        self.current_theme = current_theme or {
            "bg": "#F8FAFC",
            "surface": "#FFFFFF",
            "primary": "#2563EB",
            "text": "#0F172A",
            "text_secondary": "#64748B",
            "border": "#E2E8F0",
        }

        self.custom_apps: list[dict] = []
        self.current_view: str = "main"
        self.selected_app_name: str = ""
        self.selected_app_icon = ft.Icons.APPS

        self.status_text = ft.Text("", size=16)
        self.path_input = ft.TextField(label="Dosya Yolu (Path)", width=400)

        self.build_ui()

    def apply_theme(self, new_theme: dict) -> None:
        """Rebuilds the page with the newly selected theme palette."""
        self.current_theme = new_theme
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def _open_app(self, app_command: str, app_name: str) -> None:
        try:
            os.startfile(app_command)
            self.status_text.value = f"{app_name} açıldı!"
            self.status_text.color = ft.Colors.GREEN
        except Exception as ex:
            self.status_text.value = f"Hata oluştu: {ex}"
            self.status_text.color = ft.Colors.RED
        self.update()

    def _set_view(self, view_name: str) -> None:
        self.current_view = view_name
        self.main_grid.visible = (view_name == "main")
        self.catalog_grid.visible = (view_name == "catalog")
        self.path_form.visible = (view_name == "form")
        self.update()

    def _open_path_form(self, app_name: str, app_icon=ft.Icons.APPS) -> None:
        self.selected_app_name = app_name
        self.selected_app_icon = app_icon
        self.form_title.value = f"{app_name} Yolu Ekle (Add Path)"
        self.path_input.value = ""
        self._set_view("form")

    def _browse_for_exe(self, _e) -> None:
        root = tk.Tk()
        root.attributes("-topmost", True)
        root.withdraw()
        file_path = filedialog.askopenfilename(
            title="Uygulama Seç (.exe) / Select App",
            filetypes=[("Executable Files", "*.exe"), ("All Files", "*.*")],
        )
        root.destroy()
        if file_path:
            self.path_input.value = file_path.replace("/", "\\")
            self.update()

    def _browse_for_folder(self, _e) -> None:
        root = tk.Tk()
        root.attributes("-topmost", True)
        root.withdraw()
        folder_path = filedialog.askdirectory(title="Klasör Seç / Open Folder")
        root.destroy()
        if folder_path:
            self.path_input.value = folder_path.replace("/", "\\")
            self.update()

    def _save_new_app(self, _e) -> None:
        path = self.path_input.value.strip()
        name = self.selected_app_name
        if path:
            icon = ft.Icons.FOLDER if os.path.isdir(path) else self.selected_app_icon
            self.custom_apps.append({"label": name, "command": path, "name": name, "icon": icon})
            new_btn = self._create_square_button(label_text=name, command=path, app_name=name, icon=icon)
            self.main_grid.controls.insert(-1, new_btn)
            self._set_view("main")

    def _create_square_button(
        self,
        label_text: str,
        command: str,
        app_name: str,
        icon=ft.Icons.APPS,
    ):
        theme = self.current_theme
        return ft.Container(
            content=ft.Column(
                [
                    ft.Icon(icon, size=48, color=theme["primary"]),
                    ft.Text(label_text, size=14, text_align="center", weight="bold", color=theme["text"]),
                ],
                alignment="center",
                horizontal_alignment="center",
                spacing=10,
            ),
            width=150,
            height=150,
            bgcolor=theme["surface"],
            border_radius=15,
            ink=True,
            border=make_border(1, theme["border"]),
            on_click=lambda _e, cmd=command, nm=app_name: self._open_app(cmd, nm),
        )

    def _create_catalog_button(self, app_name: str, icon):
        theme = self.current_theme
        return ft.Container(
            content=ft.Column(
                [
                    ft.Icon(icon, size=48, color=theme["bg"]),
                    ft.Text(app_name, size=14, text_align="center", weight="bold", color=theme["bg"]),
                ],
                alignment="center",
                horizontal_alignment="center",
                spacing=10,
            ),
            width=150,
            height=150,
            bgcolor=theme["primary"],
            border_radius=15,
            ink=True,
            on_click=lambda _e, nm=app_name, ic=icon: self._open_path_form(nm, ic),
        )

    def _create_action_button(self, text: str, bg_color: str, text_color: str, action, width: int = 120, icon=None):
        theme = self.current_theme
        row_controls = [ft.Icon(icon, size=18, color=text_color)] if icon else []
        row_controls.append(ft.Text(text, color=text_color, weight="bold"))
        return ft.Container(
            content=ft.Row(row_controls, alignment="center", spacing=6),
            bgcolor=bg_color,
            width=width,
            height=50,
            border_radius=5,
            ink=True,
            on_click=action,
            border=make_border(1, theme["border"]) if bg_color == theme["surface"] else None,
        )

    def build_ui(self) -> None:
        theme = self.current_theme
        self.controls.clear()

        title = ft.Text("Uygulama Başlatıcı", size=30, weight="bold", color=theme["text"])
        self.status_text.color = theme["text_secondary"]

        # View 1: Main Grid
        apps_controls = [
            self._create_square_button(label, cmd, name, icon)
            for label, cmd, name, icon in self.DEFAULT_APPS
        ]
        for custom in self.custom_apps:
            apps_controls.append(
                self._create_square_button(
                    custom["label"],
                    custom["command"],
                    custom["name"],
                    icon=custom.get("icon", ft.Icons.LAUNCH),
                )
            )

        add_btn = ft.Container(
            content=ft.Column(
                [
                    ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE, size=48, color=theme["primary"]),
                    ft.Text("Yeni Ekle", size=14, text_align="center", weight="bold", color=theme["text"]),
                ],
                alignment="center",
                horizontal_alignment="center",
                spacing=10,
            ),
            width=150,
            height=150,
            bgcolor=theme["surface"],
            border_radius=15,
            ink=True,
            on_click=lambda _e: self._set_view("catalog"),
            border=make_border(1, theme["border"]),
        )
        apps_controls.append(add_btn)

        self.main_grid = ft.Row(
            controls=apps_controls,
            wrap=True,
            spacing=20,
            run_spacing=20,
            visible=(self.current_view == "main"),
        )

        # View 2: Catalog Grid
        back_btn = ft.Container(
            content=ft.Column(
                [
                    ft.Icon(ft.Icons.ARROW_BACK, size=48, color=theme["text"]),
                    ft.Text("Geri (Back)", size=14, text_align="center", weight="bold", color=theme["text"]),
                ],
                alignment="center",
                horizontal_alignment="center",
                spacing=10,
            ),
            width=150,
            height=150,
            bgcolor=theme["surface"],
            border_radius=15,
            ink=True,
            on_click=lambda _e: self._set_view("main"),
            border=make_border(1, theme["border"]),
        )
        self.catalog_grid = ft.Row(
            controls=[back_btn, *(self._create_catalog_button(name, icon) for name, icon in self.CATALOG_ITEMS)],
            wrap=True,
            spacing=20,
            run_spacing=20,
            visible=(self.current_view == "catalog"),
        )

        # View 3: Path Form
        self.form_title = ft.Text(
            f"{self.selected_app_name} Yolu Ekle (Add Path)",
            size=20,
            weight="bold",
            color=theme["primary"],
        )
        self.path_input.color = theme["text"]
        self.path_input.border_color = theme["border"]

        browse_exe_btn = self._create_action_button(
            ".exe Seç", theme["surface"], theme["text"], self._browse_for_exe, 115, ft.Icons.UPLOAD_FILE
        )
        browse_folder_btn = self._create_action_button(
            "Klasör Seç", theme["primary"], theme["bg"], self._browse_for_folder, 120, ft.Icons.FOLDER_OPEN
        )

        self.path_form = ft.Container(
            visible=(self.current_view == "form"),
            bgcolor=theme["surface"],
            padding=30,
            border_radius=10,
            border=make_border(1, theme["border"]),
            content=ft.Column([
                self.form_title,
                ft.Text("Bilgisayarınızdan uygulama (.exe) veya klasör seçin:", size=14, color=theme["text_secondary"]),
                ft.Row([self.path_input, browse_exe_btn, browse_folder_btn], wrap=True),
                ft.Container(height=20),
                ft.Row([
                    self._create_action_button(
                        "İptal (Cancel)", theme["surface"], theme["text"], lambda _e: self._set_view("main"), 155, ft.Icons.CLOSE
                    ),
                    self._create_action_button(
                        "Kaydet (Save)", theme["primary"], theme["bg"], self._save_new_app, 155, ft.Icons.CHECK
                    ),
                ]),
            ]),
        )

        self.controls.extend([
            title,
            ft.Divider(color=theme["border"]),
            self.main_grid,
            self.catalog_grid,
            self.path_form,
            ft.Container(height=20),
            self.status_text,
        ])
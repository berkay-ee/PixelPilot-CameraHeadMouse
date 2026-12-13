from typing import Optional
import flet as ft

from src.gui.radial_menu import CrysisRadialMenu


PRESET_ACTIONS = [
    {"key": "left_click", "action": "left_click", "display": "Left Click", "title": "CLICK", "subtitle": "Left"},
    {"key": "right_click", "action": "right_click", "display": "Right Click", "title": "RIGHT", "subtitle": "Click"},
    {"key": "double_click", "action": "double_click", "display": "Double Click", "title": "2x CLICK", "subtitle": "Double"},
    {"key": "drag_drop", "action": "drag_drop", "display": "Drag & Drop", "title": "DRAG", "subtitle": "Grab/Drop"},
    {"key": "scroll_toggle", "action": "scroll_toggle", "display": "Scroll Mode", "title": "SCROLL", "subtitle": "Up/Down"},
    {"key": "copy", "action": "copy", "display": "Copy", "title": "COPY", "subtitle": "Ctrl+C"},
    {"key": "paste", "action": "paste", "display": "Paste", "title": "PASTE", "subtitle": "Ctrl+V"},
    {"key": "cut", "action": "cut", "display": "Cut", "title": "CUT", "subtitle": "Ctrl+X"},
    {"key": "delete", "action": "delete", "display": "Delete", "title": "DELETE", "subtitle": "Del"},
    {"key": "app:notepad.exe", "action": "app:notepad.exe", "display": "Notepad", "title": "NOTEPAD", "subtitle": "Notes"},
    {"key": "app:calc.exe", "action": "app:calc.exe", "display": "Calculator", "title": "CALC", "subtitle": "Math"},
    {"key": "app:explorer.exe", "action": "app:explorer.exe", "display": "File Explorer", "title": "FILES", "subtitle": "Explorer"},
    {"key": "app:mspaint.exe", "action": "app:mspaint.exe", "display": "Paint", "title": "PAINT", "subtitle": "Draw"},
    {"key": "app:https://www.google.com", "action": "app:https://www.google.com", "display": "Web Browser", "title": "BROWSER", "subtitle": "Web"},
    {"key": "app:ms-settings:", "action": "app:ms-settings:", "display": "Settings", "title": "SETTINGS", "subtitle": "System"},
    {"key": "app:cmd.exe", "action": "app:cmd.exe", "display": "Command Prompt", "title": "CMD", "subtitle": "Terminal"},
    {"key": "custom_app", "action": "app:", "display": "Custom App", "title": "APP", "subtitle": "Launch"},
]


class RadialMenuPage(ft.Container):
    """GUI page for customizing radial menu pages, adding Page 4 / Page 5, and assigning up to 6 actions + 1 Page Change button."""

    MAX_ACTIONS = CrysisRadialMenu.MAX_ACTIONS_PER_PAGE  # 6 actions + 1 Page Switch = 7 max

    def __init__(
        self,
        radial_menu: CrysisRadialMenu,
        current_theme: Optional[dict] = None,
    ):
        super().__init__()
        self.radial_menu = radial_menu
        self.expand = True
        self.padding = 30
        self.bgcolor = ft.Colors.TRANSPARENT

        self.current_theme = current_theme or {
            "bg": "#F8FAFC",
            "surface": "#FFFFFF",
            "primary": "#2563EB",
            "text": "#0F172A",
            "text_secondary": "#64748B",
            "border": "#E2E8F0",
        }

        self.selected_page_idx: int = 0
        self.page_name_field = ft.TextField(
            label="Page Badge Name (e.g. MOUSE, EDIT, APPS, CUSTOM 4)",
            width=320,
            on_submit=self._rename_current_page,
        )
        self.preset_dropdown = ft.Dropdown(
            label="Select Action or Application",
            width=260,
            options=[
                ft.dropdown.Option(key=item["key"], text=item["display"])
                for item in PRESET_ACTIONS
            ],
            value="app:notepad.exe",
            on_select=self._on_preset_changed,
        )
        self.custom_label_field = ft.TextField(
            label="Hexagon Title (max 8 chars)",
            width=180,
            visible=False,
        )
        self.custom_target_field = ft.TextField(
            label="App Executable / Path / URL (e.g. calc.exe)",
            width=280,
            visible=False,
        )

        self.build_ui()

    def apply_theme(self, new_theme: dict) -> None:
        self.current_theme = new_theme
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def on_enter(self) -> None:
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def _make_border(self, color: str, width: int = 1) -> ft.Border:
        side = ft.BorderSide(width, color)
        return ft.Border(top=side, right=side, bottom=side, left=side)

    def _on_preset_changed(self, _e=None) -> None:
        is_custom = (self.preset_dropdown.value == "custom_app")
        self.custom_label_field.visible = is_custom
        self.custom_target_field.visible = is_custom
        try:
            self.update()
        except Exception:
            pass

    def _select_page(self, idx: int) -> None:
        self.selected_page_idx = idx
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def _add_new_page(self, _e=None) -> None:
        pages = self.radial_menu.add_page()
        self.selected_page_idx = len(pages) - 1
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def _delete_current_page(self, _e=None) -> None:
        pages = self.radial_menu.remove_page(self.selected_page_idx)
        self.selected_page_idx = max(0, min(self.selected_page_idx, len(pages) - 1))
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def _reset_defaults(self, _e=None) -> None:
        self.radial_menu.reset_default_pages()
        self.selected_page_idx = 0
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def _rename_current_page(self, _e=None) -> None:
        pages = self.radial_menu.get_pages()
        if not (0 <= self.selected_page_idx < len(pages)):
            return
        new_name = (self.page_name_field.value or "").strip().upper()
        if new_name:
            pages[self.selected_page_idx]["name"] = new_name[:12]
            self.radial_menu.set_pages(pages, persist=True)
            self.build_ui()
            try:
                self.update()
            except Exception:
                pass

    def _add_slot_to_page(self, _e=None) -> None:
        pages = self.radial_menu.get_pages()
        if not (0 <= self.selected_page_idx < len(pages)):
            return

        page_data = pages[self.selected_page_idx]
        if len(page_data["items"]) >= self.MAX_ACTIONS:
            return

        selected_key = self.preset_dropdown.value or "left_click"
        if selected_key == "custom_app":
            raw_target = (self.custom_target_field.value or "").strip()
            if not raw_target:
                return
            raw_title = (self.custom_label_field.value or raw_target.split("\\")[-1].split(".")[0]).strip()
            new_item = {
                "action": f"app:{raw_target}",
                "display": raw_title,
                "title": raw_title[:8].upper(),
                "subtitle": "App",
            }
            self.custom_label_field.value = ""
            self.custom_target_field.value = ""
        else:
            preset = next((p for p in PRESET_ACTIONS if p["key"] == selected_key), PRESET_ACTIONS[0])
            new_item = {
                "action": preset["action"],
                "display": preset["display"],
                "title": preset["title"],
                "subtitle": preset["subtitle"],
            }

        page_data["items"].append(new_item)
        self.radial_menu.set_pages(pages, persist=True)
        self.build_ui()
        try:
            self.update()
        except Exception:
            pass

    def _remove_slot_from_page(self, slot_idx: int) -> None:
        pages = self.radial_menu.get_pages()
        if not (0 <= self.selected_page_idx < len(pages)):
            return
        items = pages[self.selected_page_idx]["items"]
        if 0 <= slot_idx < len(items):
            items.pop(slot_idx)
            self.radial_menu.set_pages(pages, persist=True)
            self.build_ui()
            try:
                self.update()
            except Exception:
                pass

    def build_ui(self) -> None:
        theme = self.current_theme
        card_border = self._make_border(theme["border"])
        pages = self.radial_menu.get_pages()
        total_pages = len(pages)
        self.selected_page_idx = max(0, min(self.selected_page_idx, total_pages - 1))

        active_page = pages[self.selected_page_idx]
        items = active_page["items"]
        next_page_num = ((self.selected_page_idx + 1) % total_pages) + 1
        total_selections = len(items) + 1  # +1 for mandatory Page Change button

        self.page_name_field.value = active_page["name"]

        # Circular navigation chain preview: 1 -> 2 -> 3 -> ... -> 1
        chain_parts = [f"Page {i + 1} ({p['name']})" for i, p in enumerate(pages)]
        chain_parts.append(f"Page 1 ({pages[0]['name']})")
        flow_text = " → ".join(chain_parts)

        # Page selector bar + "+ Add Page" button
        page_tabs: list[ft.Control] = []
        for idx, p in enumerate(pages):
            is_sel = (idx == self.selected_page_idx)
            page_tabs.append(
                ft.FilledButton(
                    f"Page {idx + 1}: {p['name']}",
                    on_click=lambda _e, i=idx: self._select_page(i),
                    style=ft.ButtonStyle(
                        bgcolor=theme["primary"] if is_sel else theme["bg"],
                        color="#FFFFFF" if is_sel else theme["text"],
                        shape=ft.RoundedRectangleBorder(radius=8),
                    ),
                )
            )

        page_tabs.append(
            ft.FilledButton(
                f"+ Add Page {total_pages + 1}",
                icon=ft.Icons.ADD,
                on_click=self._add_new_page,
                style=ft.ButtonStyle(
                    bgcolor=ft.Colors.GREEN_700,
                    color="#FFFFFF",
                    shape=ft.RoundedRectangleBorder(radius=8),
                ),
            )
        )

        # Slot list for the selected page (max 6 actions + 1 locked Page Change slot = 7 max)
        slot_rows: list[ft.Control] = []
        for idx, item in enumerate(items):
            is_app = item["action"].startswith("app:")
            badge_icon = ft.Icons.APPS if is_app else ft.Icons.TOUCH_APP
            slot_rows.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                    bgcolor=theme["bg"],
                    border_radius=8,
                    border=card_border,
                    content=ft.Row(
                        [
                            ft.Icon(badge_icon, color=theme["primary"], size=20),
                            ft.Text(
                                f"Slot {idx + 1}: {item['display']}  [{item['title']}]",
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color=theme["text"],
                                expand=True,
                            ),
                            ft.Text(
                                item["action"],
                                size=12,
                                color=theme["text_secondary"],
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_color=ft.Colors.RED_600,
                                tooltip="Remove slot",
                                on_click=lambda _e, s_idx=idx: self._remove_slot_from_page(s_idx),
                            ),
                        ],
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                )
            )

        # Always-present 7th slot: circular Page Change button
        slot_rows.append(
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=14, vertical=12),
                bgcolor=theme["bg"],
                border_radius=8,
                border=self._make_border(theme["primary"]),
                content=ft.Row(
                    [
                        ft.Icon(ft.Icons.SYNC, color=theme["primary"], size=20),
                        ft.Text(
                            f"Slot {total_selections} (Always Included): PAGE {next_page_num} (Switch to Page {next_page_num})",
                            size=14,
                            weight=ft.FontWeight.BOLD,
                            color=theme["primary"],
                            expand=True,
                        ),
                    ],
                    spacing=10,
                ),
            )
        )

        can_add_more = len(items) < self.MAX_ACTIONS

        editor_card = ft.Container(
            padding=24,
            bgcolor=theme["surface"],
            border_radius=12,
            border=card_border,
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.BLACK_12),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(
                                f"Page {self.selected_page_idx + 1} Settings ({total_selections} / 7 Selections Used)",
                                size=18,
                                weight=ft.FontWeight.BOLD,
                                color=theme["text"],
                                expand=True,
                            ),
                            ft.OutlinedButton(
                                "Delete Page",
                                icon=ft.Icons.DELETE,
                                disabled=(total_pages <= 1),
                                on_click=self._delete_current_page,
                            ),
                        ],
                    ),
                    ft.Text(
                        f"Circular Loop: {flow_text}",
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=theme["primary"],
                    ),
                    ft.Row(
                        [
                            self.page_name_field,
                            ft.FilledButton(
                                "Save Name",
                                on_click=self._rename_current_page,
                                style=ft.ButtonStyle(bgcolor=theme["primary"], color="#FFFFFF"),
                            ),
                        ],
                        wrap=True,
                    ),
                    ft.Divider(height=10, color=theme["border"]),
                    ft.Text(
                        "Add Action or Application (Max 6 items + 1 Page Change button = 7 selections):",
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=theme["text"],
                    ),
                    ft.Row(
                        [
                            self.preset_dropdown,
                            self.custom_label_field,
                            self.custom_target_field,
                            ft.FilledButton(
                                "Add to Page" if can_add_more else "Page Full (7/7)",
                                icon=ft.Icons.ADD_CIRCLE_OUTLINE,
                                disabled=not can_add_more,
                                on_click=self._add_slot_to_page,
                                style=ft.ButtonStyle(bgcolor=theme["primary"], color="#FFFFFF"),
                            ),
                        ],
                        wrap=True,
                    ),
                    ft.Divider(height=10, color=theme["border"]),
                    ft.Column(slot_rows, spacing=8),
                ],
                spacing=12,
            ),
        )

        self.content = ft.Column(
            [
                ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text("Radial Menu Builder", size=28, weight=ft.FontWeight.BOLD, color=theme["text"]),
                                ft.Text(
                                    "Customize Page 1 (Mouse), Page 2 (Edit), Page 3 (Apps), or add Page 4 & Page 5.",
                                    size=14,
                                    color=theme["text_secondary"],
                                ),
                            ],
                            spacing=4,
                            expand=True,
                        ),
                        ft.OutlinedButton(
                            "Reset Default 3 Pages",
                            icon=ft.Icons.RESTORE,
                            on_click=self._reset_defaults,
                        ),
                    ],
                ),
                ft.Divider(height=12, color=ft.Colors.TRANSPARENT),
                ft.Row(page_tabs, wrap=True, spacing=10),
                ft.Divider(height=12, color=ft.Colors.TRANSPARENT),
                editor_card,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.START,
            scroll=ft.ScrollMode.AUTO,
        )
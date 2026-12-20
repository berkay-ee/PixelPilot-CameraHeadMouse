from typing import Optional
import flet as ft

from src.gui.radial_menu import CrysisRadialMenu


PRESET_ACTIONS = [
    # Mouse & Precision Aiming
    {"key": "left_click", "action": "left_click", "display": "Left Click", "title": "CLICK", "subtitle": "Left"},
    {"key": "right_click", "action": "right_click", "display": "Right Click", "title": "RIGHT", "subtitle": "Click"},
    {"key": "double_click", "action": "double_click", "display": "Double Click", "title": "2x CLICK", "subtitle": "Double"},
    {"key": "drag_drop", "action": "drag_drop", "display": "Drag & Drop", "title": "DRAG", "subtitle": "Grab/Drop"},
    {"key": "scroll_toggle", "action": "scroll_toggle", "display": "Scroll Mode", "title": "SCROLL", "subtitle": "Up/Down"},

    # Clipboard & Editing
    {"key": "copy", "action": "copy", "display": "Copy (Ctrl + C)", "title": "COPY", "subtitle": "Ctrl+C"},
    {"key": "paste", "action": "paste", "display": "Paste (Ctrl + V)", "title": "PASTE", "subtitle": "Ctrl+V"},
    {"key": "cut", "action": "cut", "display": "Cut (Ctrl + X)", "title": "CUT", "subtitle": "Ctrl+X"},
    {"key": "delete", "action": "delete", "display": "Delete (Del)", "title": "DELETE", "subtitle": "Del"},

    # Hands-Free Text Input & Communication
    {"key": "shortcut:voice_typing", "action": "shortcut:voice_typing", "display": "Voice Typing (Win + H)", "title": "DICTATE", "subtitle": "Win+H"},
    {"key": "app:osk.exe", "action": "app:osk.exe", "display": "On-Screen Keyboard (osk.exe)", "title": "KEYBOARD", "subtitle": "OSK"},
    {"key": "custom_snippet", "action": "snippet:", "display": "Quick Text Snippet (Custom Macro)", "title": "SNIPPET", "subtitle": "Paste"},

    # Browser Navigation
    {"key": "shortcut:browser_back", "action": "shortcut:browser_back", "display": "Browser: Back (Alt + Left)", "title": "BACK", "subtitle": "Alt+Left"},
    {"key": "shortcut:browser_forward", "action": "shortcut:browser_forward", "display": "Browser: Forward (Alt + Right)", "title": "FORWARD", "subtitle": "Alt+Right"},
    {"key": "shortcut:close_tab", "action": "shortcut:close_tab", "display": "Browser: Close Tab (Ctrl + W)", "title": "CLOSE", "subtitle": "Ctrl+W"},
    {"key": "shortcut:refresh", "action": "shortcut:refresh", "display": "Browser: Refresh (F5)", "title": "REFRESH", "subtitle": "F5"},
    {"key": "shortcut:zoom_in", "action": "shortcut:zoom_in", "display": "Browser: Zoom In (Ctrl + +)", "title": "ZOOM +", "subtitle": "Ctrl++"},
    {"key": "shortcut:zoom_out", "action": "shortcut:zoom_out", "display": "Browser: Zoom Out (Ctrl + -)", "title": "ZOOM -", "subtitle": "Ctrl+-"},

    # Windows & Media Control
    {"key": "shortcut:switch_window", "action": "shortcut:switch_window", "display": "Windows: Switch Window (Alt + Tab)", "title": "WINDOWS", "subtitle": "Alt+Tab"},
    {"key": "shortcut:show_desktop", "action": "shortcut:show_desktop", "display": "Windows: Show Desktop (Win + D)", "title": "DESKTOP", "subtitle": "Win+D"},
    {"key": "shortcut:maximize", "action": "shortcut:maximize", "display": "Windows: Maximize (Win + Up)", "title": "MAXIMIZE", "subtitle": "Win+Up"},
    {"key": "shortcut:minimize", "action": "shortcut:minimize", "display": "Windows: Minimize (Win + Down)", "title": "MINIMIZE", "subtitle": "Win+Down"},
    {"key": "shortcut:vol_up", "action": "shortcut:vol_up", "display": "Media: Volume Up", "title": "VOL +", "subtitle": "Louder"},
    {"key": "shortcut:vol_down", "action": "shortcut:vol_down", "display": "Media: Volume Down", "title": "VOL -", "subtitle": "Quieter"},
    {"key": "shortcut:vol_mute", "action": "shortcut:vol_mute", "display": "Media: Mute / Unmute", "title": "MUTE", "subtitle": "Audio"},

    # Applications
    {"key": "app:notepad.exe", "action": "app:notepad.exe", "display": "App: Notepad", "title": "NOTEPAD", "subtitle": "Notes"},
    {"key": "app:calc.exe", "action": "app:calc.exe", "display": "App: Calculator", "title": "CALC", "subtitle": "Math"},
    {"key": "app:explorer.exe", "action": "app:explorer.exe", "display": "App: File Explorer", "title": "FILES", "subtitle": "Explorer"},
    {"key": "app:mspaint.exe", "action": "app:mspaint.exe", "display": "App: Paint", "title": "PAINT", "subtitle": "Draw"},
    {"key": "app:https://www.google.com", "action": "app:https://www.google.com", "display": "App: Web Browser", "title": "BROWSER", "subtitle": "Web"},
    {"key": "app:ms-settings:", "action": "app:ms-settings:", "display": "App: Windows Settings", "title": "SETTINGS", "subtitle": "System"},
    {"key": "app:cmd.exe", "action": "app:cmd.exe", "display": "App: Command Prompt", "title": "CMD", "subtitle": "Terminal"},
    {"key": "custom_app", "action": "app:", "display": "Custom App (.exe / Path / URL)", "title": "APP", "subtitle": "Launch"},
]


class RadialMenuPage(ft.Container):
    """GUI page for customizing radial menu pages, adding Page 4 / Page 5, Quick Text Snippets, and presets."""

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
            label="Select Action, Shortcut, Snippet, or App",
            width=310,
            options=[
                ft.dropdown.Option(key=item["key"], text=item["display"])
                for item in PRESET_ACTIONS
            ],
            value="shortcut:voice_typing",
            on_select=self._on_preset_changed,
        )
        self.custom_label_field = ft.TextField(
            label="Hexagon Title (max 8 chars, e.g. EMAIL)",
            width=210,
            visible=False,
        )
        self.custom_target_field = ft.TextField(
            label="App Executable / Path / URL (e.g. calc.exe)",
            width=300,
            visible=False,
        )
        self.snippet_text_field = ft.TextField(
            label="Quick Text Snippet (Auto-pastes into active text field)",
            hint_text="e.g. my.email@example.com or Hello! Thanks for your message.",
            width=420,
            multiline=True,
            min_lines=1,
            max_lines=3,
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
        val = self.preset_dropdown.value
        is_custom_app = (val == "custom_app")
        is_snippet = (val == "custom_snippet")

        self.custom_label_field.visible = (is_custom_app or is_snippet)
        self.custom_target_field.visible = is_custom_app
        self.snippet_text_field.visible = is_snippet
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
        if selected_key == "custom_snippet":
            snippet_body = self.snippet_text_field.value or ""
            if not snippet_body.strip():
                return
            raw_title = (self.custom_label_field.value or "SNIPPET").strip()
            short_sub = snippet_body.strip().splitlines()[0][:10]
            new_item = {
                "action": f"snippet:{snippet_body}",
                "display": f"Snippet: {raw_title}",
                "title": raw_title[:8].upper(),
                "subtitle": short_sub,
            }
            self.custom_label_field.value = ""
            self.snippet_text_field.value = ""
        elif selected_key == "custom_app":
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

    @staticmethod
    def _slot_icon_and_detail(action: str) -> tuple[str, str]:
        if action.startswith("snippet:"):
            preview = action[8:].strip().replace("\n", " ")
            if len(preview) > 34:
                preview = preview[:34] + "..."
            return ft.Icons.SHORT_TEXT, f'"{preview}"'
        if action.startswith("app:"):
            return ft.Icons.APPS, action
        if action.startswith("shortcut:"):
            return ft.Icons.KEYBOARD, action
        return ft.Icons.TOUCH_APP, action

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

        chain_parts = [f"Page {i + 1} ({p['name']})" for i, p in enumerate(pages)]
        chain_parts.append(f"Page 1 ({pages[0]['name']})")
        flow_text = " → ".join(chain_parts)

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

        slot_rows: list[ft.Control] = []
        for idx, item in enumerate(items):
            badge_icon, detail_text = self._slot_icon_and_detail(item["action"])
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
                                detail_text,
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
                        "Add Action, Voice Dictation, Quick Text Snippet, Shortcut, or App (Max 6 + 1 Page Button = 7):",
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=theme["text"],
                    ),
                    ft.Row(
                        [
                            self.preset_dropdown,
                            self.custom_label_field,
                            self.custom_target_field,
                            self.snippet_text_field,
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
                                    "Customize radial pages with Voice Typing, Quick Text Snippets, Sniper Mode, Browser/Window shortcuts, and Apps.",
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
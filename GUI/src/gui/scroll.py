import asyncio
import inspect
import flet as ft
from src.gui.template import make_border


def _make_padding(left: int = 0, top: int = 0, right: int = 0, bottom: int = 0):
    try:
        return ft.Padding.only(left=left, top=top, right=right, bottom=bottom)
    except Exception:
        return ft.padding.only(left=left, top=top, right=right, bottom=bottom)


def _center_align():
    try:
        return ft.Alignment(0, 0)
    except Exception:
        return ft.alignment.center


class AccessibleScrollContainer(ft.Row):
    """
    Wraps PixelPilot's main content area with hands-free Up (▲) and Down (▼)
    hover-to-scroll and click-to-scroll controls for head-mouse users.
    """

    def __init__(
        self,
        content: ft.Control,
        current_theme: dict,
        padding: int = 30,
        hover_step: float = 80.0,
        click_step: float = 140.0,
        hover_interval_ms: int = 600,
    ):
        self.current_theme = current_theme
        self.hover_step = hover_step
        self.click_step = click_step
        self.hover_interval_ms = hover_interval_ms

        self._scroll_direction: int = 0  # -1 = up, 1 = down, 0 = stopped

        self.page_host = ft.Container(
            content=content,
            padding=padding,
            expand=True,
            bgcolor=current_theme["bg"],
        )

        # Large head-mouse-friendly targets (58x96 px)
        self.up_label = ft.Text("▲", size=26, weight=ft.FontWeight.BOLD)
        self.down_label = ft.Text("▼", size=26, weight=ft.FontWeight.BOLD)

        self.up_btn = self._build_scroll_button(
            self.up_label, direction=-1, tooltip="Hover or click to scroll up"
        )
        self.down_btn = self._build_scroll_button(
            self.down_label, direction=1, tooltip="Hover or click to scroll down"
        )

        self.rail = ft.Container(
            content=ft.Column(
                controls=[
                    self.up_btn,
                    ft.Container(expand=True),
                    self.down_btn,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
                expand=True,
            ),
            padding=_make_padding(left=6, top=24, right=14, bottom=24),
            width=80,
            bgcolor=current_theme["bg"],
            visible=True,
        )

        super().__init__(
            controls=[self.page_host, self.rail],
            expand=True,
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )

        self.apply_theme(current_theme)

    def _build_scroll_button(
        self, label: ft.Text, direction: int, tooltip: str
    ) -> ft.Container:
        return ft.Container(
            content=label,
            width=58,
            height=96,
            border_radius=14,
            alignment=_center_align(),
            tooltip=tooltip,
            on_hover=lambda e: self._handle_hover(e, direction),
            on_click=lambda e: self._handle_click(direction),
        )

    def _find_scrollable(self, control: ft.Control | None) -> ft.Control | None:
        """Recursively locates the active page's ListView, GridView, or scrollable container."""
        if control is None:
            return None

        if isinstance(control, (ft.ListView, ft.GridView)):
            return control

        scroll_mode = getattr(control, "scroll", None)
        if scroll_mode not in (None, False) and hasattr(control, "scroll_to"):
            return control

        inner = getattr(control, "content", None)
        if inner is not None:
            found = self._find_scrollable(inner)
            if found is not None:
                return found

        children = getattr(control, "controls", None)
        if children:
            for child in children:
                found = self._find_scrollable(child)
                if found is not None:
                    return found

        return None

    def set_content(self, new_content: ft.Control, show_rail: bool = True) -> None:
        """Swaps the displayed page and controls scroll-rail visibility."""
        self._scroll_direction = 0
        self.page_host.content = new_content
        self.rail.visible = show_rail

    def apply_theme(self, theme_dict: dict) -> None:
        self.current_theme = theme_dict
        bg = theme_dict["bg"]
        surface = theme_dict["surface"]
        primary = theme_dict["primary"]

        self.page_host.bgcolor = bg
        self.rail.bgcolor = bg

        for btn, lbl in ((self.up_btn, self.up_label), (self.down_btn, self.down_label)):
            btn.bgcolor = surface
            btn.border = make_border(2, primary)
            lbl.color = primary

    def _set_button_style(self, btn: ft.Container, lbl: ft.Text, active: bool) -> None:
        bg = self.current_theme["bg"]
        surface = self.current_theme["surface"]
        primary = self.current_theme["primary"]

        if active:
            btn.bgcolor = primary
            lbl.color = bg
        else:
            btn.bgcolor = surface
            lbl.color = primary

        if btn.page is not None:
            btn.update()

    async def _scroll_by(
        self, delta: float, duration_ms: int, curve: ft.AnimationCurve
    ) -> None:
        target = self._find_scrollable(self.page_host.content)
        if target is None:
            print("[Scroll] No scrollable control found on active page.")
            return
        try:
            result = target.scroll_to(
                delta=delta,
                duration=duration_ms,
                curve=curve,
            )
            if inspect.isawaitable(result):
                await result
        except Exception as ex:
            print(f"[Scroll] scroll_to error: {ex}")

    async def _hover_scroll_loop(self, direction: int) -> None:
        while self._scroll_direction == direction:
            await self._scroll_by(
                delta=direction * self.hover_step,
                duration_ms=self.hover_interval_ms,
                curve=ft.AnimationCurve.LINEAR,
            )
            await asyncio.sleep(self.hover_interval_ms / 1000.0)

    def _handle_hover(self, e: ft.ControlEvent, direction: int) -> None:
        is_hovered = e.data in (True, "true", "True")
        btn, lbl = (
            (self.up_btn, self.up_label) if direction < 0 else (self.down_btn, self.down_label)
        )
        self._set_button_style(btn, lbl, active=is_hovered)

        if is_hovered:
            if self._scroll_direction != direction:
                self._scroll_direction = direction
                if self.page is not None:
                    self.page.run_task(self._hover_scroll_loop, direction)
        elif self._scroll_direction == direction:
            self._scroll_direction = 0

    def _handle_click(self, direction: int) -> None:
        if self.page is not None:
            self.page.run_task(
                self._scroll_by,
                direction * self.click_step,
                220,
                ft.AnimationCurve.EASE_OUT,
            )
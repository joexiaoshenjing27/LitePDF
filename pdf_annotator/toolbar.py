"""Minimalist single-row top toolbar with Apple HIG segmented control, floating popover, and save badge."""

from __future__ import annotations

from typing import Dict

from PySide6.QtCore import QPoint, QSize, Qt, Signal
from PySide6.QtGui import QAction, QColor, QIntValidator
from PySide6.QtWidgets import (
    QAbstractButton,
    QButtonGroup,
    QComboBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QSlider,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from annotations import PRESET_COLORS, ToolType
from i18n import color_tooltip, tr
from icons import (
    icon_color_dot,
    icon_eraser,
    icon_fit_page,
    icon_fit_width,
    icon_highlight,
    icon_marker,
    icon_open,
    icon_pen,
    icon_redo,
    icon_save_as,
    icon_select,
    icon_settings,
    icon_sidebar,
    icon_status_dot,
    icon_text,
    icon_undo,
    icon_zoom_in,
    icon_zoom_out,
)
from theme import ChevronComboBox, get_palette, is_dark_theme


class StylePopover(QWidget):
    """Floating elevated popover for unified pen menu (Solid / Marker / Highlight / Eraser), colors, and width."""

    color_selected = Signal(str)
    width_changed = Signal(float)
    pen_subtype_selected = Signal(str)  # "pen_solid" | "pen_marker" | "highlight" | "eraser"

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedWidth(336)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 8, 12, 16)
        outer.setSpacing(0)

        self._card = QFrame(self)
        self._card.setObjectName("StylePopover")
        self._shadow = QGraphicsDropShadowEffect(self._card)
        self._shadow.setBlurRadius(20)
        self._shadow.setOffset(0, 4)
        self._card.setGraphicsEffect(self._shadow)
        outer.addWidget(self._card)

        root = QVBoxLayout(self._card)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        self.pen_row = QWidget(self._card)
        pen_layout = QHBoxLayout(self.pen_row)
        pen_layout.setContentsMargins(0, 0, 0, 0)
        pen_layout.setSpacing(4)

        self.solid_btn = self._make_subtool_btn(tr("pen"), tr("pen_tip"), icon_pen("#EF4444"))
        self.solid_btn.clicked.connect(lambda: self.pen_subtype_selected.emit(ToolType.PEN_SOLID.value))

        self.marker_btn = self._make_subtool_btn(tr("marker"), tr("marker_tip"), icon_marker("#2563EB"))
        self.marker_btn.clicked.connect(lambda: self.pen_subtype_selected.emit(ToolType.PEN_MARKER.value))

        self.highlight_btn = self._make_subtool_btn(tr("highlight"), tr("highlight_tip"), icon_highlight("#FACC15"))
        self.highlight_btn.clicked.connect(lambda: self.pen_subtype_selected.emit(ToolType.HIGHLIGHT.value))

        self.eraser_btn = self._make_subtool_btn(tr("eraser"), tr("eraser_tip"), icon_eraser())
        self.eraser_btn.clicked.connect(lambda: self.pen_subtype_selected.emit(ToolType.ERASER.value))

        self._pen_group = QButtonGroup(self)
        self._pen_group.setExclusive(True)
        for b in (self.solid_btn, self.marker_btn, self.highlight_btn, self.eraser_btn):
            self._pen_group.addButton(b)
            pen_layout.addWidget(b, 1)
        root.addWidget(self.pen_row)

        self.color_row_widget = QWidget(self._card)
        color_row = QHBoxLayout(self.color_row_widget)
        color_row.setContentsMargins(0, 0, 0, 0)
        color_row.setSpacing(8)
        self._color_buttons: Dict[str, QPushButton] = {}
        for _name, hex_code in PRESET_COLORS:
            btn = QPushButton()
            btn.setFixedSize(24, 24)
            btn.setCheckable(True)
            btn.setToolTip(color_tooltip(hex_code))
            btn.setStyleSheet(self._swatch_css(hex_code, checked=False))
            btn.clicked.connect(lambda _c=False, hc=hex_code: self._on_color_clicked(hc))
            self._color_buttons[hex_code] = btn
            color_row.addWidget(btn)
        color_row.addStretch(1)
        root.addWidget(self.color_row_widget)

        self.width_row_widget = QWidget(self._card)
        width_row = QHBoxLayout(self.width_row_widget)
        width_row.setContentsMargins(0, 0, 0, 0)
        width_row.setSpacing(8)
        self.width_title = QLabel(tr("width"))
        self.width_title.setObjectName("MutedLabel")
        self.width_slider = QSlider(Qt.Orientation.Horizontal)
        self.width_slider.setRange(1, 16)
        self.width_slider.setValue(3)
        self.width_slider.valueChanged.connect(self._on_slider_changed)
        self.width_value_label = QLabel("3px")
        self.width_value_label.setObjectName("MonoLabel")
        self.width_value_label.setFixedWidth(40)
        self.width_value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        width_row.addWidget(self.width_title)
        width_row.addWidget(self.width_slider, 1)
        width_row.addWidget(self.width_value_label)
        root.addWidget(self.width_row_widget)

        self._last_tool = ToolType.PEN_SOLID
        self._last_color = "#EF4444"
        self._last_width = 3.0
        self._update_shadow_color()

    @staticmethod
    def _make_subtool_btn(text: str, tip: str, icon) -> QToolButton:
        btn = QToolButton()
        btn.setText(text)
        btn.setIcon(icon)
        btn.setIconSize(QSize(20, 20))
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn.setCheckable(True)
        btn.setToolTip(tip)
        btn.setMinimumHeight(48)
        return btn

    @staticmethod
    def _swatch_css(hex_code: str, checked: bool) -> str:
        pal = get_palette()
        border = (
            f"2.5px solid {pal.swatch_border_active}"
            if checked
            else f"1.5px solid {pal.swatch_border}"
        )
        return (
            f"QPushButton {{ background-color: {hex_code}; border: {border}; "
            f"border-radius: 12px; padding: 0px; }}"
        )

    def _update_shadow_color(self) -> None:
        if is_dark_theme():
            self._shadow.setColor(QColor(0, 0, 0, 140))
        else:
            self._shadow.setColor(QColor(15, 23, 42, 42))

    def refresh_theme(self) -> None:
        self._update_shadow_color()
        self.solid_btn.setIcon(
            icon_pen(self._last_color if self._last_tool == ToolType.PEN_SOLID else "#EF4444")
        )
        self.marker_btn.setIcon(
            icon_marker(self._last_color if self._last_tool == ToolType.PEN_MARKER else "#2563EB")
        )
        self.highlight_btn.setIcon(
            icon_highlight(self._last_color if self._last_tool == ToolType.HIGHLIGHT else "#FACC15")
        )
        self.eraser_btn.setIcon(icon_eraser())
        self.sync_state(self._last_tool, self._last_color, self._last_width)

    def retranslate_ui(self) -> None:
        self.solid_btn.setText(tr("pen"))
        self.solid_btn.setToolTip(tr("pen_tip"))
        self.marker_btn.setText(tr("marker"))
        self.marker_btn.setToolTip(tr("marker_tip"))
        self.highlight_btn.setText(tr("highlight"))
        self.highlight_btn.setToolTip(tr("highlight_tip"))
        self.eraser_btn.setText(tr("eraser"))
        self.eraser_btn.setToolTip(tr("eraser_tip"))
        for hc, btn in self._color_buttons.items():
            btn.setToolTip(color_tooltip(hc))
        self.width_title.setText(tr("size") if self._last_tool == ToolType.TEXT else tr("width"))

    def sync_state(self, tool: ToolType, color: str, width: float) -> None:
        self._last_tool = tool
        self._last_color = color
        self._last_width = float(width)
        is_pen_family = tool in (
            ToolType.PEN_SOLID,
            ToolType.PEN_MARKER,
            ToolType.HIGHLIGHT,
            ToolType.ERASER,
        )
        self.pen_row.setVisible(is_pen_family)
        if is_pen_family:
            self.solid_btn.setChecked(tool == ToolType.PEN_SOLID)
            self.marker_btn.setChecked(tool == ToolType.PEN_MARKER)
            self.highlight_btn.setChecked(tool == ToolType.HIGHLIGHT)
            self.eraser_btn.setChecked(tool == ToolType.ERASER)
            active_tint = "#5AC8FA" if is_dark_theme() else "#0066CC"
            self.solid_btn.setIcon(
                icon_pen(
                    color if tool == ToolType.PEN_SOLID else "#EF4444",
                    stroke_color=active_tint if tool == ToolType.PEN_SOLID else None,
                )
            )
            self.marker_btn.setIcon(
                icon_marker(
                    color if tool == ToolType.PEN_MARKER else "#2563EB",
                    stroke_color=active_tint if tool == ToolType.PEN_MARKER else None,
                )
            )
            self.highlight_btn.setIcon(
                icon_highlight(
                    color if tool == ToolType.HIGHLIGHT else "#FACC15",
                    stroke_color=active_tint if tool == ToolType.HIGHLIGHT else None,
                )
            )
            self.eraser_btn.setIcon(
                icon_eraser(stroke_color=active_tint if tool == ToolType.ERASER else None)
            )

        show_style_controls = tool != ToolType.ERASER
        self.color_row_widget.setVisible(show_style_controls)
        self.width_row_widget.setVisible(show_style_controls)
        self.width_title.setText(tr("size") if tool == ToolType.TEXT else tr("width"))

        if show_style_controls:
            for hc, btn in self._color_buttons.items():
                is_sel = hc.lower() == color.lower()
                btn.setChecked(is_sel)
                btn.setStyleSheet(self._swatch_css(hc, checked=is_sel))

            lo, hi = (8, 28) if tool == ToolType.TEXT else (1, 16)
            w_int = max(lo, min(hi, int(round(width))))
            self.width_slider.blockSignals(True)
            self.width_slider.setRange(lo, hi)
            self.width_slider.setValue(w_int)
            self.width_slider.blockSignals(False)
            self.width_value_label.setText(f"{w_int}pt" if tool == ToolType.TEXT else f"{w_int}px")

        self.adjustSize()

    def _on_color_clicked(self, hex_code: str) -> None:
        for hc, btn in self._color_buttons.items():
            btn.setStyleSheet(self._swatch_css(hc, checked=(hc == hex_code)))
        self.color_selected.emit(hex_code)

    def _on_slider_changed(self, value: int) -> None:
        unit = "pt" if self._last_tool == ToolType.TEXT else "px"
        self.width_value_label.setText(f"{value}{unit}")
        self.width_changed.emit(float(value))


class TopToolBar(QFrame):
    """Compact single-row toolbar with crisp icons, segmented mode control, navigation, zoom, and save badge."""

    open_requested = Signal()
    save_as_requested = Signal()
    export_flattened_requested = Signal()
    sidebar_toggled = Signal(bool)
    page_jump_requested = Signal(int)
    zoom_in_requested = Signal()
    zoom_out_requested = Signal()
    zoom_preset_requested = Signal(float)
    fit_width_requested = Signal()
    fit_page_requested = Signal()
    tool_selected = Signal(str)
    color_selected = Signal(str)
    width_changed = Signal(float)
    undo_requested = Signal()
    redo_requested = Signal()
    save_retry_requested = Signal()
    settings_requested = Signal()

    ZOOM_PRESETS = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0]
    PEN_FAMILY_TOOLS = (
        ToolType.PEN_SOLID,
        ToolType.PEN_MARKER,
        ToolType.HIGHLIGHT,
        ToolType.ERASER,
    )

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("TopToolBar")
        self.setFixedHeight(48)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(4)

        # 1. Sidebar toggle, File open & Save As
        file_group = QHBoxLayout()
        file_group.setContentsMargins(0, 0, 0, 0)
        file_group.setSpacing(2)

        self.sidebar_btn = QToolButton()
        self.sidebar_btn.setObjectName("SidebarToggle")
        self.sidebar_btn.setIcon(icon_sidebar())
        self.sidebar_btn.setIconSize(QSize(18, 18))
        self.sidebar_btn.setFixedSize(32, 32)
        self.sidebar_btn.setCheckable(True)
        self.sidebar_btn.setEnabled(False)
        self.sidebar_btn.clicked.connect(self._on_sidebar_btn_clicked)
        file_group.addWidget(self.sidebar_btn)

        self.open_btn = QToolButton()
        self.open_btn.setIcon(icon_open())
        self.open_btn.setIconSize(QSize(18, 18))
        self.open_btn.setFixedHeight(32)
        self.open_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.open_btn.clicked.connect(self.open_requested.emit)
        file_group.addWidget(self.open_btn)

        self.save_as_btn = QToolButton()
        self.save_as_btn.setIcon(icon_save_as())
        self.save_as_btn.setIconSize(QSize(18, 18))
        self.save_as_btn.setFixedHeight(32)
        self.save_as_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.save_as_btn.clicked.connect(self._show_save_menu)
        file_group.addWidget(self.save_as_btn)

        self.save_as_menu = QMenu(self)
        self._act_save_editable = QAction(self)
        self._act_save_editable.triggered.connect(self.save_as_requested.emit)
        self._act_export_flat = QAction(self)
        self._act_export_flat.triggered.connect(self.export_flattened_requested.emit)
        self.save_as_menu.addAction(self._act_save_editable)
        self.save_as_menu.addAction(self._act_export_flat)
        layout.addLayout(file_group)

        layout.addWidget(self._make_divider())

        # 2. Undo / Redo
        history_group = QHBoxLayout()
        history_group.setContentsMargins(0, 0, 0, 0)
        history_group.setSpacing(2)

        self.undo_btn = QToolButton()
        self.undo_btn.setIcon(icon_undo())
        self.undo_btn.setIconSize(QSize(18, 18))
        self.undo_btn.setFixedSize(32, 32)
        self.undo_btn.setEnabled(False)
        self.undo_btn.clicked.connect(self.undo_requested.emit)
        history_group.addWidget(self.undo_btn)

        self.redo_btn = QToolButton()
        self.redo_btn.setIcon(icon_redo())
        self.redo_btn.setIconSize(QSize(18, 18))
        self.redo_btn.setFixedSize(32, 32)
        self.redo_btn.setEnabled(False)
        self.redo_btn.clicked.connect(self.redo_requested.emit)
        history_group.addWidget(self.redo_btn)
        layout.addLayout(history_group)

        layout.addWidget(self._make_divider())

        # 3. Tool segmented control + Style button
        self.tool_segmented = QFrame(self)
        self.tool_segmented.setObjectName("ToolSegmentedControl")
        self.tool_segmented.setFixedHeight(32)
        seg_layout = QHBoxLayout(self.tool_segmented)
        seg_layout.setContentsMargins(2, 2, 2, 2)
        seg_layout.setSpacing(2)

        self.tool_group = QButtonGroup(self)
        self.tool_group.setExclusive(True)
        self._tool_buttons: Dict[str, QToolButton] = {}

        for tool_id, ic in [
            ("select", icon_select()),
            ("text", icon_text()),
            ("pen", icon_pen("#EF4444")),
        ]:
            btn = QToolButton()
            btn.setIcon(ic)
            btn.setIconSize(QSize(18, 18))
            btn.setFixedHeight(28)
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            btn.setCheckable(True)
            if tool_id == "pen":
                btn.clicked.connect(self._on_pen_button_clicked)
            else:
                btn.clicked.connect(lambda _checked=False, tid=tool_id: self.tool_selected.emit(tid))
            self.tool_group.addButton(btn)
            self._tool_buttons[tool_id] = btn
            seg_layout.addWidget(btn)

        self._tool_buttons["select"].setChecked(True)
        layout.addWidget(self.tool_segmented)

        self.style_btn = QToolButton()
        self.style_btn.setObjectName("StyleButton")
        self.style_btn.setIcon(icon_color_dot("#EF4444"))
        self.style_btn.setIconSize(QSize(16, 16))
        self.style_btn.setFixedHeight(32)
        self.style_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.style_btn.clicked.connect(self._toggle_style_popover)
        layout.addWidget(self.style_btn)

        self.style_popover = StylePopover(self)
        self.style_popover.color_selected.connect(self.color_selected.emit)
        self.style_popover.width_changed.connect(self.width_changed.emit)
        self.style_popover.pen_subtype_selected.connect(self.tool_selected.emit)

        layout.addWidget(self._make_divider())

        # 4. Zoom controls
        zoom_group = QHBoxLayout()
        zoom_group.setContentsMargins(0, 0, 0, 0)
        zoom_group.setSpacing(2)

        self.zoom_out_btn = QToolButton()
        self.zoom_out_btn.setIcon(icon_zoom_out())
        self.zoom_out_btn.setIconSize(QSize(18, 18))
        self.zoom_out_btn.setFixedSize(32, 32)
        self.zoom_out_btn.clicked.connect(self.zoom_out_requested.emit)
        zoom_group.addWidget(self.zoom_out_btn)

        self.zoom_combo = ChevronComboBox()
        self.zoom_combo.setObjectName("ZoomCombo")
        self.zoom_combo.setAttribute(Qt.WidgetAttribute.WA_MacShowFocusRect, False)
        self.zoom_combo.setFixedSize(72, 32)
        for preset in self.ZOOM_PRESETS:
            self.zoom_combo.addItem(f"{int(preset * 100)}%", preset)
        self.zoom_combo.setCurrentIndex(2)
        self.zoom_combo.currentIndexChanged.connect(self._on_zoom_combo_changed)
        zoom_group.addWidget(self.zoom_combo)

        self.zoom_in_btn = QToolButton()
        self.zoom_in_btn.setIcon(icon_zoom_in())
        self.zoom_in_btn.setIconSize(QSize(18, 18))
        self.zoom_in_btn.setFixedSize(32, 32)
        self.zoom_in_btn.clicked.connect(self.zoom_in_requested.emit)
        zoom_group.addWidget(self.zoom_in_btn)

        self.fit_width_btn = QToolButton()
        self.fit_width_btn.setIcon(icon_fit_width())
        self.fit_width_btn.setIconSize(QSize(18, 18))
        self.fit_width_btn.setFixedSize(32, 32)
        self.fit_width_btn.clicked.connect(self.fit_width_requested.emit)
        zoom_group.addWidget(self.fit_width_btn)

        self.fit_page_btn = QToolButton()
        self.fit_page_btn.setIcon(icon_fit_page())
        self.fit_page_btn.setIconSize(QSize(18, 18))
        self.fit_page_btn.setFixedSize(32, 32)
        self.fit_page_btn.clicked.connect(self.fit_page_requested.emit)
        zoom_group.addWidget(self.fit_page_btn)
        layout.addLayout(zoom_group)

        layout.addWidget(self._make_divider())

        # 5. Cohesive Page indicator
        self.page_pill = QFrame(self)
        self.page_pill.setObjectName("PagePill")
        self.page_pill.setFixedHeight(32)
        page_layout = QHBoxLayout(self.page_pill)
        page_layout.setContentsMargins(8, 0, 8, 0)
        page_layout.setSpacing(2)

        self.page_input = QLineEdit("0")
        self.page_input.setObjectName("PageInput")
        self.page_input.setAttribute(Qt.WidgetAttribute.WA_MacShowFocusRect, False)
        self.page_input.setFixedWidth(36)
        self.page_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.page_input.setValidator(QIntValidator(1, 99999, self))
        self.page_input.returnPressed.connect(self._on_page_input_commit)
        page_layout.addWidget(self.page_input)

        self.page_total_label = QLabel("/ 0")
        self.page_total_label.setObjectName("MonoLabel")
        page_layout.addWidget(self.page_total_label)
        layout.addWidget(self.page_pill)

        layout.addStretch(1)

        # 6. Right-side quiet live status indicator & Settings gear button
        self.save_badge = QPushButton()
        self.save_badge.setObjectName("SaveBadge")
        self.save_badge.setFlat(True)
        self.save_badge.setIconSize(QSize(10, 10))
        self.save_badge.setFixedHeight(28)
        self.save_badge.setCursor(Qt.CursorShape.ArrowCursor)
        self.save_badge.clicked.connect(self._on_save_badge_clicked)
        layout.addWidget(self.save_badge)

        self.settings_btn = QToolButton()
        self.settings_btn.setIcon(icon_settings())
        self.zoom_combo.update()
        self.settings_btn.setIconSize(QSize(18, 18))
        self.settings_btn.setFixedSize(32, 32)
        self.settings_btn.clicked.connect(self.settings_requested.emit)
        layout.addWidget(self.settings_btn)

        self._save_state = "idle"
        self._total_pages = 0
        self._active_tool = ToolType.SELECT
        self._active_color = "#EF4444"
        self._active_width = 2.5
        self._last_pen_tool = ToolType.PEN_SOLID
        self._last_pen_color = "#EF4444"
        self._selected_tb_override = None

        for btn in self.findChildren(QAbstractButton):
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.retranslate_ui()

    @staticmethod
    def _make_divider() -> QFrame:
        line = QFrame()
        line.setFrameShape(QFrame.Shape.VLine)
        line.setObjectName("ToolbarDivider")
        line.setFixedSize(1, 20)
        return line

    def retranslate_ui(self) -> None:
        self.open_btn.setText(tr("open"))
        self.open_btn.setToolTip(tr("open_tip"))
        self.sidebar_btn.setToolTip(tr("sidebar_tip"))
        self.sidebar_btn.setAccessibleName(tr("sidebar_tip"))
        self.save_as_btn.setText(tr("save_as"))
        self.save_as_btn.setToolTip(tr("save_as_tip"))
        self._act_save_editable.setText(tr("save_as_editable"))
        self._act_export_flat.setText(tr("export_flattened"))

        self.undo_btn.setToolTip(tr("undo_tip"))
        self.undo_btn.setAccessibleName(tr("undo_tip"))
        self.redo_btn.setToolTip(tr("redo_tip"))
        self.redo_btn.setAccessibleName(tr("redo_tip"))

        self._tool_buttons["select"].setText(tr("select"))
        self._tool_buttons["select"].setToolTip(tr("select_tip"))
        self._tool_buttons["text"].setText(tr("text"))
        self._tool_buttons["text"].setToolTip(tr("text_tip"))
        self._tool_buttons["pen"].setToolTip(tr("draw_tip"))

        self.style_btn.setToolTip(tr("style_tip"))
        self.zoom_out_btn.setToolTip(tr("zoom_out_tip"))
        self.zoom_out_btn.setAccessibleName(tr("zoom_out_tip"))
        self.zoom_combo.setToolTip(tr("zoom_preset_tip"))
        self.zoom_combo.setAccessibleName(tr("zoom_preset_tip"))
        self.zoom_in_btn.setToolTip(tr("zoom_in_tip"))
        self.zoom_in_btn.setAccessibleName(tr("zoom_in_tip"))
        self.fit_width_btn.setToolTip(tr("fit_width_tip"))
        self.fit_width_btn.setAccessibleName(tr("fit_width_tip"))
        self.fit_page_btn.setToolTip(tr("fit_page_tip"))
        self.fit_page_btn.setAccessibleName(tr("fit_page_tip"))
        self.page_input.setToolTip(tr("page_jump_tip"))
        self.page_input.setAccessibleName(tr("page_jump_tip"))
        self.settings_btn.setToolTip(tr("settings_tip"))
        self.settings_btn.setAccessibleName(tr("settings_tip"))

        self.style_popover.retranslate_ui()
        if self._selected_tb_override is not None:
            self.sync_selected_textbox_style(*self._selected_tb_override)
        else:
            self.set_active_tool(self._active_tool, self._active_color, self._active_width)

        status_key_map = {
            "idle": "status_idle",
            "saved": "status_saved",
            "saving": "status_saving",
            "error": "status_error",
        }
        self.set_save_status(tr(status_key_map.get(self._save_state, "status_idle")), self._save_state)

    def set_page_info(self, current_1based: int, total: int) -> None:
        self._total_pages = total
        self.page_input.setText(str(current_1based))
        self.page_total_label.setText(f"/ {total}")

    def set_zoom_display(self, zoom: float) -> None:
        pct_text = f"{int(round(zoom * 100))}%"
        self.zoom_combo.blockSignals(True)
        idx = self.zoom_combo.findText(pct_text)
        if idx >= 0:
            self.zoom_combo.setCurrentIndex(idx)
        else:
            self.zoom_combo.setEditText(pct_text)
        self.zoom_combo.blockSignals(False)

    def _segment_stroke_colors(self) -> tuple[str, str]:
        pal = get_palette()
        return pal.accent, pal.text_secondary

    def set_active_tool(self, tool: ToolType, color: str, width: float) -> None:
        self._active_tool = tool
        self._active_color = color
        self._active_width = width

        is_pen_family = tool in self.PEN_FAMILY_TOOLS
        btn_key = "pen" if is_pen_family else tool.value
        btn = self._tool_buttons.get(btn_key)
        if btn is not None:
            btn.setChecked(True)

        active_tint, muted_tint = self._segment_stroke_colors()
        self._tool_buttons["select"].setIcon(
            icon_select(stroke_color=active_tint if tool == ToolType.SELECT else muted_tint)
        )
        self._tool_buttons["text"].setIcon(
            icon_text(
                accent_color=color if tool == ToolType.TEXT else muted_tint,
                stroke_color=active_tint if tool == ToolType.TEXT else muted_tint,
            )
        )

        pen_btn = self._tool_buttons["pen"]
        pen_stroke = active_tint if is_pen_family else muted_tint
        if tool == ToolType.PEN_SOLID:
            self._last_pen_tool = tool
            self._last_pen_color = color
            pen_btn.setText(tr("pen_menu"))
            pen_btn.setIcon(icon_pen(color, stroke_color=pen_stroke))
        elif tool == ToolType.PEN_MARKER:
            self._last_pen_tool = tool
            self._last_pen_color = color
            pen_btn.setText(tr("marker_menu"))
            pen_btn.setIcon(icon_marker(color, stroke_color=pen_stroke))
        elif tool == ToolType.HIGHLIGHT:
            self._last_pen_tool = tool
            self._last_pen_color = color
            pen_btn.setText(tr("highlight_menu"))
            pen_btn.setIcon(icon_highlight(color, stroke_color=pen_stroke))
        elif tool == ToolType.ERASER:
            self._last_pen_tool = tool
            pen_btn.setText(tr("eraser_menu"))
            pen_btn.setIcon(icon_eraser(stroke_color=pen_stroke))
        else:
            pen_btn.setText(tr("draw"))
            if self._last_pen_tool == ToolType.PEN_SOLID:
                pen_btn.setIcon(icon_pen(self._last_pen_color, stroke_color=muted_tint))
            elif self._last_pen_tool == ToolType.PEN_MARKER:
                pen_btn.setIcon(icon_marker(self._last_pen_color, stroke_color=muted_tint))
            elif self._last_pen_tool == ToolType.HIGHLIGHT:
                pen_btn.setIcon(icon_highlight(self._last_pen_color, stroke_color=muted_tint))
            elif self._last_pen_tool == ToolType.ERASER:
                pen_btn.setIcon(icon_eraser(stroke_color=muted_tint))

        has_popover = tool in (ToolType.TEXT,) + self.PEN_FAMILY_TOOLS
        self.style_btn.setEnabled(has_popover)
        if tool == ToolType.ERASER:
            self.style_btn.setText(tr("eraser_menu"))
            self.style_btn.setIcon(icon_eraser())
        elif has_popover:
            unit = "pt" if tool == ToolType.TEXT else "px"
            self.style_btn.setText(f"{int(round(width))}{unit} ▾")
            self.style_btn.setIcon(icon_color_dot(color))
        else:
            self.style_btn.setText(tr("style_menu"))
            self.style_btn.setIcon(icon_color_dot(get_palette().text_secondary))

        self.style_popover.sync_state(tool, color, width)

    def _update_sidebar_icon(self) -> None:
        if self.sidebar_btn.isChecked() and self.sidebar_btn.isEnabled():
            tint = "#5AC8FA" if is_dark_theme() else "#0066CC"
            self.sidebar_btn.setIcon(icon_sidebar(stroke_color=tint))
        else:
            self.sidebar_btn.setIcon(icon_sidebar())

    def _on_sidebar_btn_clicked(self, checked: bool) -> None:
        self._update_sidebar_icon()
        self.sidebar_toggled.emit(bool(checked))

    def set_sidebar_checked(self, checked: bool) -> None:
        self.sidebar_btn.blockSignals(True)
        self.sidebar_btn.setChecked(bool(checked))
        self.sidebar_btn.blockSignals(False)
        self._update_sidebar_icon()

    def set_sidebar_enabled(self, enabled: bool) -> None:
        self.sidebar_btn.setEnabled(bool(enabled))
        if not enabled:
            self.set_sidebar_checked(False)
        else:
            self._update_sidebar_icon()

    def refresh_theme(self) -> None:
        """Regenerate theme-dependent vector icons, swatches, popover shadow, and status badge styling."""
        self._update_sidebar_icon()
        self.open_btn.setIcon(icon_open())
        self.save_as_btn.setIcon(icon_save_as())
        self.undo_btn.setIcon(icon_undo())
        self.redo_btn.setIcon(icon_redo())
        self.zoom_out_btn.setIcon(icon_zoom_out())
        self.zoom_in_btn.setIcon(icon_zoom_in())
        self.fit_width_btn.setIcon(icon_fit_width())
        self.fit_page_btn.setIcon(icon_fit_page())
        self.settings_btn.setIcon(icon_settings())
        self.zoom_combo.update()

        self.style_popover.refresh_theme()
        if self._selected_tb_override is not None:
            self.set_active_tool(self._active_tool, self._active_color, self._active_width)
            self.sync_selected_textbox_style(*self._selected_tb_override)
        else:
            self.set_active_tool(self._active_tool, self._active_color, self._active_width)

        self.set_save_status(self.save_badge.text(), self._save_state)

    def sync_selected_textbox_style(self, color: str | None, font_size: float | None) -> None:
        if color is not None and font_size is not None:
            self._selected_tb_override = (color, float(font_size))
            self.style_btn.setEnabled(True)
            self.style_btn.setText(f"{int(round(font_size))}pt ▾")
            self.style_btn.setIcon(icon_color_dot(color))
            self.style_popover.sync_state(ToolType.TEXT, color, float(font_size))
        else:
            self._selected_tb_override = None
            self.set_active_tool(self._active_tool, self._active_color, self._active_width)

    def set_undo_redo_state(self, can_undo: bool, can_redo: bool) -> None:
        self.undo_btn.setEnabled(can_undo)
        self.redo_btn.setEnabled(can_redo)

    def set_save_status(self, text: str, state: str = "idle") -> None:
        self._save_state = state
        clean_text = text.lstrip("● ").strip()
        pal = get_palette()
        dot_color = {
            "saved": pal.status_saved,
            "saving": pal.status_saving,
            "error": pal.status_error,
        }.get(state, pal.text_secondary)
        self.save_badge.setIcon(icon_status_dot(dot_color))
        self.save_badge.setText(clean_text)
        self.save_badge.setProperty("state", state)
        self.save_badge.setCursor(
            Qt.CursorShape.PointingHandCursor
            if state == "error"
            else Qt.CursorShape.ArrowCursor
        )
        self.save_badge.style().unpolish(self.save_badge)
        self.save_badge.style().polish(self.save_badge)

    def _on_pen_button_clicked(self) -> None:
        if self._active_tool not in self.PEN_FAMILY_TOOLS:
            self.tool_selected.emit("pen")
        else:
            self._open_popover_under(self._tool_buttons["pen"])

    def _open_popover_under(self, anchor_btn: QWidget) -> None:
        if self.style_popover.isVisible():
            self.style_popover.hide()
            return
        if self._selected_tb_override is not None and anchor_btn is self.style_btn:
            self.style_popover.sync_state(ToolType.TEXT, self._selected_tb_override[0], self._selected_tb_override[1])
        else:
            self.style_popover.sync_state(self._active_tool, self._active_color, self._active_width)
        pos = anchor_btn.mapToGlobal(QPoint(-10, anchor_btn.height() + 2))
        self.style_popover.move(pos)
        self.style_popover.show()

    def _show_save_menu(self) -> None:
        pos = self.save_as_btn.mapToGlobal(QPoint(0, self.save_as_btn.height() + 4))
        self.save_as_menu.exec(pos)

    def _toggle_style_popover(self) -> None:
        self._open_popover_under(self.style_btn)

    def _on_save_badge_clicked(self) -> None:
        if self._save_state == "error":
            self.save_retry_requested.emit()

    def _on_page_input_commit(self) -> None:
        if self._total_pages <= 0:
            return
        try:
            page_num = int(self.page_input.text().strip())
        except ValueError:
            return
        page_num = max(1, min(page_num, self._total_pages))
        self.page_jump_requested.emit(page_num - 1)

    def _on_zoom_combo_changed(self, index: int) -> None:
        val = self.zoom_combo.itemData(index)
        if isinstance(val, (int, float)):
            self.zoom_preset_requested.emit(float(val))

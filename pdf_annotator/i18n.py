"""Lightweight bilingual (English / Simplified Chinese) localization with QSettings persistence."""

from __future__ import annotations

from typing import Dict

from PySide6.QtCore import QSettings

LANG_EN = "en"
LANG_ZH = "zh"

_STRINGS: Dict[str, Dict[str, str]] = {
    LANG_EN: {
        "app_title": "LitePDF — Lightweight PDF Reader & Annotator",
        "empty_hint": "Press Ctrl+O or click Open to load a local PDF file",
        "copy_action": "Copy (Ctrl+C)",
        "open": "Open",
        "open_tip": "Open local PDF file (Ctrl+O)",
        "save_as": "Save As",
        "save_as_tip": "Save as a new PDF file (Ctrl+Shift+S, or Ctrl+S when already saved)",
        "undo_tip": "Undo last edit (Ctrl+Z)",
        "redo_tip": "Redo last undone edit (Ctrl+Y)",
        "select": "Select",
        "select_tip": "Select / Browse / Copy text (V / Esc)",
        "text": "Text",
        "text_tip": "Resizable text box annotation (T)",
        "draw": "Draw ▾",
        "draw_tip": "Drawing menu: Pen / Marker / Highlight / Eraser (P / H / E)",
        "pen": "Pen",
        "pen_menu": "Pen ▾",
        "pen_tip": "Smooth 100% opaque solid pen (P)",
        "marker": "Marker",
        "marker_menu": "Marker ▾",
        "marker_tip": "Semi-transparent chisel-tip marker",
        "highlight": "Highlight",
        "highlight_menu": "Highlight ▾",
        "highlight_tip": "Smart character-accurate highlighter (H)",
        "eraser": "Eraser",
        "eraser_menu": "Eraser ▾",
        "eraser_tip": "Object-level vector eraser (E)",
        "style_menu": "Style ▾",
        "style_tip": "Choose pen type, highlight, eraser, color, and stroke width",
        "width": "Width",
        "size": "Size",
        "zoom_out_tip": "Zoom Out (Ctrl+-)",
        "zoom_preset_tip": "Zoom preset",
        "zoom_in_tip": "Zoom In (Ctrl++)",
        "fit_width_tip": "Fit Width",
        "fit_page_tip": "Fit Page",
        "page_jump_tip": "Enter page number and press Enter",
        "settings_tip": "Settings (Language)",
        "settings_title": "Settings",
        "language_label": "Interface Language",
        "close_btn": "Close",
        "status_idle": "No File",
        "status_saved": "Saved",
        "status_saving": "Saving...",
        "status_error": "Save Failed (Retry)",
        "dialog_open_title": "Open PDF File",
        "dialog_save_as_title": "Save PDF As",
        "dialog_pdf_filter": "PDF Documents (*.pdf)",
        "err_open_title": "Open Failed",
        "err_open_body": "Could not open PDF file:\n{err}",
        "err_save_title": "Save As Failed",
        "err_save_body": "Could not save PDF file:\n{err}",
        "err_unknown": "Unknown error",
        "color_tip": "Color: {name}",
        "color_black": "Black",
        "color_red": "Red",
        "color_blue": "Blue",
        "color_green": "Green",
        "color_yellow": "Yellow",
    },
    LANG_ZH: {
        "app_title": "LitePDF — 轻量级 PDF 阅读与批注",
        "empty_hint": "按 Ctrl+O 或点击左上角「打开」加载本地 PDF 文件",
        "copy_action": "复制 (Ctrl+C)",
        "open": "打开",
        "open_tip": "打开本地 PDF 文件 (Ctrl+O)",
        "save_as": "另存为",
        "save_as_tip": "另存为新的 PDF 文件 (Ctrl+Shift+S；已保存时按 Ctrl+S 也可触发)",
        "undo_tip": "撤销上一步批注操作 (Ctrl+Z)",
        "redo_tip": "重做已撤销的操作 (Ctrl+Y)",
        "select": "选择",
        "select_tip": "选择 / 浏览 / 复制文字 (V / Esc)",
        "text": "文本",
        "text_tip": "可调宽文本框批注 (T)",
        "draw": "画笔 ▾",
        "draw_tip": "画笔菜单：圆珠笔 / 记号笔 / 高光 / 橡皮 (P / H / E)",
        "pen": "圆珠笔",
        "pen_menu": "圆珠笔 ▾",
        "pen_tip": "100% 不透明平滑实线 (P)",
        "marker": "记号笔",
        "marker_menu": "记号笔 ▾",
        "marker_tip": "半透明宽扁软笔，支持叠加",
        "highlight": "高光",
        "highlight_menu": "高光 ▾",
        "highlight_tip": "逐字精准高光笔 (H)",
        "eraser": "橡皮",
        "eraser_menu": "橡皮 ▾",
        "eraser_tip": "对象级矢量橡皮擦 (E)",
        "style_menu": "样式 ▾",
        "style_tip": "设置当前工具的笔型、高光、橡皮、颜色与粗细",
        "width": "粗细",
        "size": "字号",
        "zoom_out_tip": "缩小 (Ctrl+-)",
        "zoom_preset_tip": "选择缩放比例",
        "zoom_in_tip": "放大 (Ctrl++)",
        "fit_width_tip": "适应窗口宽度",
        "fit_page_tip": "适应整页",
        "page_jump_tip": "输入页码后按回车跳转",
        "settings_tip": "设置（切换中英文语言）",
        "settings_title": "设置",
        "language_label": "界面语言",
        "close_btn": "关闭",
        "status_idle": "未打开文件",
        "status_saved": "已保存",
        "status_saving": "保存中...",
        "status_error": "保存失败(点击重试)",
        "dialog_open_title": "打开 PDF 文件",
        "dialog_save_as_title": "另存为 PDF 文件",
        "dialog_pdf_filter": "PDF 文档 (*.pdf)",
        "err_open_title": "打开失败",
        "err_open_body": "无法读取 PDF 文件：\n{err}",
        "err_save_title": "另存为失败",
        "err_save_body": "无法保存 PDF 文件：\n{err}",
        "err_unknown": "未知错误",
        "color_tip": "颜色：{name}",
        "color_black": "黑",
        "color_red": "红",
        "color_blue": "蓝",
        "color_green": "绿",
        "color_yellow": "黄",
    },
}

_COLOR_KEY_BY_HEX: Dict[str, str] = {
    "#111827": "color_black",
    "#EF4444": "color_red",
    "#2563EB": "color_blue",
    "#16A34A": "color_green",
    "#FACC15": "color_yellow",
}


def _settings() -> QSettings:
    return QSettings("LitePDF", "LitePDF")


def load_saved_language() -> str:
    val = str(_settings().value("ui/language", LANG_EN))
    return val if val in _STRINGS else LANG_EN


_current_lang: str = load_saved_language()


def get_language() -> str:
    return _current_lang


def set_language(lang: str) -> str:
    global _current_lang
    if lang not in _STRINGS:
        lang = LANG_EN
    _current_lang = lang
    s = _settings()
    s.setValue("ui/language", lang)
    s.sync()
    return _current_lang


def tr(key: str, **kwargs) -> str:
    table = _STRINGS.get(_current_lang, _STRINGS[LANG_EN])
    text = table.get(key, _STRINGS[LANG_EN].get(key, key))
    return text.format(**kwargs) if kwargs else text


def color_tooltip(hex_code: str) -> str:
    ckey = _COLOR_KEY_BY_HEX.get(hex_code.upper(), "color_black")
    return tr("color_tip", name=tr(ckey))

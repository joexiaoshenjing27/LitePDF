<p align="center">
  <img src="pdf_annotator/assets/app_icon.png" width="96" height="96" alt="LitePDF 图标">
</p>

# LitePDF — 轻量级 Windows 本地 PDF 阅读与批注工具

[English](README.md) | **简体中文**

[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0078D6?logo=windows)](https://github.com/joexiaoshenjing27/LitePDF)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Release](https://img.shields.io/badge/Release-v1.2.3-10B981)](https://github.com/joexiaoshenjing27/LitePDF/releases/latest)
[![Languages](https://img.shields.io/badge/Languages-11%20Supported-0EA5E9)](https://github.com/joexiaoshenjing27/LitePDF)
[![Theme](https://img.shields.io/badge/Theme-Light%20%26%20Dark-6366F1)](https://github.com/joexiaoshenjing27/LitePDF)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Built with](https://img.shields.io/badge/Built%20with-Google%20Antigravity%20%26%20Gemini-4285F4)](https://antigravity.google)

---

## ⬇️ 下载安装（Windows 10 / 11）

👉 **[前往 GitHub Releases 最新下载页面](https://github.com/joexiaoshenjing27/LitePDF/releases/latest)**

<p align="center">
  <a href="https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF_Setup_1.2.3.exe"><img src="https://img.shields.io/badge/⬇_下载安装程序_(推荐)-LitePDF__Setup__1.2.3.exe-10B981?style=for-the-badge&logo=windows" alt="下载 Windows 安装包"></a>
  <a href="https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF.exe"><img src="https://img.shields.io/badge/⬇_下载绿色便携版-LitePDF.exe-0078D6?style=for-the-badge&logo=windows" alt="下载便携版 EXE"></a>
</p>

| 安装包类型 | 推荐度 | 说明 |
|---|---|---|
| **[LitePDF_Setup_1.2.3.exe](https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF_Setup_1.2.3.exe)** | **首选推荐（安装包）** | 标准 Windows 安装向导：自动创建开始菜单与桌面快捷方式、注册 `.pdf` 右键「打开方式」与默认应用关联、支持干净卸载，并**支持直接覆盖升级旧版本**（自动保留语言与主题设置）。 |
| **[LitePDF.exe](https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF.exe)** | 绿色便携版 | 单文件免安装版本，下载后双击即可直接运行。 |

> ✅ **普通用户**：使用安装包或便携版均**无需安装 Python 或任何运行环境**，直接前往 [Releases 下载页](https://github.com/joexiaoshenjing27/LitePDF/releases/latest) 下载 **`LitePDF_Setup_1.2.3.exe`** 运行即可（已装旧版可直接覆盖安装升级）。  
> ⚠️ **提示**：除非需要阅读或自行编译源码，否则**无需下载** `Source code (zip)`。

---

## ✨ 核心特性

- **零 Windows 文件锁**：读取本地 PDF 时先全量载入内存流，不占用原文件句柄，彻底避免 Windows 下自动保存冲突。
- **原生 PDF `/Annots` 双向兼容 + 原子自动保存**：批注（支持中文 `china-s` 的文本框、手写笔迹、智能高光）均写入标准 PDF 批注结构，可在 Edge、Chrome、Adobe Acrobat 中直接查看；修改后 1.5 秒防抖并通过 `os.replace()` 原子替换保存。
- **11 种世界热门语言（设置中即时切换）**：
  - `English`、`简体中文`、`繁體中文`、`日本語`、`한국어`、`Español`、`Français`、`Deutsch`、`Português`、`Русский`、`Italiano`
- **浅色 / 深色双主题切换（设置中即时切换）**：
  - 点击右上角 **设置（⚙️）** 即可通过可视化工作区预览卡片在 **浅色（Archival Studio）** 与 **深色（Midnight Desk）** 主题间实时切换，同步更新分段工具栏、矢量图标、样式浮窗、滚动条、画布背景与 Windows 10/11 原生深色标题栏，同时保持 PDF 纸面纯白不偏色。
- **虚拟化流畅渲染、拖拽打开与批注工具**：
  - 支持快捷键 `Ctrl+O`、空状态引导卡片或**直接将 `.pdf` 文件拖入窗口**快速打开；连续垂直滚动，LRU 缓存 + ±1 页预渲染，支持以鼠标为中心的 `Ctrl + 滚轮` 缩放。
  - 默认模式支持逐字精确选中与复制文字；提供可拖动/调宽的内联输入法文本框、平滑贝塞尔圆珠笔/记号笔、逐字智能高光笔、对象级矢量橡皮擦与全局撤销/重做。

---

## ⌨️ 常用快捷键

| 快捷键 | 功能 |
| :--- | :--- |
| `Ctrl+O` | 打开本地 PDF 文件 |
| `Ctrl+B` | 显示 / 隐藏多页缩略图侧边栏 |
| `Ctrl+S` | 有未保存更改时立即保存（已保存时触发另存为） |
| `Ctrl+Shift+S` | 另存为新的 PDF 文件 |
| `V` / `Esc` | 选择 / 浏览 / 复制文字模式 |
| `T` | 可调宽文本框批注工具 |
| `P` / `H` / `E` | 画笔 / 智能高光笔 / 矢量橡皮擦 |
| `Delete` / `Backspace` | 删除当前选中的文本框（非输入状态） |
| `Ctrl+Z` / `Ctrl+Y` | 全局撤销 / 重做 |
| `Ctrl + 滚轮` | 以光标为中心的平滑缩放（支持 `Ctrl+-` / `Ctrl++` / `Ctrl+0`） |
| `空格 + 左键拖拽` / `中键拖拽` | 临时抓手平移动画布 |

---

## 🛠️ 源码运行与本地打包（开发者）

项目基于 **Python 3.10+**、**PySide6 (Qt6)** 与 **PyMuPDF (`pymupdf`)** 构建：

```powershell
cd pdf_annotator
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py sample_bilingual.pdf
```

### 一键构建 Windows 安装包与便携版
- **构建标准安装包 (`LitePDF_Setup_1.2.3.exe`)**：双击运行 `pdf_annotator\build_installer.bat`（自动调用 PyInstaller 打包 EXE，并使用 Inno Setup 6 生成安装程序）。
- **仅构建便携版 (`LitePDF.exe`)**：双击运行 `pdf_annotator\build_exe.bat`。

---

## 📁 仓库结构

```text
.
├── .github/workflows/build-windows.yml  # GitHub Actions 自动构建与 Release 发布工作流
├── AGENTS.md                            # 架构约束与开发者交接文档
├── DESIGN.md                            # 语义化设计系统规范（浅色 / 深色双主题）
├── LICENSE                              # MIT 开源许可证
├── README.md                            # 英文主文档
├── README_ZH.md                         # 简体中文文档（本文件）
└── pdf_annotator/
    ├── main.py                          # 应用入口、主窗口与多语言/主题设置弹窗
    ├── theme.py                         # 浅色/深色主题调色板、QSS 与 Windows DWM 标题栏适配
    ├── i18n.py                          # 11 种语言本地化字典与 QSettings 持久化
    ├── pdf_engine.py                    # 内存载入、HiDPI LRU 渲染缓存、字符级坐标索引
    ├── annotations.py                   # 72 DPI 批注数据结构、贝塞尔平滑与命中检测
    ├── canvas_view.py                   # 虚拟化滚动视口、内联 IME 文本框、画笔与高光渲染
    ├── thumbnail_sidebar.py             # 可调宽多列缩略图侧边栏与页面重排/旋转/删除
    ├── persistence.py                   # 原生 PDF /Annots 读写器与原子自动保存
    ├── commands.py                      # 全局撤销/重做栈（含橡皮擦批量删除命令）
    ├── toolbar.py                       # 单行工具栏、样式弹窗、实时主题与语言刷新
    ├── icons.py                         # 2x HiDPI 代码绘制矢量线框图标
    ├── assets/                          # 多分辨率应用图标 app_icon.ico / app_icon.png
    ├── installer/LitePDF_Setup.iss      # Inno Setup 6 安装包配置脚本
    ├── build_win.spec                   # PyInstaller Windows 打包配置
    ├── build_installer.bat              # Windows 安装包一键构建脚本
    ├── build_exe.bat                    # Windows 便携版 EXE 一键构建脚本
    ├── requirements.txt                 # PySide6>=6.6.0, PyMuPDF>=1.24.0
    └── sample_bilingual.pdf             # 中英双语测试示例 PDF
```

---

## 🤖 AI 辅助开发声明（Google Antigravity & Gemini）

本项目在 **Google Antigravity** 开发环境中借助 **Gemini** 模型辅助完成设计、实现、多语言本地化与文档整理：

- **开发透明性**：需求定义、架构约束审查、源码核验及本地实机测试均由人类维护者主导完成；Google Antigravity 与 Gemini 模型协助完成了代码生成、深浅色主题系统、11 国语言本地化及 CI 发布配置。
- **独立开源声明**：LitePDF 为独立开源社区项目，**与 Google 或 Google DeepMind 无任何隶属、赞助或官方背书关系**；“Google” 与 “Gemini” 均为 Google LLC 的商标。
- **纯本地离线运行**：LitePDF 完全在用户本地运行，**不发起任何 Gemini API 或云端网络请求**，无需配置 API Key，也不会上传或收集用户的 PDF 文档。

---

## 📄 开源协议与隐私说明

- **源码协议**：本项目源码基于 **[MIT License](LICENSE)** 开源，欢迎提交 Issue 与 Pull Request。
- **第三方运行库**：发布的二进制可执行文件打包了 [PySide6](https://doc.qt.io/qtforpython-6/)（LGPLv3 / GPLv3 / 商业授权）与 [PyMuPDF](https://pymupdf.readthedocs.io/)（AGPLv3 / 商业授权），使用及再分发请遵守对应上游协议。
- **隐私安全**：零遥测、零统计、零广告；语言与主题偏好仅保存于本机 `QSettings("LitePDF", "LitePDF")` 中。

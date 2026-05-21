import os

from PIL import Image

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QSplitter, QFileDialog,
    QMessageBox, QApplication,
)
from PySide6.QtCore import Qt, QThread, Signal, QObject
from PySide6.QtGui import QShortcut, QKeySequence, QAction

from poster_stitcher.ui.preview_panel import PreviewPanel
from poster_stitcher.ui.settings_panel import SettingsPanel
from poster_stitcher.ui.result_panel import ResultPanel
from poster_stitcher.core.stitcher import stitch
from poster_stitcher.core.image_loader import load


class StitchWorker(QObject):
    finished = Signal(object, object)
    progress = Signal(int)

    def __init__(self, image_paths: list, settings: dict):
        super().__init__()
        self.image_paths = image_paths
        self.settings = settings

    def run(self):
        try:
            images = []
            for i, path in enumerate(self.image_paths):
                img, meta = load(path)
                if img is None:
                    raise ValueError(
                        f"无法加载图片: {meta.get('filename', path)} - {meta.get('error', '未知错误')}"
                    )
                images.append(img)
                self.progress.emit(int((i + 1) / len(self.image_paths) * 50))

            result = stitch(images, self.settings)
            self.finished.emit(result, None)
        except Exception as e:
            self.finished.emit(None, str(e))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("迷你海报拼接器")
        self.setMinimumSize(800, 600)
        self.resize(1020, 750)

        self._setup_ui()
        self._setup_shortcuts()
        self._connect_signals()

        self._stitched_result = None
        self._worker_thread = None
        self._current_export_format = "PNG"

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(4, 4, 4, 4)
        main_layout.setSpacing(4)

        # Top: horizontal settings bar
        self.settings_panel = SettingsPanel()
        main_layout.addWidget(self.settings_panel)

        # Bottom: image list | result preview
        bottom_splitter = QSplitter(Qt.Horizontal)

        self.preview_panel = PreviewPanel()
        self.preview_panel.setMinimumWidth(180)
        self.preview_panel.setMaximumWidth(350)
        bottom_splitter.addWidget(self.preview_panel)

        self.result_panel = ResultPanel()
        bottom_splitter.addWidget(self.result_panel)

        bottom_splitter.setStretchFactor(0, 0)
        bottom_splitter.setStretchFactor(1, 1)
        bottom_splitter.setSizes([280, 500])

        main_layout.addWidget(bottom_splitter, 1)

        # Menu bar
        self._setup_menu()

    def _setup_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("文件")

        add_act = QAction("添加图片", self)
        add_act.setShortcut(QKeySequence("Ctrl+O"))
        add_act.triggered.connect(self.preview_panel.list_widget.add_images_dialog)
        file_menu.addAction(add_act)

        export_act = QAction("导出", self)
        export_act.setShortcut(QKeySequence("Ctrl+S"))
        export_act.triggered.connect(self._export_result)
        file_menu.addAction(export_act)

        file_menu.addSeparator()
        exit_act = QAction("退出", self)
        exit_act.triggered.connect(self.close)
        file_menu.addAction(exit_act)

        help_menu = menubar.addMenu("帮助")
        about_act = QAction("关于", self)
        about_act.triggered.connect(self._show_about)
        help_menu.addAction(about_act)

    def _setup_shortcuts(self):
        QShortcut(QKeySequence("Ctrl+O"), self, self.preview_panel.list_widget.add_images_dialog)
        QShortcut(QKeySequence("Ctrl+S"), self, self._export_result)
        QShortcut(QKeySequence("Delete"), self, self._delete_selected)

    def _connect_signals(self):
        self.settings_panel.preview_requested.connect(self._generate_preview)
        self.settings_panel.export_requested.connect(self._export_result)

    def _delete_selected(self):
        widget = self.preview_panel.list_widget
        for item in widget.selectedItems():
            row = widget.row(item)
            widget.takeItem(row)

    def _generate_preview(self):
        meta_list = self.preview_panel.get_valid_metadata()
        if not meta_list:
            QMessageBox.warning(self, "提示", "请先添加图片")
            return

        self._current_export_format = self.settings_panel.get_settings().get("output_format", "PNG")
        self.result_panel.show_progress(True)

        paths = [m["path"] for m in meta_list]
        settings = self.settings_panel.get_settings()

        self._worker_thread = QThread()
        self._worker = StitchWorker(paths, settings)
        self._worker.moveToThread(self._worker_thread)

        self._worker_thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_stitch_finished)
        self._worker.finished.connect(self._worker_thread.quit)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker_thread.finished.connect(self._worker_thread.deleteLater)

        self._worker_thread.start()

    def _on_stitch_finished(self, result, error):
        self.result_panel.show_progress(False)
        if error:
            self.result_panel.show_error(error)
        elif result:
            self._stitched_result = result
            self.result_panel.show_result(result)

    def _export_result(self):
        if self._stitched_result is None:
            self._generate_preview()
            if self._stitched_result is None:
                return

        settings = self.settings_panel.get_settings()
        fmt = settings.get("output_format", "PNG")

        meta_list = self.preview_panel.get_valid_metadata()
        base_name = "output"
        if meta_list:
            name = os.path.splitext(meta_list[0]["filename"])[0]
            base_name = f"{name}_stitched"

        ext_map = {"PNG": "png", "JPEG": "jpg", "WebP": "webp"}
        ext = ext_map.get(fmt, "png")
        default_name = f"{base_name}.{ext}"

        path, _ = QFileDialog.getSaveFileName(
            self,
            "导出图片",
            default_name,
            f"{fmt} 图片 (*.{ext})",
        )
        if not path:
            return

        try:
            quality = settings.get("quality", 100)
            save_kwargs = {}
            if fmt == "JPEG":
                save_kwargs["quality"] = quality
            elif fmt == "WebP":
                save_kwargs["quality"] = quality

            img_to_save = self._stitched_result
            if img_to_save.mode == "RGBA" and fmt == "JPEG":
                bg = Image.new("RGB", img_to_save.size, (255, 255, 255))
                bg.paste(img_to_save, mask=img_to_save.split()[3])
                img_to_save = bg

            img_to_save.save(path, format=fmt, **save_kwargs)
        except Exception as e:
            QMessageBox.critical(self, "导出失败", f"保存图片时出错：\n{e}")

    def _show_about(self):
        QMessageBox.about(
            self,
            "关于 迷你海报拼接器",
            "迷你海报拼接器 v1.0\n\n"
            "拖入多张图片 → 自动拼接成长图 → 一键导出\n\n"
            "技术栈: PySide6 + Pillow\n"
            "Python 3.13"
        )

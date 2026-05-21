import os

from PySide6.QtWidgets import (
    QListWidget, QListWidgetItem, QWidget, QVBoxLayout,
    QPushButton, QHBoxLayout, QMenu, QFileDialog, QLabel,
    QAbstractItemView, QSizePolicy, QMessageBox,
)
from PySide6.QtCore import Qt, Signal, QSize, QUrl
from PySide6.QtGui import QPixmap, QAction, QIcon, QDragEnterEvent, QDropEvent, QPainter, QColor, QFont

from poster_stitcher.core.image_loader import load, get_metadata, load_thumbnail
from poster_stitcher.utils.helpers import is_supported_image, format_file_size


class ImageItemWidget(QWidget):
    def __init__(self, metadata: dict, thumbnail: QPixmap = None):
        super().__init__()
        self.metadata = metadata
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)

        self.thumb_label = QLabel()
        self.thumb_label.setAlignment(Qt.AlignCenter)
        self.thumb_label.setFixedSize(120, 90)
        self.thumb_label.setStyleSheet("background-color: #f0f0f0; border-radius: 4px;")

        if thumbnail and not thumbnail.isNull():
            self.thumb_label.setPixmap(
                thumbnail.scaled(120, 90, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )

        self.info_label = QLabel()
        self.info_label.setAlignment(Qt.AlignCenter)
        self.info_label.setWordWrap(True)
        self.info_label.setStyleSheet("font-size: 11px; color: #333;")

        if metadata.get("error"):
            self.info_label.setText(f"{metadata['filename']}\n错误: {metadata['error']}")
            self.info_label.setStyleSheet("font-size: 11px; color: #c00;")
        else:
            size_str = format_file_size(metadata.get("file_size", 0))
            self.info_label.setText(
                f"{metadata['filename']}\n{metadata['width']}×{metadata['height']}  {size_str}"
            )

        layout.addWidget(self.thumb_label)
        layout.addWidget(self.info_label)

    def update_thumbnail(self, thumbnail: QPixmap):
        if thumbnail and not thumbnail.isNull():
            self.thumb_label.setPixmap(
                thumbnail.scaled(120, 90, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )


class ImageListWidget(QListWidget):
    images_changed = Signal(list)
    image_count_changed = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setIconSize(QSize(120, 90))
        self.setSpacing(2)
        self.setMinimumWidth(240)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
        self.model().rowsMoved.connect(self._on_order_changed)

    def _show_context_menu(self, pos):
        item = self.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        act_remove = QAction("移除", self)
        act_remove.triggered.connect(lambda: self._remove_selected())
        menu.addAction(act_remove)

        menu.addSeparator()
        act_up = QAction("上移", self)
        act_up.triggered.connect(lambda: self._move_selected(-1))
        menu.addAction(act_up)
        act_down = QAction("下移", self)
        act_down.triggered.connect(lambda: self._move_selected(1))
        menu.addAction(act_down)

        menu.addSeparator()
        act_top = QAction("置顶", self)
        act_top.triggered.connect(lambda: self._move_to_edge(True))
        menu.addAction(act_top)
        act_bottom = QAction("置底", self)
        act_bottom.triggered.connect(lambda: self._move_to_edge(False))
        menu.addAction(act_bottom)

        menu.addSeparator()
        act_clear = QAction("清空列表", self)
        act_clear.triggered.connect(self._clear_all)
        menu.addAction(act_clear)

        menu.exec(self.mapToGlobal(pos))

    def _remove_selected(self):
        for item in self.selectedItems():
            row = self.row(item)
            self.takeItem(row)
        self._emit_change()

    def _move_selected(self, direction: int):
        items = self.selectedItems()
        for item in items:
            row = self.row(item)
            new_row = row + direction
            if 0 <= new_row < self.count():
                self.takeItem(row)
                self.insertItem(new_row, item)
                self.setCurrentItem(item)
        self._emit_change()

    def _move_to_edge(self, top: bool):
        items = self.selectedItems()
        for item in items:
            row = self.row(item)
            self.takeItem(row)
            if top:
                self.insertItem(0, item)
            else:
                self.insertItem(self.count(), item)
            self.setCurrentItem(item)
        self._emit_change()

    def _clear_all(self):
        self.clear()
        self._emit_change()

    def _on_order_changed(self):
        self._emit_change()

    def _emit_change(self):
        meta_list = []
        for i in range(self.count()):
            item = self.item(i)
            widget = self.itemWidget(item)
            if widget and widget.metadata:
                meta_list.append(widget.metadata)
        self.images_changed.emit(meta_list)
        self.image_count_changed.emit(self.count())

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event: QDropEvent):
        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            paths = []
            for url in event.mimeData().urls():
                path = url.toLocalFile()
                if os.path.isfile(path):
                    paths.append(path)
                elif os.path.isdir(path):
                    for root, _, files in os.walk(path):
                        for f in files:
                            paths.append(os.path.join(root, f))
            self._add_images(paths)
        else:
            super().dropEvent(event)
            self._emit_change()

    def add_images_dialog(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "选择图片",
            "",
            "图片文件 (*.png *.jpg *.jpeg *.webp *.bmp *.tiff *.tif);;所有文件 (*.*)"
        )
        if paths:
            self._add_images(paths)

    def _add_images(self, paths: list[str]):
        valid_paths = [p for p in paths if is_supported_image(p)]
        for path in valid_paths:
            meta = get_metadata(path)
            item = QListWidgetItem(self)
            item.setSizeHint(QSize(130, 130))

            if meta.get("error"):
                widget = ImageItemWidget(meta)
                self.setItemWidget(item, widget)
            else:
                try:
                    thumb_img = load_thumbnail(path)
                    qimage = self._pil_to_qpixmap(thumb_img)
                    widget = ImageItemWidget(meta, qimage)
                except Exception:
                    widget = ImageItemWidget(meta)
                self.setItemWidget(item, widget)

        if valid_paths:
            self._emit_change()

    @staticmethod
    def _pil_to_qpixmap(pil_img):
        from PIL.ImageQt import ImageQt
        from PySide6.QtGui import QPixmap
        qimage = ImageQt(pil_img)
        return QPixmap.fromImage(qimage)

    def get_image_metadata_list(self) -> list[dict]:
        meta_list = []
        for i in range(self.count()):
            item = self.item(i)
            widget = self.itemWidget(item)
            if widget and widget.metadata and not widget.metadata.get("error"):
                meta_list.append(widget.metadata)
        return meta_list


class PreviewPanel(QWidget):
    images_changed = Signal(list)
    image_count_changed = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        header = QLabel("图片列表")
        header.setStyleSheet("font-size: 13px; font-weight: bold; padding: 4px; color: #333;")
        layout.addWidget(header)

        self.list_widget = ImageListWidget()
        self.list_widget.images_changed.connect(self.images_changed.emit)
        self.list_widget.image_count_changed.connect(self.image_count_changed.emit)
        layout.addWidget(self.list_widget, 1)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(4)

        add_btn = QPushButton("+ 添加图片")
        add_btn.setStyleSheet("""
            QPushButton {
                background-color: #4A90D9; color: white; border: none;
                padding: 6px 12px; border-radius: 4px; font-size: 13px;
            }
            QPushButton:hover { background-color: #357ABD; }
        """)
        add_btn.clicked.connect(self.list_widget.add_images_dialog)
        btn_layout.addWidget(add_btn)

        clear_btn = QPushButton("清空")
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #e0e0e0; color: #333; border: none;
                padding: 6px 12px; border-radius: 4px; font-size: 13px;
            }
            QPushButton:hover { background-color: #ccc; }
        """)
        clear_btn.clicked.connect(self.list_widget._clear_all)
        btn_layout.addWidget(clear_btn)

        layout.addLayout(btn_layout)

    def get_valid_metadata(self) -> list[dict]:
        return self.list_widget.get_image_metadata_list()

import os
import subprocess

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QScrollArea, QLabel, QProgressBar,
    QMessageBox, QSizePolicy, QDialog,
)
from PySide6.QtCore import Qt, Signal, QPoint, QSize
from PySide6.QtGui import QPixmap, QFont, QMouseEvent, QAction, QGuiApplication

from poster_stitcher.core.stitcher import generate_preview


class FullPreviewWindow(QDialog):
    """A separate window showing the full-size stitched image with drag-to-pan."""

    def __init__(self, pil_image, parent=None):
        super().__init__(parent)
        self._pil_image = pil_image
        self.setWindowTitle(f"完整预览 — {pil_image.width} × {pil_image.height} px")
        self.setMinimumSize(600, 400)

        # Clamp initial size to 90% of screen to avoid going off-screen
        screen = QGuiApplication.primaryScreen()
        screen_size = screen.availableSize() if screen else QSize(1440, 900)
        init_w = min(pil_image.width + 40, int(screen_size.width() * 0.9))
        init_h = min(pil_image.height + 40, int(screen_size.height() * 0.9))
        self.resize(init_w, init_h)

        from PIL.ImageQt import ImageQt

        qimage = ImageQt(pil_image)
        self._pixmap = QPixmap.fromImage(qimage)

        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(False)
        self._scroll_area.setAlignment(Qt.AlignCenter)
        self._scroll_area.setStyleSheet("QScrollArea { border: none; background-color: #555; }")

        self._image_label = QLabel()
        self._image_label.setPixmap(self._pixmap)
        self._image_label.setMouseTracking(True)
        self._scroll_area.setWidget(self._image_label)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._scroll_area)

        # Drag-to-pan state
        self._drag_start = None  # QPoint in global coords
        self._scroll_start = None  # QPoint of scroll bar values

        # Override the image label's mouse events for dragging
        self._image_label.mousePressEvent = self._on_press
        self._image_label.mouseMoveEvent = self._on_move
        self._image_label.mouseReleaseEvent = self._on_release

    def _on_press(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self._drag_start = event.globalPosition().toPoint()
            self._scroll_start = QPoint(
                self._scroll_area.horizontalScrollBar().value(),
                self._scroll_area.verticalScrollBar().value(),
            )
            self.setCursor(Qt.ClosedHandCursor)

    def _on_move(self, event: QMouseEvent):
        if self._drag_start is None:
            return
        delta = event.globalPosition().toPoint() - self._drag_start
        self._scroll_area.horizontalScrollBar().setValue(
            self._scroll_start.x() - delta.x()
        )
        self._scroll_area.verticalScrollBar().setValue(
            self._scroll_start.y() - delta.y()
        )

    def _on_release(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton and self._drag_start is not None:
            self._drag_start = None
            self._scroll_start = None
            self.setCursor(Qt.ArrowCursor)


class ResultPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._result_image = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        header = QLabel("拼接结果")
        header.setStyleSheet("font-size: 13px; font-weight: bold; padding: 4px; color: #333;")
        layout.addWidget(header)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setAlignment(Qt.AlignCenter)
        self.scroll_area.setStyleSheet("""
            QScrollArea { border: 1px solid #ddd; background-color: #fafafa; }
        """)

        self.preview_label = QLabel("添加图片并点击「拼接预览」")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setStyleSheet("font-size: 14px; color: #999; padding: 40px;")
        self.preview_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.scroll_area.setWidget(self.preview_label)
        layout.addWidget(self.scroll_area, 1)

        # Status bar
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("font-size: 12px; color: #333; padding: 2px 4px;")
        layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # indeterminate
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: none; background-color: #e0e0e0; border-radius: 3px;
            }
            QProgressBar::chunk {
                background-color: #4A90D9; border-radius: 3px;
            }
        """)
        layout.addWidget(self.progress_bar)

    def show_result(self, pil_image):
        self._result_image = pil_image
        preview = generate_preview(pil_image, (780, 600))

        from PIL.ImageQt import ImageQt
        qimage = ImageQt(preview)
        pixmap = QPixmap.fromImage(qimage)

        self.preview_label.setPixmap(pixmap)
        self.preview_label.setStyleSheet(
            "padding: 0px; background-color: transparent;"
        )
        self.preview_label.setCursor(Qt.PointingHandCursor)
        self.preview_label.installEventFilter(self)

        w, h = pil_image.size
        self.status_label.setText(
            f"拼接完成：{w} × {h} px  |  双击预览查看原尺寸  |  点击「导出」保存图片"
        )

    def show_empty(self, message: str = None):
        self._result_image = None
        self.preview_label.setText(message or "添加图片并点击「拼接预览」")
        self.preview_label.setPixmap(QPixmap())
        self.preview_label.setStyleSheet("font-size: 14px; color: #999; padding: 40px;")
        self.status_label.setText("就绪")

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if obj is self.preview_label and event.type() == QEvent.MouseButtonDblClick:
            self._open_full_preview()
            return True
        return super().eventFilter(obj, event)

    def _open_full_preview(self):
        if self._result_image is None:
            return
        window = FullPreviewWindow(self._result_image, self)
        window.exec()

    def show_error(self, message: str):
        self._result_image = None
        self.preview_label.setText(f"拼接失败\n{message}")
        self.preview_label.setPixmap(QPixmap())
        self.preview_label.setStyleSheet(
            "font-size: 14px; color: #c00; padding: 40px;"
        )
        self.status_label.setText(f"错误：{message}")

    def show_progress(self, visible: bool):
        self.progress_bar.setVisible(visible)
        if visible:
            self.status_label.setText("正在拼接图片...")
        else:
            self.status_label.setText("就绪")

    def get_result(self):
        return self._result_image

    def show_export_success(self, path: str):
        msg = QMessageBox(self)
        msg.setWindowTitle("导出成功")
        msg.setText(f"图片已保存到：\n{path}")
        msg.setIcon(QMessageBox.Information)

        open_btn = msg.addButton("打开文件位置", QMessageBox.ActionRole)
        copy_btn = msg.addButton("复制路径", QMessageBox.ActionRole)
        ok_btn = msg.addButton("确定", QMessageBox.AcceptRole)

        msg.exec()

        if msg.clickedButton() == open_btn:
            self._open_file_location(path)
        elif msg.clickedButton() == copy_btn:
            self._copy_to_clipboard(path)

    @staticmethod
    def _open_file_location(path: str):
        abs_path = os.path.abspath(path)
        try:
            subprocess.Popen(f'explorer /select,"{abs_path}"')
        except Exception:
            pass

    @staticmethod
    def _copy_to_clipboard(path: str):
        from PySide6.QtGui import QClipboard
        from PySide6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(os.path.abspath(path))

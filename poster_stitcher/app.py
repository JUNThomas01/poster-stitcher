import sys
import os
import platform

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt

from poster_stitcher.ui.main_window import MainWindow


def _load_styles(app: QApplication):
    qss_path = os.path.join(os.path.dirname(__file__), "resources", "styles.qss")
    if os.path.isfile(qss_path):
        with open(qss_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())


def run_app():
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("迷你海报拼接器")
    app.setOrganizationName("PosterStitcher")

    # Set font for better Chinese display
    font_name = "PingFang SC" if platform.system() == "Darwin" else "Microsoft YaHei"
    font = QFont(font_name, 10)
    font.setStyleStrategy(QFont.PreferAntialias)
    app.setFont(font)

    _load_styles(app)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())

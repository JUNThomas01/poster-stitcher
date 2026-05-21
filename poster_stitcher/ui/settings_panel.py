import platform

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QComboBox, QSpinBox,
    QDoubleSpinBox, QPushButton, QLabel, QSlider,
)
from PySide6.QtCore import Signal, Qt


_MOD_KEY = "⌘" if platform.system() == "Darwin" else "Ctrl"


class SettingsPanel(QWidget):
    settings_changed = Signal(dict)
    preview_requested = Signal()
    export_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(56)
        self._setup_ui()
        self._connect_signals()
        self._update_visibility()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(4)

        # Direction
        layout.addWidget(QLabel("拼接方向:"))
        self.dir_combo = QComboBox()
        self.dir_combo.addItem("垂直", "vertical")
        self.dir_combo.addItem("水平", "horizontal")
        self.dir_combo.setFixedWidth(80)
        layout.addWidget(self.dir_combo)

        # Separator
        layout.addWidget(_vsep())

        # Alignment
        layout.addWidget(QLabel("对齐方式:"))
        self.align_combo = QComboBox()
        self.align_combo.addItem("统一宽度", "uniform_width")
        self.align_combo.addItem("统一缩放", "uniform_scale")
        self.align_combo.addItem("原尺寸", "original_size")
        self.align_combo.setFixedWidth(90)
        layout.addWidget(self.align_combo)

        # Target width
        self.width_label = QLabel("目标宽度:")
        self.width_spin = QSpinBox()
        self.width_spin.setRange(0, 99999)
        self.width_spin.setValue(0)
        self.width_spin.setSuffix(" px")
        self.width_spin.setSpecialValueText("自动")
        self.width_spin.setFixedWidth(80)
        layout.addWidget(self.width_label)
        layout.addWidget(self.width_spin)

        # Scale factor
        self.scale_label = QLabel("缩放倍数:")
        self.scale_spin = QDoubleSpinBox()
        self.scale_spin.setRange(0.1, 5.0)
        self.scale_spin.setSingleStep(0.1)
        self.scale_spin.setValue(1.0)
        self.scale_spin.setFixedWidth(65)
        layout.addWidget(self.scale_label)
        layout.addWidget(self.scale_spin)

        # Separator
        layout.addWidget(_vsep())

        # Output format
        layout.addWidget(QLabel("输出格式:"))
        self.fmt_combo = QComboBox()
        self.fmt_combo.addItem("PNG", "PNG")
        self.fmt_combo.addItem("JPEG", "JPEG")
        self.fmt_combo.addItem("WebP", "WebP")
        self.fmt_combo.setFixedWidth(80)
        layout.addWidget(self.fmt_combo)

        # Quality
        layout.addWidget(QLabel("质量:"))
        self.quality_slider = QSlider(Qt.Horizontal)
        self.quality_slider.setRange(1, 100)
        self.quality_slider.setValue(100)
        self.quality_slider.setFixedWidth(80)
        self.quality_slider.setFixedHeight(16)
        self.quality_slider.setStyleSheet("""
            QSlider::groove:horizontal { height: 3px; }
            QSlider::handle:horizontal { width: 10px; height: 10px; margin: -4px 0; }
            QSlider::sub-page:horizontal { background: #4A90D9; border-radius: 1px; }
        """)
        self.quality_label = QLabel("100%")
        self.quality_label.setFixedWidth(28)
        self.quality_slider.valueChanged.connect(self._on_quality_changed)
        self.quality_slider.valueChanged.connect(self._emit_settings)
        layout.addWidget(self.quality_slider)
        layout.addWidget(self.quality_label)

        # Spacer
        layout.addStretch(1)

        # Preview button
        preview_btn = QPushButton("拼接预览")
        preview_btn.setStyleSheet("""
            QPushButton {
                background-color: #4A90D9; color: white; border: none;
                padding: 4px 12px; border-radius: 3px; font-size: 12px; font-weight: bold;
            }
            QPushButton:hover { background-color: #357ABD; }
        """)
        preview_btn.clicked.connect(self.preview_requested.emit)
        layout.addWidget(preview_btn)

        # Export button
        export_btn = QPushButton(f"导出 ({_MOD_KEY}+S)")
        export_btn.setStyleSheet("""
            QPushButton {
                background-color: #5cb85c; color: white; border: none;
                padding: 4px 12px; border-radius: 3px; font-size: 12px; font-weight: bold;
            }
            QPushButton:hover { background-color: #4cae4c; }
        """)
        export_btn.clicked.connect(self.export_requested.emit)
        layout.addWidget(export_btn)

    def _connect_signals(self):
        self.dir_combo.currentIndexChanged.connect(self._update_label)
        self.dir_combo.currentIndexChanged.connect(self._emit_settings)
        self.align_combo.currentIndexChanged.connect(self._update_visibility)
        self.align_combo.currentIndexChanged.connect(self._emit_settings)
        self.width_spin.valueChanged.connect(self._emit_settings)
        self.scale_spin.valueChanged.connect(self._emit_settings)
        self.fmt_combo.currentIndexChanged.connect(self._emit_settings)

    def _update_label(self):
        is_h = self.dir_combo.currentData() == "horizontal"
        self.width_label.setText("目标高度:" if is_h else "目标宽度:")

    def _update_visibility(self):
        align = self.align_combo.currentData()
        show_width = align == "uniform_width"
        show_scale = align == "uniform_scale"
        self.width_label.setVisible(show_width)
        self.width_spin.setVisible(show_width)
        self.scale_label.setVisible(show_scale)
        self.scale_spin.setVisible(show_scale)
        if show_width:
            self._update_label()

    def _emit_settings(self):
        self.settings_changed.emit(self.get_settings())

    def _on_quality_changed(self, value: int):
        self.quality_label.setText(f"{value}%")

    def get_settings(self) -> dict:
        return {
            "direction": self.dir_combo.currentData(),
            "alignment": self.align_combo.currentData(),
            "target_width": self.width_spin.value(),
            "scale_factor": self.scale_spin.value(),
            "gap": 0,
            "padding": 0,
            "bg_color": "#FFFFFF",
            "output_format": self.fmt_combo.currentData(),
            "quality": self.quality_slider.value(),
        }


def _vsep() -> QWidget:
    sep = QWidget()
    sep.setFixedWidth(1)
    sep.setStyleSheet("background-color: #ddd;")
    return sep

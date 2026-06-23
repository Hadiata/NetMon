from PySide6.QtWidgets import (QDialog, QFormLayout, QSpinBox,
                               QDialogButtonBox, QVBoxLayout)
from src.config.settings import Settings

class SettingsDialog(QDialog):
    def __init__(self, settings: Settings):
        super().__init__()
        self.settings = settings
        self.setWindowTitle("Settings")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.latency_warn = QSpinBox()
        self.latency_warn.setRange(0, 1000)
        self.latency_warn.setValue(settings.thresholds.get("latency_warning", 100))
        self.latency_crit = QSpinBox()
        self.latency_crit.setRange(0, 5000)
        self.latency_crit.setValue(settings.thresholds.get("latency_critical", 300))
        form.addRow("Latency Warning (ms)", self.latency_warn)
        form.addRow("Latency Critical (ms)", self.latency_crit)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.save_settings)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def save_settings(self):
        self.settings.update_threshold("latency_warning", self.latency_warn.value())
        self.settings.update_threshold("latency_critical", self.latency_crit.value())
        self.accept()
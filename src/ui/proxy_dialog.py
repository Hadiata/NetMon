from PySide6.QtWidgets import (QDialog, QFormLayout, QCheckBox, QLineEdit,
                               QSpinBox, QDialogButtonBox)
from PySide6.QtCore import QSettings

class ProxyDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Proxy Settings")
        self.settings = QSettings("NetMon", "Proxy")
        self.setup_ui()
        self.load_settings()

    def setup_ui(self):
        layout = QFormLayout(self)

        self.enable_check = QCheckBox("Enable HTTP Proxy")
        self.host_edit = QLineEdit()
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(8080)
        self.username_edit = QLineEdit()
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.Password)

        layout.addRow(self.enable_check)
        layout.addRow("Host:", self.host_edit)
        layout.addRow("Port:", self.port_spin)
        layout.addRow("Username:", self.username_edit)
        layout.addRow("Password:", self.password_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.save_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def load_settings(self):
        self.enable_check.setChecked(self.settings.value("enabled", False, type=bool))
        self.host_edit.setText(self.settings.value("host", ""))
        self.port_spin.setValue(int(self.settings.value("port", 8080)))
        self.username_edit.setText(self.settings.value("username", ""))
        self.password_edit.setText(self.settings.value("password", ""))

    def save_and_accept(self):
        self.settings.setValue("enabled", self.enable_check.isChecked())
        self.settings.setValue("host", self.host_edit.text())
        self.settings.setValue("port", self.port_spin.value())
        self.settings.setValue("username", self.username_edit.text())
        self.settings.setValue("password", self.password_edit.text())
        self.accept()
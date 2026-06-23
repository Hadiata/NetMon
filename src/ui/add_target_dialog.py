from PySide6.QtWidgets import (QDialog, QFormLayout, QLineEdit, QComboBox,
                               QSpinBox, QDialogButtonBox)

class AddTargetDialog(QDialog):
    def __init__(self, parent=None, edit_mode=False):
        super().__init__(parent)
        self.edit_mode = edit_mode
        self.setWindowTitle("Edit Target" if edit_mode else "Add Target")
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout(self)

        self.hostname_edit = QLineEdit()
        self.address_edit = QLineEdit()
        self.protocol_combo = QComboBox()
        self.protocol_combo.addItems(["ICMP", "TCP"])
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(80)

        layout.addRow("Hostname:", self.hostname_edit)
        layout.addRow("Address (IP/Domain):", self.address_edit)
        layout.addRow("Protocol:", self.protocol_combo)
        layout.addRow("Port (TCP only):", self.port_spin)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def set_values(self, hostname, address, protocol, port):
        self.hostname_edit.setText(hostname)
        self.address_edit.setText(address)
        self.protocol_combo.setCurrentText(protocol)
        self.port_spin.setValue(port)

    def get_values(self):
        hostname = self.hostname_edit.text().strip()
        address = self.address_edit.text().strip()
        protocol = self.protocol_combo.currentText()
        port = self.port_spin.value()
        return hostname, address, protocol, port
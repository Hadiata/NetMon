def apply_theme(widget, dark=True):
    if dark:
        widget.setStyleSheet("""
            QMainWindow { background-color: #2d2d2d; color: #ffffff; }
            QDockWidget { background-color: #3c3c3c; }
            QLabel { color: #ffffff; }
            QTableWidget { background-color: #252525; color: #ffffff; gridline-color: #555; }
            QHeaderView::section { background-color: #444; }
        """)
    else:
        widget.setStyleSheet("")
import sys, os
from pathlib import Path

class Settings:
    def __init__(self):
        self._data = {}
        # When bundled, the config file is in a temporary location; PyInstaller sets sys._MEIPASS
        if getattr(sys, 'frozen', False):
            self.config_path = os.path.join(sys._MEIPASS, 'config', 'default_config.yaml')
        else:
            self.config_path = os.path.join(Path.home(), ".netmon_config.yaml")
        self.load_defaults()
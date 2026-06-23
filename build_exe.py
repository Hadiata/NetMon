import PyInstaller.__main__

PyInstaller.__main__.run([
    'src/main.py',
    '--name=NetMon',
    '--onefile',
    '--windowed',
    '--add-data=src/config/default_config.yaml:config',
    '--icon=netmon_icon.ico',
    '--hidden-import=loguru',
    '--version-file=version_info.txt',
    '--clean'
])
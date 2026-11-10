# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all, collect_data_files

# Collect all streamlit files (static assets, vendor, etc.)
st_datas, st_binaries, st_hidden = collect_all('streamlit')
al_datas, al_binaries, al_hidden = collect_all('altair')
pa_datas, pa_binaries, pa_hidden = collect_all('pyarrow')

app_files = [
    ('app.py', '.'),
    ('cards.py', '.'),
    ('game_engine.py', '.'),
    ('strategy.py', '.'),
    ('simulator.py', '.'),
    ('betting_systems.py', '.'),
]

all_datas    = app_files + st_datas + al_datas + pa_datas
all_binaries = st_binaries + al_binaries + pa_binaries
all_hidden   = st_hidden + al_hidden + pa_hidden + [
    'pandas',
    'pandas._libs.tslibs.np_datetime',
    'pandas._libs.tslibs.nattype',
    'plotly',
    'plotly.graph_objects',
    'pkg_resources.extern',
    'streamlit.web.cli',
    'streamlit.runtime.scriptrunner.magic_funcs',
]

a = Analysis(
    ['launcher.py'],
    pathex=['.'],
    binaries=all_binaries,
    datas=all_datas,
    hiddenimports=all_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'scipy', 'IPython'],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='blackjack',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='blackjack',
)

app = BUNDLE(
    coll,
    name='黑傑克模擬器.app',
    icon=None,
    bundle_identifier='com.user.blackjack-simulator',
    info_plist={
        'CFBundleName': '黑傑克模擬器',
        'CFBundleDisplayName': '黑傑克模擬器',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0',
        'NSHighResolutionCapable': True,
        'LSUIElement': False,
    },
)

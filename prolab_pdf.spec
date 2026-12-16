# PyInstaller spec - PROLAB PDF
block_cipher = None
a = Analysis(['prolab_pdf.py'], pathex=[], binaries=[],
             datas=[('tessdata', 'tessdata'), ('fonts', 'fonts'), ('prolab_pdf.ico', '.'), ('prolab_pdf.png', '.'), ('prolab_logo.png', '.'), ('prolab_pdf_doc.ico', '.')],
             hiddenimports=[], excludes=['tkinter', 'numpy', 'pandas', 'lxml', 'PIL', 'matplotlib', 'scipy', 'IPython', 'fontTools', 'PySide6.QtWebEngineCore', 'PySide6.QtQml',
                                         'PySide6.QtQuick', 'PySide6.Qt3DCore', 'PySide6.QtMultimedia'],
             cipher=block_cipher)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='ProlabPDF', console=False,
          icon='prolab_pdf.ico', upx=False)
coll = COLLECT(exe, a.binaries, a.zipfiles, a.datas, name='ProlabPDF', upx=False)

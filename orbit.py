"""Orbit desktop window. Bind orbit.py --toggle to a global desktop shortcut."""
import os
import sys
from pathlib import Path
from PySide6.QtCore import Qt, QUrl, QStandardPaths, QLockFile, QTimer
from PySide6.QtWidgets import QApplication, QFileDialog
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineSettings

app=QApplication(sys.argv)
app.setApplicationName('Orbit')
directory=Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
directory.mkdir(parents=True,exist_ok=True)
lock=QLockFile(str(directory/'orbit.lock'))
address='orbit-desk-'+str(os.getuid() if hasattr(os,'getuid') else os.environ.get('USERNAME','user'))
if not lock.tryLock(50):
    client=QLocalSocket()
    client.connectToServer(address)
    if not client.waitForConnected(1500):
        sys.exit('Orbit is already starting.')
    client.write(b'toggle' if '--toggle' in sys.argv else b'show')
    client.waitForBytesWritten(1000)
    sys.exit(0)
server=QLocalServer()
server.setSocketOptions(QLocalServer.UserAccessOption)
QLocalServer.removeServer(address)
if not server.listen(address):
    sys.exit(server.errorString())
view=QWebEngineView()
controls=Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint | Qt.WindowSystemMenuHint
view.setWindowFlags(Qt.Window | Qt.WindowTitleHint | controls)
view.setWindowTitle('Orbit')
view.resize(450,min(790,app.primaryScreen().availableGeometry().height()-60))
view.setMinimumSize(340,420)
settings=view.settings()
settings.setAttribute(QWebEngineSettings.LocalStorageEnabled,True)
settings.setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls,True)
settings.setAttribute(QWebEngineSettings.LocalContentCanAccessFileUrls,False)

def receive():
    socket=server.nextPendingConnection()
    if socket.bytesAvailable() or socket.waitForReadyRead(500):
        if bytes(socket.readAll())==b'toggle' and view.isVisible() and not view.isMinimized():
            view.hide()
        else:
            view.showNormal()
            view.raise_()
            view.activateWindow()
    socket.deleteLater()

def pin(url):
    if url.fragment()!='togglePin':
        return
    pinned=not bool(view.windowFlags() & Qt.WindowStaysOnTopHint)
    view.setWindowFlag(Qt.WindowStaysOnTopHint,pinned)
    view.show()
    view.page().runJavaScript("history.replaceState(null,'','#desktop');document.getElementById('pin').setAttribute('aria-pressed','"+str(pinned).lower()+"')")

def download(item):
    target,_=QFileDialog.getSaveFileName(view,'Export',item.downloadFileName())
    if target:
        item.setDownloadDirectory(str(Path(target).parent))
        item.setDownloadFileName(Path(target).name)
        item.accept()

server.newConnection.connect(receive)
view.urlChanged.connect(pin)
view.page().profile().downloadRequested.connect(download)
url=QUrl.fromLocalFile(str(Path(__file__).resolve().with_name('index.html')))
url.setFragment('desktop')
view.load(url)
view.show()
if '--smoke' in sys.argv:
    def check(ok):
        def result(value):
            print('Desktop check',value,view.size(),flush=True)
            app.exit(0 if ok and value and (view.windowFlags() & controls)==controls and view.windowFlags() & Qt.WindowStaysOnTopHint else 1)
        view.page().runJavaScript("document.getElementById('pin').click()")
        QTimer.singleShot(700,lambda:view.page().runJavaScript("document.getElementById('pin').getAttribute('aria-pressed')==='true' && !!document.getElementById('weekday').textContent",result))
    view.loadFinished.connect(check)
    QTimer.singleShot(12000,lambda:app.exit(2))
sys.exit(app.exec())

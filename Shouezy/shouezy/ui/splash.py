"""10-second Loading / Splash screen supporting motion-graphics video."""
from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import QLabel, QProgressBar, QVBoxLayout, QWidget

from .. import services


class SplashWindow(QWidget):
    finished = Signal()

    def __init__(self, duration_ms=5_000):
        super().__init__()
        self.duration_ms = duration_ms
        self.elapsed_ms = 0
        self._done = False
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.SplashScreen | Qt.WindowStaysOnTopHint)
        self.setFixedSize(860, 520)
        self.setStyleSheet("background:#0E0E12;border-radius:16px;")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self.player = None
        self.audio = None
        video_path = services.get_splash_video_path()
        if video_path:
            vw = QVideoWidget()
            vw.setAspectRatioMode(Qt.KeepAspectRatioByExpanding)
            lay.addWidget(vw, 1)
            self.audio = QAudioOutput()
            self.audio.setVolume(1.0)
            self.player = QMediaPlayer(self)
            self.player.setAudioOutput(self.audio)
            self.player.setVideoOutput(vw)
            self.player.setLoops(QMediaPlayer.Infinite)
            self.player.setSource(QUrl.fromLocalFile(video_path))
            self.player.play()
        else:
            box = QWidget()
            v = QVBoxLayout(box)
            v.setAlignment(Qt.AlignCenter)
            v.setSpacing(14)
            logo = QLabel()
            logo.setAlignment(Qt.AlignCenter)
            lpath = services.get_logo_path()
            if lpath:
                logo.setPixmap(QPixmap(lpath).scaled(280, 140, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                logo.setText("Shouezy 👠")
                logo.setStyleSheet("color:#FF2E63;font-size:44px;font-weight:bold;")
            sub = QLabel("جاري تجهيز النظام...")
            sub.setAlignment(Qt.AlignCenter)
            sub.setStyleSheet("color:#C9CBD6;font-size:16px;")
            v.addWidget(logo)
            v.addWidget(sub)
            lay.addWidget(box, 1)

        self.bar = QProgressBar()
        self.bar.setRange(0, duration_ms)
        self.bar.setValue(0)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        self.bar.setStyleSheet(
            "QProgressBar{background:#1E1E27;border:none;border-radius:3px;}"
            "QProgressBar::chunk{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #FF2E63,stop:1 #FF6B9D);border-radius:3px;}"
        )
        lay.addWidget(self.bar)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(50)

    def _tick(self):
        self.elapsed_ms += 50
        self.bar.setValue(min(self.duration_ms, self.elapsed_ms))
        if self.elapsed_ms >= self.duration_ms and not self._done:
            self._done = True
            self._timer.stop()
            if self.player:
                self.player.stop()
            self.close()
            self.finished.emit()

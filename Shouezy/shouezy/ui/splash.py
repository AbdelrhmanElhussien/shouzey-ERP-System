"""5-second Loading / Splash screen supporting motion-graphics video."""
from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import QLabel, QProgressBar, QVBoxLayout, QWidget

from .. import services
from . import theme as T
from .widgets import circular_logo_pixmap


class SplashWindow(QWidget):
    finished = Signal()

    def __init__(self, duration_ms=5_000):
        super().__init__()
        self.duration_ms = duration_ms
        self.elapsed_ms = 0
        self._done = False
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.SplashScreen | Qt.WindowStaysOnTopHint)
        self.setFixedSize(860, 520)
        self.setStyleSheet(
            f"background:{T.BG_CARD};border:1px solid {T.BORDER};border-radius:{T.RADIUS_XL}px;"
        )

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
            box.setStyleSheet(
                f"background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {T.BG_MAIN},stop:1 {T.BG_SECONDARY});"
                f"border:none;border-top-left-radius:{T.RADIUS_XL}px;border-top-right-radius:{T.RADIUS_XL}px;"
            )
            v = QVBoxLayout(box)
            v.setAlignment(Qt.AlignCenter)
            v.setSpacing(14)
            logo = QLabel()
            logo.setAlignment(Qt.AlignCenter)
            logo.setStyleSheet("border:none;background:transparent;")
            lpath = services.get_logo_path()
            if lpath:
                logo.setPixmap(circular_logo_pixmap(lpath, 150))
            else:
                badge = QLabel()
                badge.setFixedSize(88, 88)
                badge.setAlignment(Qt.AlignCenter)
                badge.setStyleSheet("border:none;background:transparent;")
                badge.setPixmap(circular_logo_pixmap(None, 88))
                v.addWidget(badge, 0, Qt.AlignCenter)
                logo.setText("Shouezy ERP")
                logo.setStyleSheet(
                    f"color:{T.TEXT_PRIMARY};font-size:38px;font-weight:bold;border:none;background:transparent;"
                )
            sub = QLabel("نظام إدارة المبيعات والمخزون الذكي — جاري تجهيز النظام...")
            sub.setAlignment(Qt.AlignCenter)
            sub.setStyleSheet(
                f"color:{T.TEXT_SECONDARY};font-size:15px;font-weight:500;border:none;background:transparent;"
            )
            v.addWidget(logo)
            v.addWidget(sub)
            cp = QLabel("© 2026👨🏾‍💻DOKAN BARMAGA")
            cp.setAlignment(Qt.AlignCenter)
            cp.setStyleSheet(f"color:{T.TEXT_MUTED};font-size:12px;margin-top:8px;border:none;background:transparent;")
            v.addWidget(cp)
            lay.addWidget(box, 1)

        self.bar = QProgressBar()
        self.bar.setRange(0, duration_ms)
        self.bar.setValue(0)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        self.bar.setStyleSheet(
            f"QProgressBar{{background:{T.BG_SECONDARY};border:none;border-radius:3px;}}"
            f"QProgressBar::chunk{{background:{T.GRAD_PRIMARY};border-radius:3px;}}"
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

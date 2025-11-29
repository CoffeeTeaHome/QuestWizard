from PyQt6.QtWidgets import QWidget, QVBoxLayout, QProgressBar, QListWidget, QLabel
from core.database import Database
from core.gamification import Gamification

class GamificationPanel(QWidget):
    def __init__(self, db: Database, gamification: Gamification) -> None:
        super().__init__()
        self.db = db
        self.gamification = gamification
        self.level_label = QLabel()
        self.progress = QProgressBar()
        self.achievements = QListWidget()
        layout = QVBoxLayout()
        layout.addWidget(self.level_label)
        layout.addWidget(self.progress)
        layout.addWidget(QLabel("Достижения"))
        layout.addWidget(self.achievements)
        self.setLayout(layout)
        self._refresh()
        self.gamification.changed.connect(self._refresh)

    def _refresh(self) -> None:
        xp = self.db.get_xp()
        level, base, next_required = self.gamification.level_info(xp)
        self.level_label.setText(f"Уровень: {level} | XP: {xp}")
        self.progress.setMinimum(base)
        self.progress.setMaximum(next_required)
        self.progress.setValue(xp)
        self.achievements.clear()
        for a in self.db.list_achievements():
            self.achievements.addItem(a["title"])
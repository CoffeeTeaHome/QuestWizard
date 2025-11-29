from typing import Tuple
from PyQt6.QtCore import QObject, pyqtSignal
from core.database import Database


class Gamification(QObject):
    changed = pyqtSignal()

    def __init__(self, db: Database) -> None:
        super().__init__()
        self.db = db
        self.levels = {
            "Ученик": 0,
            "Мастер пергаментов": 50,
            "Архимаг документов": 100
        }

    def level_info(self, xp: int) -> Tuple[str, int, int]:
        names = list(self.levels.keys())
        thresholds = list(self.levels.values())
        idx = 0
        for i, t in enumerate(thresholds):
            if xp >= t:
                idx = i
        level = names[idx]
        base = thresholds[idx]
        next_required = thresholds[min(idx + 1, len(thresholds) - 1)]
        next_required = max(next_required, base + 1)
        return level, base, next_required

    def add_xp(self, action: str) -> None:
        delta = 0
        if action == "create_quest":
            delta = 3
        elif action in ("export_pdf", "export_docx"):
            delta = 2
        elif action == "save_map":
            delta = 5
        elif action == "generate_batch":
            delta = 20

        xp = self.db.get_xp() + delta
        self.db.set_xp(xp)
        self._check_achievements(xp, action)
        self.changed.emit()

    def _check_achievements(self, xp: int, action: str) -> None:
        if xp >= 50 and not self.db.has_achievement("Достигнут уровень 'Мастер пергаментов'"):
            self.db.add_achievement("Достигнут уровень 'Мастер пергаментов'")
        if xp >= 100 and not self.db.has_achievement("Достигнут уровень 'Архимаг документов'"):
            self.db.add_achievement("Достигнут уровень 'Архимаг документов'")
        if action == "create_quest" and xp >= 3 and not self.db.has_achievement("Первый квест"):
            self.db.add_achievement("Первый квест")
        if action == "generate_batch" and not self.db.has_achievement("Сотня квестов"):
            self.db.add_achievement("Сотня квестов")
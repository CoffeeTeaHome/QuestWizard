from typing import Optional
from PyQt6.QtWidgets import QWidget, QFormLayout, QLineEdit, QComboBox, QSpinBox, QTextEdit, QDateTimeEdit, QPushButton, QLabel, QVBoxLayout, QMessageBox
from PyQt6.QtCore import Qt, QDateTime, QTimer
from PyQt6.QtGui import QShortcut, QKeySequence
from core.database import Database
from core.gamification import Gamification

class QuestWizard(QWidget):
    def __init__(self, db: Database, gamification: Gamification) -> None:
        super().__init__()
        self.db = db
        self.gamification = gamification
        self.title = QLineEdit()
        self.difficulty = QComboBox()
        self.reward = QSpinBox()
        self.description = QTextEdit()
        self.deadline = QDateTimeEdit()
        self.counter = QLabel()
        self.create_btn = QPushButton("Создать квест")
        self.template_selector = QComboBox()
        self._setup_ui()
        self._connect_signals()
        self._autosave_timer = QTimer(self)
        self._autosave_timer.setInterval(400)
        self._autosave_timer.timeout.connect(self._autosave)
        self._dirty = False

    def _setup_ui(self) -> None:
        self.title.setMaxLength(50)
        self.difficulty.addItems(["Легкий", "Средний", "Сложный", "Эпический"])
        self.reward.setRange(10, 10000)
        self.deadline.setDisplayFormat("yyyy-MM-dd HH:mm")
        self.deadline.setDateTime(QDateTime.currentDateTime())
        self.counter.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.template_selector.addItems(["royal_decree.html", "guild_contract.html", "ancient_scroll.html"])
        form = QFormLayout()
        form.addRow("Название", self.title)
        form.addRow("Сложность", self.difficulty)
        form.addRow("Награда (золото)", self.reward)
        form.addRow("Описание", self.description)
        form.addRow("", self.counter)
        form.addRow("Дедлайн", self.deadline)
        form.addRow("Шаблон", self.template_selector)
        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addWidget(self.create_btn)
        self.setLayout(layout)
        QShortcut(QKeySequence("Ctrl+Enter"), self, self._create_quest)

    def _connect_signals(self) -> None:
        self.title.textChanged.connect(self._mark_dirty)
        self.difficulty.currentTextChanged.connect(self._mark_dirty)
        self.reward.valueChanged.connect(self._mark_dirty)
        self.description.textChanged.connect(self._on_description_changed)
        self.deadline.dateTimeChanged.connect(self._mark_dirty)
        self.create_btn.clicked.connect(self._create_quest)

    def _mark_dirty(self) -> None:
        self._dirty = True
        self._autosave_timer.start()

    def _on_description_changed(self) -> None:
        text = self.description.toPlainText().strip()
        words = len([w for w in text.split() if w])
        self.counter.setText(f"Слов: {words}")
        self._mark_dirty()

    def _autosave(self) -> None:
        if not self._dirty:
            return
        data = {
            "title": self.title.text().strip(),
            "difficulty": self.difficulty.currentText(),
            "reward": int(self.reward.value()),
            "description": self.description.toPlainText().strip(),
            "deadline": self.deadline.dateTime().toString("yyyy-MM-dd HH:mm")
        }
        if not data["title"]:
            self._dirty = False
            return
        quest_id = self.db.ensure_current_quest(data)
        if quest_id:
            self.db.insert_version_snapshot(quest_id, data)
        self._dirty = False

    def _validate(self) -> bool:
        ok = True
        t = self.title.text().strip()
        d = self.description.toPlainText().strip()
        words = len([w for w in d.split() if w])
        self.title.setStyleSheet("")
        self.description.setStyleSheet("")
        if not t:
            self.title.setStyleSheet("border: 2px solid #ff3b3b;")
            ok = False
        if words < 5:
            self.description.setStyleSheet("border: 2px solid #ff3b3b;")
            ok = False
        return ok

    def _create_quest(self) -> None:
        if not self._validate():
            QMessageBox.warning(self, "Ошибка", "Заполните название и описание (минимум 5 слов)")
            return
        self._autosave()
        quest = self.db.get_current_quest()
        if not quest:
            QMessageBox.warning(self, "Создание", "Не удалось создать квест")
            return
        QMessageBox.information(self, "Создание", f"Квест #{quest['id']} создан")
        self.gamification.add_xp("create_quest")

    def current_template(self) -> str:
        return self.template_selector.currentText()
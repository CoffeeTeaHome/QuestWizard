from PyQt6.QtWidgets import QMainWindow, QTabWidget, QFileDialog, QMessageBox, QToolBar
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtCore import QSize
from gui.quest_wizard import QuestWizard
from gui.map_editor import MapEditor
from gui.gamification_panel import GamificationPanel
from core.template_engine import TemplateEngine, QuestGenerator, BatchExporter
from core.database import Database
from core.gamification import Gamification


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Квест-мастер")
        self.resize(1100, 800)

        self.db = Database()
        self.gamification = Gamification(self.db)
        self.engine = TemplateEngine(self.db, self.gamification)

        self.tabs = QTabWidget()
        self.quest_wizard = QuestWizard(self.db, self.gamification)
        self.map_editor = MapEditor(self.db, self.gamification)
        self.gamification_panel = GamificationPanel(self.db, self.gamification)

        self.tabs.addTab(self.quest_wizard, "Quest Wizard")
        self.tabs.addTab(self.map_editor, "Map Editor")
        self.tabs.addTab(self.gamification_panel, "Геймификация")
        self.setCentralWidget(self.tabs)

        self._setup_toolbar()

    def _setup_toolbar(self) -> None:
        tb = QToolBar()
        tb.setIconSize(QSize(20, 20))
        self.addToolBar(tb)

        export_pdf = QAction(QIcon(), "Экспорт в PDF", self)
        export_docx = QAction(QIcon(), "Экспорт в DOCX", self)
        generate_random = QAction(QIcon(), "Случайный пергамент", self)
        generate_100 = QAction(QIcon(), "Сгенерировать 100 квестов", self)

        export_pdf.triggered.connect(self._export_pdf)
        export_docx.triggered.connect(self._export_docx)
        generate_random.triggered.connect(self._generate_random)
        generate_100.triggered.connect(self._generate_100)

        tb.addAction(export_pdf)
        tb.addAction(export_docx)
        tb.addAction(generate_random)
        tb.addAction(generate_100)

    def _export_pdf(self) -> None:
        quest = self.db.get_current_quest()
        if not quest:
            QMessageBox.warning(self, "Экспорт", "Нет активного квеста для экспорта")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить PDF",
            self.engine.default_path(quest["id"], "pdf"),
            "PDF (*.pdf)"
        )
        if not path:
            return
        ok = self.engine.export_pdf(quest["id"], path, template_name=self.quest_wizard.current_template())
        if ok:
            QMessageBox.information(self, "Экспорт", "PDF успешно сохранён")
        else:
            QMessageBox.warning(self, "Экспорт", "Ошибка экспорта PDF")

    def _export_docx(self) -> None:
        quest = self.db.get_current_quest()
        if not quest:
            QMessageBox.warning(self, "Экспорт", "Нет активного квеста для экспорта")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить DOCX",
            self.engine.default_path(quest["id"], "docx"),
            "Word (*.docx)"
        )
        if not path:
            return
        ok = self.engine.export_docx(quest["id"], path, template_name=self.quest_wizard.current_template())
        if ok:
            QMessageBox.information(self, "Экспорт", "DOCX успешно сохранён")
        else:
            QMessageBox.warning(self, "Экспорт", "Ошибка экспорта DOCX")

    def _generate_random(self) -> None:
        data = QuestGenerator.random_quest()
        qid = self.db.ensure_current_quest(data)
        if qid:
            self.db.insert_version_snapshot(qid, data)
            path = self.engine.default_path(qid, "pdf")
            ok = self.engine.export_pdf(qid, path, template_name=self.quest_wizard.current_template())
            if ok:
                QMessageBox.information(self, "Генерация", f"Пергамент создан и сохранён:\n{path}")
            else:
                QMessageBox.critical(self, "Ошибка генерации", "Экспорт не удался")

    def _generate_100(self) -> None:
        stats = BatchExporter.generate_100_quests(self.db, self.gamification, self.engine, export=False)
        QMessageBox.information(
            self,
            "Генерация",
            f"В базу добавлено {stats['created']} квестов\n"
            f"XP начислен\n"
            f"Экспортировано PDF: {stats['exported_pdf']}, DOCX: {stats['exported_docx']}"
        )
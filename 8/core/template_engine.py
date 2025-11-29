from typing import Dict, Any, Optional
import os
import time
import random
from jinja2 import Environment, FileSystemLoader, select_autoescape, TemplateNotFound
from weasyprint import HTML
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PyQt6.QtWidgets import QMessageBox
from core.database import Database
from core.gamification import Gamification


class TemplateEngine:
    def __init__(self, db: Database, gamification: Gamification) -> None:
        self.db = db
        self.gamification = gamification
        self.env = Environment(
            loader=FileSystemLoader("templates"),
            autoescape=select_autoescape(["html"])
        )
        os.makedirs("parchments", exist_ok=True)

    def default_path(self, quest_id: int, ext: str) -> str:
        ts = time.strftime("%Y%m%d_%H%M%S")
        return os.path.join("parchments", f"{quest_id}_{ts}.{ext}")

    def _context(self, quest_id: int) -> Optional[Dict[str, Any]]:
        quest = self.db.get_quest(quest_id)
        if not quest:
            return None
        return {
            "quest": quest,
            "now": time.strftime("%Y-%m-%d"),
            "url": f"https://guild.local/quests/{quest_id}"
        }

    def export_pdf(self, quest_id: int, path: str, template_name: str = "royal_decree.html") -> bool:
        ctx = self._context(quest_id)
        if not ctx:
            QMessageBox.warning(None, "Экспорт PDF", "Нет данных для экспорта")
            return False
        try:
            tpl = self.env.get_template(template_name)
            html_str = tpl.render(**ctx)
            HTML(string=html_str).write_pdf(path)
            self.gamification.add_xp("export_pdf")
            return True
        except TemplateNotFound:
            QMessageBox.critical(None, "Ошибка PDF", f"Шаблон {template_name} не найден")
            return False
        except Exception as e:
            QMessageBox.critical(None, "Ошибка PDF", f"Экспорт не удался: {e}")
            return False

    def export_docx(self, quest_id: int, path: str, template_name: str = "royal_decree.html") -> bool:
        ctx = self._context(quest_id)
        if not ctx:
            QMessageBox.warning(None, "Экспорт DOCX", "Нет данных для экспорта")
            return False
        try:
            quest = ctx["quest"]
            doc = Document()
            for p in doc.paragraphs:
                p.paragraph_format.space_after = Pt(0)
            h = doc.add_heading(f"Пергамент #{quest['id']}", 1)
            h.alignment = WD_ALIGN_PARAGRAPH.CENTER
            doc.add_paragraph(f"Название: {quest['title']}")
            doc.add_paragraph(f"Сложность: {quest['difficulty']}")
            doc.add_paragraph(f"Вознаграждение: {quest['reward']} золотых")
            doc.add_paragraph(f"Описание: {quest['description']}")
            doc.add_paragraph(f"Дедлайн: {quest['deadline']}")
            doc.add_paragraph(f"Дата: {ctx['now']}")
            doc.add_paragraph(f"Ссылка: {ctx['url']}")
            doc.save(path)
            self.gamification.add_xp("export_docx")
            return True
        except Exception as e:
            QMessageBox.critical(None, "Ошибка DOCX", f"Экспорт не удался: {e}")
            return False


class BatchExporter:
    @staticmethod
    def generate_100_quests(db: Database, gamification: Gamification, engine: Optional[TemplateEngine] = None, export: bool = False) -> Dict[str, int]:
        stats = {"created": 0, "exported_pdf": 0, "exported_docx": 0}
        for i in range(100):
            data = {
                "title": f"Квест {int(time.time() * 1000)}_{i}",
                "difficulty": ["Легкий", "Средний", "Сложный", "Эпический"][i % 4],
                "reward": 100 + i,
                "description": " ".join(["Описание"] * 5),
                "deadline": time.strftime("%Y-%m-%d %H:%M")
            }
            qid = db.ensure_current_quest(data)
            if qid:
                db.insert_version_snapshot(qid, data)
                stats["created"] += 1
                if export and engine:
                    pdf_path = engine.default_path(qid, "pdf")
                    docx_path = engine.default_path(qid, "docx")
                    if engine.export_pdf(qid, pdf_path):
                        stats["exported_pdf"] += 1
                    if engine.export_docx(qid, docx_path):
                        stats["exported_docx"] += 1
        gamification.add_xp("generate_batch")
        return stats


class QuestGenerator:
    difficulties = ["Легкий", "Средний", "Сложный", "Эпический"]
    titles = [
        "Спасти деревню от гоблинов",
        "Найти древний артефакт",
        "Сразиться с драконом",
        "Разгадать тайну руин"
    ]
    descriptions = [
        "Герой должен отправиться в опасное путешествие и выполнить задание.",
        "Необходимо проявить смелость и мудрость, чтобы преодолеть испытания.",
        "Только отважные смогут справиться с этой миссией.",
        "Судьба королевства зависит от успеха этого задания."
    ]

    @staticmethod
    def random_quest() -> dict:
        return {
            "title": random.choice(QuestGenerator.titles),
            "difficulty": random.choice(QuestGenerator.difficulties),
            "reward": random.randint(50, 500),
            "description": random.choice(QuestGenerator.descriptions),
            "deadline": time.strftime("%Y-%m-%d %H:%M")
        }
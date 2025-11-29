from typing import Optional
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QComboBox, QFileDialog, QLabel, QGraphicsView, QGraphicsScene, QGraphicsEllipseItem, QGraphicsPathItem, QGraphicsTextItem
from PyQt6.QtGui import QPainter, QPen, QBrush, QColor, QPixmap, QPainterPath, QFont
from PyQt6.QtCore import Qt, QRectF, QPointF, QEvent
from core.database import Database
from core.gamification import Gamification

class MapEditor(QWidget):
    def __init__(self, db: Database, gamification: Gamification) -> None:
        super().__init__()
        self.db = db
        self.gamification = gamification
        self.scene = QGraphicsScene(0, 0, 800, 600)
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        self.current_tool = "brush"
        self.marker_type = "город"
        self.path_pen = QPen(QColor(139, 69, 19), 3)
        self.bg_color = QColor("#f4e4bc")
        self.bg_pixmap: Optional[QPixmap] = None
        self.path = QPainterPath()
        self.last_items: list = []
        self.quest_selector = QComboBox()
        self._setup_ui()
        self._load_quests()

    def _setup_ui(self) -> None:
        self._draw_background()
        tool_bar = QHBoxLayout()
        brush_btn = QPushButton("Кисть")
        marker_btn = QPushButton("Маркер")
        text_btn = QPushButton("Текст")
        erase_btn = QPushButton("Ластик")
        save_btn = QPushButton("Сохранить PNG/JPG")
        load_bg_btn = QPushButton("Загрузить фон")
        marker_type = QComboBox()
        marker_type.addItems(["город", "логово", "таверна"])
        marker_type.currentTextChanged.connect(self._on_marker_type)
        quest_label = QLabel("Квест")
        tool_bar.addWidget(brush_btn)
        tool_bar.addWidget(marker_btn)
        tool_bar.addWidget(text_btn)
        tool_bar.addWidget(erase_btn)
        tool_bar.addWidget(marker_type)
        tool_bar.addWidget(quest_label)
        tool_bar.addWidget(self.quest_selector)
        tool_bar.addWidget(load_bg_btn)
        tool_bar.addWidget(save_btn)
        layout = QVBoxLayout()
        layout.addLayout(tool_bar)
        layout.addWidget(self.view)
        self.setLayout(layout)
        brush_btn.clicked.connect(lambda: self._set_tool("brush"))
        marker_btn.clicked.connect(lambda: self._set_tool("marker"))
        text_btn.clicked.connect(lambda: self._set_tool("text"))
        erase_btn.clicked.connect(self._erase_last)
        save_btn.clicked.connect(self._save_image)
        load_bg_btn.clicked.connect(self._load_bg_image)
        self.view.viewport().installEventFilter(self)

    def _load_quests(self) -> None:
        self.quest_selector.clear()
        quests = self.db.list_quests()
        for q in quests:
            self.quest_selector.addItem(f"#{q['id']} {q['title']}", q["id"])
        if self.quest_selector.count() == 0:
            self.quest_selector.addItem("Нет квестов", None)

    def _draw_background(self) -> None:
        rect = QRectF(0, 0, 800, 600)
        self.scene.addRect(rect, QPen(Qt.GlobalColor.transparent), QBrush(self.bg_color))

    def _set_tool(self, tool: str) -> None:
        self.current_tool = tool

    def _on_marker_type(self, t: str) -> None:
        self.marker_type = t

    def eventFilter(self, source, event):
        if source is self.view.viewport():
            try:
                if event.type() == QEvent.Type.MouseButtonPress:
                    pos = self.view.mapToScene(event.pos())
                    if not self.scene.sceneRect().contains(pos):
                        return True
                    if self.current_tool == "marker":
                        self._place_marker(pos)
                    elif self.current_tool == "text":
                        self._place_text(pos)
                    elif self.current_tool == "brush":
                        self.path = QPainterPath()
                        self.path.moveTo(pos)
                    return True
                if event.type() == QEvent.Type.MouseMove and self.current_tool == "brush" and event.buttons() & Qt.MouseButton.LeftButton:
                    pos = self.view.mapToScene(event.pos())
                    if not self.scene.sceneRect().contains(pos):
                        return True
                    self.path.lineTo(pos)
                    item = QGraphicsPathItem(self.path)
                    item.setPen(self.path_pen)
                    self.scene.addItem(item)
                    self.last_items.append(item)
                    return True
                if event.type() == QEvent.Type.MouseButtonRelease and self.current_tool == "brush":
                    return True
            except Exception as e:
                print(f"[MapEditor] Ошибка в eventFilter: {e}")
                return True
        return super().eventFilter(source, event)

    def _marker_color(self) -> QColor:
        if self.marker_type == "город":
            return QColor("green")
        if self.marker_type == "логово":
            return QColor("red")
        return QColor("yellow")

    def _place_marker(self, pos: QPointF) -> None:
        try:
            color = self._marker_color()
            marker = QGraphicsEllipseItem(QRectF(pos.x() - 6, pos.y() - 6, 12, 12))
            marker.setBrush(QBrush(color))
            marker.setPen(QPen(Qt.GlobalColor.black))
            self.scene.addItem(marker)
            self.last_items.append(marker)
            quest_id = self.quest_selector.currentData()
            if quest_id is not None:
                self.db.insert_location(quest_id=int(quest_id), x=pos.x(), y=pos.y(), kind=self.marker_type)
        except Exception as e:
            print(f"[MapEditor] Ошибка при установке маркера: {e}")

    def _place_text(self, pos: QPointF) -> None:
        try:
            text = QGraphicsTextItem(self.marker_type)
            text.setPos(pos)
            text.setDefaultTextColor(Qt.GlobalColor.black)
            text.setFont(QFont("Uncial Antiqua", 10))
            self.scene.addItem(text)
            self.last_items.append(text)
            quest_id = self.quest_selector.currentData()
            if quest_id is not None:
                self.db.insert_location(quest_id=int(quest_id), x=pos.x(), y=pos.y(), kind=f"text:{self.marker_type}")
        except Exception as e:
            print(f"[MapEditor] Ошибка при установке текста: {e}")

    def _erase_last(self) -> None:
        if not self.last_items:
            return
        item = self.last_items.pop()
        self.scene.removeItem(item)

    def _save_image(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить изображение", "", "Images (*.png *.jpg)")
        if not path:
            return
        img = self.view.grab()
        img.save(path)
        self.gamification.add_xp("save_map")

    def _load_bg_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Загрузить фон", "", "Images (*.png *.jpg *.jpeg)")
        if not path:
            return
        self.bg_pixmap = QPixmap(path)
        self.scene.clear()
        if self.bg_pixmap:
            self.scene.addPixmap(self.bg_pixmap.scaled(800, 600, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation))
        self._draw_background()
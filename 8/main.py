from PyQt6.QtWidgets import QApplication
import sys
from gui.main_window import MainWindow

def main() -> None:
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
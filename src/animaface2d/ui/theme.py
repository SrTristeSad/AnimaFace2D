"""Identidade própria, compacta, usando widgets nativos Qt e contraste consistente."""
from PySide6.QtGui import QColor,QPalette

BACKGROUND="#202329"
PANEL="#292e36"
TEXT="#e5e9ef"
ACCENT="#46b6a5"

def apply_theme(window):
    palette=QPalette()
    for role,color in {
        QPalette.ColorRole.Window:BACKGROUND,QPalette.ColorRole.WindowText:TEXT,
        QPalette.ColorRole.Base:"#1a1e24",QPalette.ColorRole.AlternateBase:PANEL,
        QPalette.ColorRole.Text:TEXT,QPalette.ColorRole.Button:PANEL,
        QPalette.ColorRole.ButtonText:TEXT,QPalette.ColorRole.Highlight:"#28685f",
        QPalette.ColorRole.HighlightedText:"#ffffff",QPalette.ColorRole.ToolTipBase:"#323a43",
        QPalette.ColorRole.ToolTipText:TEXT,QPalette.ColorRole.PlaceholderText:"#a5afb9",
    }.items():palette.setColor(role,QColor(color))
    for role in (QPalette.ColorRole.WindowText,QPalette.ColorRole.Text,QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled,role,QColor("#84909d"))
    window.setPalette(palette)
    window.setStyleSheet("""
    QWidget { background-color: #202329; color: #e5e9ef; }
    QWidget:disabled { color: #84909d; }
    QLabel { background: transparent; }
    QMainWindow, QDialog { background: #202329; color: #e5e9ef; }
    QMainWindow::separator { background: #171b21; width: 5px; height: 5px; }
    QMenuBar { background: #292e36; color: #e5e9ef; }
    QMenuBar::item:selected, QMenu::item:selected { background: #28685f; }
    QMenu { background: #292e36; color: #e5e9ef; border: 1px solid #46515d; padding: 4px; }
    QMenu::item { padding: 5px 22px; }
    QMenu::item:disabled { color: #84909d; }
    QToolBar { border: 0; border-bottom: 1px solid #171b21; spacing: 3px; padding: 4px; background: #292e36; }
    QDockWidget { color: #e5e9ef; font-weight: 600; }
    QDockWidget::title { background: #353c46; text-align: left; padding: 6px 9px; }
    QPushButton, QToolButton { background: #333b45; color: #e5e9ef; border: 1px solid #46515d; border-radius: 3px; padding: 5px 8px; }
    QPushButton:hover, QToolButton:hover { background: #3b4954; border-color: #6d8d91; }
    QPushButton:pressed, QToolButton:pressed { background: #28685f; }
    QPushButton:disabled, QToolButton:disabled { background: #282e36; color: #84909d; border-color: #353c46; }
    QPushButton:focus, QToolButton:focus { border-color: #46b6a5; }
    QPushButton[primary="true"] { background: #28685f; border-color: #46b6a5; }
    QPushButton[primary="true"]:disabled { background: #282e36; color: #84909d; border-color: #353c46; }
    QLineEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QListWidget, QTableWidget {
      background: #1a1e24; color: #e5e9ef; border: 1px solid #46515d; border-radius: 3px; padding: 3px;
      selection-background-color: #28685f; selection-color: white;
    }
    QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus { border-color: #46b6a5; }
    QListWidget::item { padding: 5px; }
    QHeaderView::section { background: #353c46; color: #e5e9ef; border: 1px solid #292e36; padding: 4px; }
    QSlider::groove:horizontal { background: #171b21; height: 5px; border-radius: 2px; }
    QSlider::sub-page:horizontal { background: #46b6a5; border-radius: 2px; }
    QSlider::handle:horizontal { background: #d6e3e3; border: 1px solid #46b6a5; width: 12px; margin: -4px 0; border-radius: 6px; }
    QSlider::handle:disabled { background: #84909d; border-color: #46515d; }
    QScrollArea { border: 0; }
    QProgressBar { background: #171b21; border: 1px solid #46515d; color: #e5e9ef; text-align: center; }
    QProgressBar::chunk { background: #28685f; }
    QStatusBar { background: #292e36; color: #c3cbd4; }
    QToolTip { background: #323a43; color: #ffffff; border: 1px solid #46515d; padding: 4px; }
    """)

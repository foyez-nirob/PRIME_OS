"""Qt compatibility layer for PRIME OS.

Provides standard PySide6 imports when available, or lightweight mock classes
when running in non-GUI / test environments.
"""

from typing import Any

try:
    from PySide6.QtCore import Qt, QObject, Signal, QTimer, QSize, QRectF, QPointF, QLineF, QEvent
    from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QIcon, QPixmap, QPainterPath, QFontDatabase
    from PySide6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
        QToolButton, QHBoxLayout, QVBoxLayout, QGridLayout, QStackedWidget,
        QScrollArea, QSizePolicy, QTableWidget, QTableWidgetItem, QHeaderView,
        QDialog, QLineEdit, QSpinBox, QFormLayout, QMessageBox, QAbstractItemView,
        QComboBox, QSlider, QTreeWidget, QTreeWidgetItem, QTextEdit, QSplitter,
        QInputDialog, QCheckBox, QTabWidget
    )
    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False

    class Qt:
        class CursorShape:
            PointingHandCursor = None
        class ToolButtonStyle:
            ToolButtonTextBesideIcon = None
        class ScrollBarPolicy:
            ScrollBarAlwaysOff = None
            ScrollBarAsNeeded = None
        class AlignmentFlag:
            AlignCenter = 0x0004
            AlignLeft = 0x0001
            AlignVCenter = 0x0080
            AlignRight = 0x0002
        class ItemFlag:
            ItemIsEnabled = 32
            ItemIsSelectable = 1
        class Orientation:
            Horizontal = 1
            Vertical = 2

    class QEvent:
        class Type:
            KeyPress = 6

    class QObject:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

    def Signal(*args: Any) -> Any:
        class _MockSignal:
            def connect(self, slot: Any) -> None:
                pass
            def emit(self, *emit_args: Any) -> None:
                pass
        return _MockSignal()

    class QTimer(QObject):
        timeout = Signal()
        def start(self, interval: int = 0) -> None: pass
        def stop(self) -> None: pass
        def setInterval(self, interval: int) -> None: pass
        def isActive(self) -> bool: return False

    class QApplication:
        @classmethod
        def instance(cls) -> Any:
            return None

    class QWidget:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass
        def setObjectName(self, name: str) -> None:
            pass
        def setProperty(self, name: str, val: Any) -> None:
            pass
        def setCursor(self, cursor: Any) -> None:
            pass
        def setSizePolicy(self, *args: Any) -> None:
            pass
        def style(self) -> Any:
            class _MockStyle:
                def unpolish(self, w: Any) -> None: pass
                def polish(self, w: Any) -> None: pass
            return _MockStyle()
        def update(self) -> None:
            pass
        def setStyleSheet(self, sheet: str) -> None:
            pass
        def setMinimumHeight(self, h: int) -> None: pass
        def setMinimumWidth(self, w: int) -> None: pass
        def setFixedHeight(self, h: int) -> None: pass
        def setFixedWidth(self, w: int) -> None: pass
        def setVisible(self, v: bool) -> None: pass
        def isVisible(self) -> bool: return False
        def isHidden(self) -> bool: return True
        def width(self) -> int: return 600
        def height(self) -> int: return 120

    class QMainWindow(QWidget):
        def setCentralWidget(self, widget: Any) -> None: pass
        def setWindowTitle(self, title: str) -> None: pass
        def resize(self, w: int, h: int) -> None: pass
        def setMinimumSize(self, w: int, h: int) -> None: pass
        def show(self) -> None: pass
        def close(self) -> bool: return True

    class QFrame(QWidget):
        class Shape:
            NoFrame = 0
            HLine = 4
        class Shadow:
            Plain = 16
        def setFrameShape(self, shape: Any) -> None: pass
        def setFrameShadow(self, shadow: Any) -> None: pass

    class QLabel(QWidget):
        def __init__(self, text: str = "", parent: Any = None) -> None:
            super().__init__(parent)
            self._text = text
        def setText(self, text: str) -> None:
            self._text = text
        def text(self) -> str:
            return self._text
        def setWordWrap(self, wrap: bool) -> None: pass
        def setFixedWidth(self, w: int) -> None: pass
        def setAlignment(self, align: Any) -> None: pass

    class QPushButton(QWidget):
        clicked = Signal()
        def __init__(self, text: str = "", parent: Any = None) -> None:
            super().__init__(parent)
            self._text = text
        def setText(self, text: str) -> None:
            self._text = text
        def text(self) -> str: return self._text
        def setEnabled(self, enabled: bool) -> None: pass

    class QToolButton(QWidget):
        clicked = Signal()
        def __init__(self, parent: Any = None) -> None:
            super().__init__(parent)
        def setText(self, text: str) -> None: pass
        def setToolButtonStyle(self, style: Any) -> None: pass

    class QStackedWidget(QWidget):
        def addWidget(self, widget: Any) -> int: return 0
        def setCurrentWidget(self, widget: Any) -> None: pass
        def currentWidget(self) -> Any: return None

    class QScrollArea(QWidget):
        def setWidgetResizable(self, resizable: bool) -> None: pass
        def setFrameShape(self, shape: Any) -> None: pass
        def setHorizontalScrollBarPolicy(self, policy: Any) -> None: pass
        def setVerticalScrollBarPolicy(self, policy: Any) -> None: pass
        def setWidget(self, widget: Any) -> None: pass

    class QSizePolicy:
        class Policy:
            Expanding = None
            Fixed = None
            Preferred = None

    class QTableWidget(QWidget):
        itemSelectionChanged = Signal()
        cellClicked = Signal()
        def setColumnCount(self, count: int) -> None: pass
        def setRowCount(self, count: int) -> None: pass
        def rowCount(self) -> int: return 0
        def setHorizontalHeaderLabels(self, labels: Any) -> None: pass
        def horizontalHeader(self) -> Any:
            class _MockHeader:
                def setSectionResizeMode(self, *args: Any) -> None: pass
            return _MockHeader()
        def verticalHeader(self) -> Any:
            class _MockVHeader:
                def setVisible(self, v: bool) -> None: pass
            return _MockVHeader()
        def setItem(self, row: int, col: int, item: Any) -> None: pass
        def setCellWidget(self, row: int, col: int, widget: Any) -> None: pass
        def currentRow(self) -> int: return -1
        def item(self, row: int, col: int) -> Any: return None
        def selectRow(self, row: int) -> None: pass
        def setSelectionBehavior(self, behavior: Any) -> None: pass
        def setSelectionMode(self, mode: Any) -> None: pass
        def setAlternatingRowColors(self, v: bool) -> None: pass
        def clearContents(self) -> None: pass

    class QTableWidgetItem:
        def __init__(self, text: str = "") -> None:
            self._text = text
        def text(self) -> str: return self._text
        def setTextAlignment(self, align: Any) -> None: pass
        def setFlags(self, flags: Any) -> None: pass

    class QHeaderView:
        class ResizeMode:
            Stretch = 1
            ResizeToContents = 3

    class QAbstractItemView:
        class SelectionBehavior:
            SelectRows = 1
        class SelectionMode:
            SingleSelection = 1

    class QDialog(QWidget):
        def exec(self) -> int: return 0
        def accept(self) -> None: pass
        def reject(self) -> None: pass

    class QLineEdit(QWidget):
        textChanged = Signal()
        def text(self) -> str: return ""
        def setText(self, t: str) -> None: pass
        def setPlaceholderText(self, p: str) -> None: pass

    class QSpinBox(QWidget):
        valueChanged = Signal()
        def setRange(self, min_val: int, max_val: int) -> None: pass
        def setValue(self, v: int) -> None: pass
        def value(self) -> int: return 1

    class QComboBox(QWidget):
        currentIndexChanged = Signal(int)
        currentTextChanged = Signal(str)
        def addItem(self, text: str, userData: Any = None) -> None: pass
        def currentText(self) -> str: return ""
        def currentIndex(self) -> int: return 0
        def setCurrentIndex(self, i: int) -> None: pass
        def currentData(self) -> Any: return None

    class QCheckBox(QWidget):
        stateChanged = Signal(int)
        toggled = Signal(bool)
        def __init__(self, text: str = "", parent: Any = None) -> None:
            super().__init__(parent)
            self._checked = False
            self._text = text
        def isChecked(self) -> bool: return self._checked
        def setChecked(self, c: bool) -> None: self._checked = c
        def text(self) -> str: return self._text

    class QSlider(QWidget):
        valueChanged = Signal(int)
        def __init__(self, orientation: Any = None, parent: Any = None) -> None:
            super().__init__(parent)
        def setRange(self, min_v: int, max_v: int) -> None: pass
        def setValue(self, v: int) -> None: pass
        def value(self) -> int: return 500

    class QMessageBox:
        class StandardButton:
            Yes = 1
            No = 2
        @classmethod
        def question(cls, *args: Any, **kwargs: Any) -> int: return 1
        @classmethod
        def warning(cls, *args: Any, **kwargs: Any) -> None: pass
        @classmethod
        def information(cls, *args: Any, **kwargs: Any) -> None: pass

    class QPainter:
        class RenderHint:
            Antialiasing = 1
        def __init__(self, *args: Any) -> None: pass
        def begin(self, device: Any) -> bool: return True
        def end(self) -> bool: return True
        def setRenderHint(self, *args: Any) -> None: pass
        def setPen(self, *args: Any) -> None: pass
        def setBrush(self, *args: Any) -> None: pass
        def setFont(self, *args: Any) -> None: pass
        def drawRoundedRect(self, *args: Any) -> None: pass
        def drawRect(self, *args: Any) -> None: pass
        def drawLine(self, *args: Any) -> None: pass
        def drawText(self, *args: Any) -> None: pass

    class QColor:
        def __init__(self, *args: Any) -> None: pass
    class QPen:
        def __init__(self, *args: Any) -> None: pass
    class QBrush:
        def __init__(self, *args: Any) -> None: pass
    class QFont:
        def __init__(self, *args: Any) -> None: pass

    class QHBoxLayout:
        def __init__(self, *args: Any, **kwargs: Any) -> None: pass
        def setContentsMargins(self, *args: Any) -> None: pass
        def setSpacing(self, spacing: int) -> None: pass
        def addWidget(self, widget: Any, *args: Any) -> None: pass
        def addLayout(self, layout: Any, *args: Any) -> None: pass
        def addStretch(self, stretch: int = 0) -> None: pass

    class QVBoxLayout(QHBoxLayout):
        pass

    class QGridLayout(QHBoxLayout):
        def addWidget(self, widget: Any, row: int, col: int, *args: Any) -> None: pass

    class QTreeWidget(QWidget):
        itemClicked = Signal(object, int)
        itemSelectionChanged = Signal()
        def setHeaderLabels(self, labels: Any) -> None: pass
        def clear(self) -> None: pass
        def addTopLevelItem(self, item: Any) -> None: pass
        def expandAll(self) -> None: pass
        def currentItem(self) -> Any: return None
        def setCurrentItem(self, item: Any) -> None: pass

    class QTreeWidgetItem:
        def __init__(self, *args: Any) -> None:
            self._text = args[1] if len(args) > 1 else (args[0] if len(args) > 0 and isinstance(args[0], list) else "")
            self._data: dict = {}
            self._children: list = []
        def setText(self, col: int, text: str) -> None: self._text = text
        def text(self, col: int) -> str: return str(self._text)
        def setData(self, col: int, role: int, value: Any) -> None: self._data[(col, role)] = value
        def data(self, col: int, role: int) -> Any: return self._data.get((col, role))
        def addChild(self, item: Any) -> None: self._children.append(item)
        def setExpanded(self, exp: bool) -> None: pass

    class QTextEdit(QWidget):
        textChanged = Signal()
        def toPlainText(self) -> str: return ""
        def setPlainText(self, text: str) -> None: pass
        def setReadOnly(self, ro: bool) -> None: pass
        def setPlaceholderText(self, p: str) -> None: pass

    class QSplitter(QWidget):
        def __init__(self, *args: Any, **kwargs: Any) -> None: super().__init__()
        def addWidget(self, widget: Any) -> None: pass
        def setSizes(self, sizes: list) -> None: pass
        def setOrientation(self, ori: Any) -> None: pass

    class QInputDialog:
        @classmethod
        def getText(cls, *args: Any, **kwargs: Any) -> tuple[str, bool]: return ("", False)

    class QFormLayout(QHBoxLayout):
        def addRow(self, label: Any, field: Any) -> None: pass

    class QSize:
        def __init__(self, w: int = 16, h: int = 16) -> None: pass

    class QRectF:
        def __init__(self, *args: Any) -> None: pass

    class QPointF:
        def __init__(self, *args: Any) -> None: pass

    class QLineF:
        def __init__(self, *args: Any) -> None: pass

    class QIcon:
        def __init__(self, *args: Any) -> None: pass

    class QPixmap:
        def __init__(self, *args: Any) -> None: pass
        def fill(self, *args: Any) -> None: pass

    class QPainterPath:
        def __init__(self, *args: Any) -> None: pass
        def moveTo(self, *args: Any) -> None: pass
        def lineTo(self, *args: Any) -> None: pass
        def addRoundedRect(self, *args: Any) -> None: pass
        def addEllipse(self, *args: Any) -> None: pass

    class QFontDatabase:
        @classmethod
        def addApplicationFont(cls, path: str) -> int: return -1
        @classmethod
        def applicationFontFamilies(cls, font_id: int) -> list: return []

    class QTabWidget(QWidget):
        currentChanged = Signal(int)
        def addTab(self, widget: Any, label: str) -> int: return 0
        def setCurrentIndex(self, index: int) -> None: pass
        def currentIndex(self) -> int: return 0
        def setDocumentMode(self, dm: bool) -> None: pass

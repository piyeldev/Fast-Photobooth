from PySide6.QtWidgets import QWidget, QVBoxLayout, QSizePolicy, QScrollArea
from PySide6.QtCore import Qt
from components.frame_view import FrameView
from components.captures_view import CapturesView
from components.acquire_name import NameForm
from components.upload_online import OnlineUploader
from components.print_options import PrintOptions
from components.queue_gui import Queue

class ToolsView(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()
        self.setLayout(layout)
        layout.setContentsMargins(0,0,10,0)

        tool_wrapper_widget = QWidget(self)
        tool_wrapper_widget_layout = QVBoxLayout()
        tool_wrapper_widget.setLayout(tool_wrapper_widget_layout)
        tool_wrapper_widget_layout.addWidget(FrameView())
        tool_wrapper_widget_layout.addWidget(CapturesView())
        tool_wrapper_widget_layout.addWidget(OnlineUploader())
        tool_wrapper_widget_layout.addWidget(NameForm())
        tool_wrapper_widget_layout.addWidget(PrintOptions())
        tool_wrapper_widget_layout.addWidget(Queue())

        self.scrollable = QScrollArea()
        self.scrollable.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scrollable.setWidgetResizable(True)
        self.scrollable.setWidget(tool_wrapper_widget)

        layout.addWidget(self.scrollable)

        
        # Apply custom scrollbar style
        self.scrollable.setStyleSheet("""
            QScrollArea {
                border: none;
            }

        """)

        # self.setMinimumWidth()
        # FOR DEBUGGING
        # self.setStyleSheet("border: 1px solid red;")


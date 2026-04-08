# ui/log_window.py
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QTableWidget, QTableWidgetItem,
                             QHeaderView, QPushButton, QHBoxLayout, QLabel, QMessageBox)
from PyQt6.QtCore import Qt
from sqlalchemy import text
from core.database import get_db


class LogWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("系统操作日志审计")
        self.resize(800, 600)
        self.init_ui()
        self.load_logs()

    def init_ui(self):
        layout = QVBoxLayout()

        # 顶部说明
        header = QHBoxLayout()
        header.addWidget(QLabel("📋 历史操作记录 (最近 100 条)"))

        self.btn_refresh = QPushButton("🔄 刷新列表")
        self.btn_refresh.clicked.connect(self.load_logs)
        header.addStretch()
        header.addWidget(self.btn_refresh)

        layout.addLayout(header)

        # 表格
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "操作时间", "操作人", "操作内容"])

        # 列宽调整
        header_view = self.table.horizontalHeader()
        header_view.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)  # ID自适应
        header_view.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)  # 时间自适应
        header_view.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)  # 内容拉伸

        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        layout.addWidget(self.table)
        self.setLayout(layout)

    def load_logs(self):
        """从数据库读取日志"""
        self.table.setRowCount(0)
        db = get_db()
        try:
            # 按时间倒序，只取最新的100条
            sql = text("SELECT id, log_time, operator, content FROM system_log ORDER BY id DESC LIMIT 100")
            rows = db.execute(sql).fetchall()

            self.table.setRowCount(len(rows))
            for i, row in enumerate(rows):
                # ID
                self.table.setItem(i, 0, QTableWidgetItem(str(row[0])))
                # 时间 (格式化一下，转成字符串)
                time_str = row[1].strftime("%Y-%m-%d %H:%M:%S")
                self.table.setItem(i, 1, QTableWidgetItem(time_str))
                # 操作人
                self.table.setItem(i, 2, QTableWidgetItem(row[2]))
                # 内容
                self.table.setItem(i, 3, QTableWidgetItem(row[3]))

        except Exception as e:
            QMessageBox.warning(self, "错误", f"日志加载失败: {e}")
        finally:
            db.close()
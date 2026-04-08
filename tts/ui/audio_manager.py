# ui/audio_manager.py
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QTextEdit, QPushButton, QTableWidget,
                             QTableWidgetItem, QMessageBox, QHeaderView, QComboBox)
from PyQt6.QtCore import Qt
from sqlalchemy import text
from core.database import get_db


class AudioManager(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("语料库管理中心")
        self.resize(800, 500)
        self.init_ui()
        self.load_data()

    def init_ui(self):
        layout = QVBoxLayout()

        # === 上方：添加区 ===
        input_layout = QHBoxLayout()

        self.input_title = QLineEdit()
        self.input_title.setPlaceholderText("标题 (如: 晚点名)")

        self.input_cat = QComboBox()
        self.input_cat.addItems(["作息", "通知", "紧急", "其他"])

        self.input_content = QLineEdit()
        self.input_content.setPlaceholderText("广播内容文本...")

        self.btn_add = QPushButton("➕ 新增语料")
        self.btn_add.clicked.connect(self.add_audio)
        self.btn_add.setStyleSheet("background-color: #3498db; color: white;")

        input_layout.addWidget(QLabel("标题:"))
        input_layout.addWidget(self.input_title)
        input_layout.addWidget(QLabel("分类:"))
        input_layout.addWidget(self.input_cat)
        input_layout.addWidget(QLabel("内容:"))
        input_layout.addWidget(self.input_content)
        input_layout.addWidget(self.btn_add)

        layout.addLayout(input_layout)

        # === 中间：列表区 ===
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "标题", "分类", "内容摘要"])
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self.table)

        # === 下方：操作区 ===
        btn_layout = QHBoxLayout()
        self.btn_del = QPushButton("🗑️ 删除选中项")
        self.btn_del.clicked.connect(self.delete_audio)
        self.btn_del.setStyleSheet("background-color: #e74c3c; color: white;")

        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_del)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def load_data(self):
        """从数据库刷新列表"""
        self.table.setRowCount(0)
        db = get_db()
        try:
            rows = db.execute(
                text("SELECT id, title, category, text_content FROM audio_library ORDER BY id DESC")).fetchall()
            self.table.setRowCount(len(rows))
            for i, row in enumerate(rows):
                self.table.setItem(i, 0, QTableWidgetItem(str(row[0])))
                self.table.setItem(i, 1, QTableWidgetItem(row[1]))
                self.table.setItem(i, 2, QTableWidgetItem(row[2]))
                self.table.setItem(i, 3, QTableWidgetItem(row[3]))
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载失败: {e}")
        finally:
            db.close()

    def add_audio(self):
        """新增逻辑"""
        title = self.input_title.text().strip()
        content = self.input_content.text().strip()
        cat = self.input_cat.currentText()

        if not title or not content:
            QMessageBox.warning(self, "提示", "标题和内容不能为空")
            return

        db = get_db()
        try:
            # 这里的 file_path 我们暂时存个占位符，因为是实时TTS生成
            sql = text(
                "INSERT INTO audio_library (title, category, text_content, file_path) VALUES (:t, :c, :txt, 'auto_gen')")
            db.execute(sql, {"t": title, "c": cat, "txt": content})
            db.commit()
            QMessageBox.information(self, "成功", "语料添加成功！")
            self.clear_inputs()
            self.load_data()  # 刷新列表
        except Exception as e:
            QMessageBox.critical(self, "错误", f"数据库错误: {e}")
        finally:
            db.close()

    def delete_audio(self):
        """删除逻辑"""
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "提示", "请先选择一行")
            return

        audio_id = self.table.item(row, 0).text()

        reply = QMessageBox.question(self, "确认", f"确定要删除 ID:{audio_id} 的语料吗？\n(关联的定时任务也会失效)",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if reply == QMessageBox.StandardButton.Yes:
            db = get_db()
            try:
                db.execute(text("DELETE FROM audio_library WHERE id = :id"), {"id": audio_id})
                db.commit()
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "错误", f"删除失败: {e}")
            finally:
                db.close()

    def clear_inputs(self):
        self.input_title.clear()
        self.input_content.clear()
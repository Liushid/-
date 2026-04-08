# ui/task_manager.py
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QTableWidget,
                             QTableWidgetItem, QMessageBox, QHeaderView,
                             QComboBox, QSpinBox)
from PyQt6.QtCore import Qt
from sqlalchemy import text
from core.database import get_db


class TaskManager(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("定时广播任务管理")
        self.resize(900, 550)

        # 存储语料ID的字典 { "标题": id }
        self.audio_map = {}

        self.init_ui()
        self.load_audio_options()  # 先加载下拉框选项
        self.load_tasks()  # 再加载任务列表

    def init_ui(self):
        layout = QVBoxLayout()

        # === 1. 添加任务区域 (顶部) ===
        add_group = QHBoxLayout()

        # 任务名称
        self.input_name = QLineEdit()
        self.input_name.setPlaceholderText("任务名称 (如: 早间起床)")

        # 时间选择 (时:分)
        # 时间选择（时:分）
        self.spin_hour = QSpinBox()
        self.spin_hour.setRange(0, 23)
        self.spin_hour.setSuffix(" 时")
        self.spin_hour.setMinimumWidth(80)  # 👈 新增：强制撑宽

        self.spin_min = QSpinBox()
        self.spin_min.setRange(0, 59)
        self.spin_min.setSuffix(" 分")
        self.spin_min.setMinimumWidth(80)  # 👈 新增：强制撑宽

        # 语料选择
        self.combo_audio = QComboBox()
        self.combo_audio.setPlaceholderText("请选择要播放的语料")
        self.combo_audio.setMinimumWidth(200)

        # 添加按钮
        self.btn_add = QPushButton("➕ 添加定时任务")
        self.btn_add.clicked.connect(self.add_task)
        self.btn_add.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold;")

        add_group.addWidget(QLabel("名称:"))
        add_group.addWidget(self.input_name)
        add_group.addWidget(QLabel("时间:"))
        add_group.addWidget(self.spin_hour)
        add_group.addWidget(QLabel(":"))
        add_group.addWidget(self.spin_min)
        add_group.addWidget(QLabel("播放内容:"))
        add_group.addWidget(self.combo_audio)
        add_group.addWidget(self.btn_add)

        layout.addLayout(add_group)

        # === 2. 任务列表区域 (中间) ===
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["ID", "任务名称", "触发时间 (Cron)", "关联语料", "状态", "下次运行"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self.table)

        # === 3. 操作按钮区域 (底部) ===
        btn_layout = QHBoxLayout()

        self.btn_toggle = QPushButton("⏯️ 启用/停用选中项")
        self.btn_toggle.clicked.connect(self.toggle_task_status)

        self.btn_del = QPushButton("🗑️ 删除选中任务")
        self.btn_del.clicked.connect(self.delete_task)
        self.btn_del.setStyleSheet("background-color: #c0392b; color: white;")

        btn_layout.addWidget(self.btn_toggle)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_del)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def load_audio_options(self):
        """加载所有的语料到下拉框"""
        self.combo_audio.clear()
        self.audio_map = {}

        db = get_db()
        try:
            rows = db.execute(text("SELECT id, title FROM audio_library")).fetchall()
            for row in rows:
                title = f"{row[1]} (ID:{row[0]})"
                self.audio_map[title] = row[0]  # 记录标题到ID的映射
                self.combo_audio.addItem(title)
        finally:
            db.close()

    def load_tasks(self):
        """刷新任务列表"""
        self.table.setRowCount(0)
        db = get_db()
        try:
            # 联表查询：显示语料标题而不是ID
            sql = text("""
                SELECT t.id, t.task_name, t.cron_exp, a.title, t.is_active 
                FROM broadcast_task t 
                LEFT JOIN audio_library a ON t.audio_id = a.id
                ORDER BY t.id DESC
            """)
            rows = db.execute(sql).fetchall()
            self.table.setRowCount(len(rows))

            for i, row in enumerate(rows):
                self.table.setItem(i, 0, QTableWidgetItem(str(row[0])))
                self.table.setItem(i, 1, QTableWidgetItem(row[1]))
                self.table.setItem(i, 2, QTableWidgetItem(row[2]))
                self.table.setItem(i, 3, QTableWidgetItem(row[3] if row[3] else "未知语料"))

                # 状态显示
                status_text = "🟢 运行中" if row[4] else "🔴 已停止"
                self.table.setItem(i, 4, QTableWidgetItem(status_text))
                self.table.setItem(i, 5, QTableWidgetItem("计算中..."))  # 简化处理
        finally:
            db.close()

    def add_task(self):
        name = self.input_name.text().strip()
        selected_text = self.combo_audio.currentText()

        if not name or not selected_text:
            QMessageBox.warning(self, "提示", "请填写任务名称并选择语料")
            return

        audio_id = self.audio_map.get(selected_text)

        # 自动生成 Cron 表达式：分 时 * * * (每天执行)
        cron_exp = f"{self.spin_min.value()} {self.spin_hour.value()} * * *"

        db = get_db()
        try:
            sql = text("INSERT INTO broadcast_task (task_name, cron_exp, audio_id, is_active) VALUES (:n, :c, :a, 1)")
            db.execute(sql, {"n": name, "c": cron_exp, "a": audio_id})
            db.commit()
            QMessageBox.information(self, "成功", "定时任务已添加！")
            self.load_tasks()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"添加失败: {e}")
        finally:
            db.close()

    def delete_task(self):
        row = self.table.currentRow()
        if row < 0: return
        task_id = self.table.item(row, 0).text()

        if QMessageBox.question(self, "确认", "确定删除该任务吗？") == QMessageBox.StandardButton.Yes:
            db = get_db()
            db.execute(text("DELETE FROM broadcast_task WHERE id = :id"), {"id": task_id})
            db.commit()
            db.close()
            self.load_tasks()

    def toggle_task_status(self):
        """切换启用/停用状态"""
        row = self.table.currentRow()
        if row < 0: return
        task_id = self.table.item(row, 0).text()

        db = get_db()
        # 简单的取反逻辑：is_active = NOT is_active
        db.execute(text("UPDATE broadcast_task SET is_active = NOT is_active WHERE id = :id"), {"id": task_id})
        db.commit()
        db.close()
        self.load_tasks()
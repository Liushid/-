from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QTextEdit, QPushButton, QTableWidget,
                             QHeaderView, QFrame, QComboBox, QSlider)  # 必须导入 QSlider
from PyQt6.QtCore import Qt, pyqtSignal

# 导入训练窗口
from ui.training_window import TrainingWindow


class MainWindow(QMainWindow):
    broadcast_signal = pyqtSignal(str)
    stop_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("监狱公共信息自动播报系统 (增强版)")
        self.resize(1000, 650)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        # --- 左侧布局 ---
        left = QVBoxLayout()

        # 顶部工具栏
        h_box = QHBoxLayout()
        h_box.addWidget(QLabel("📚 常用语料"))
        self.btn_manage = QPushButton("⚙️ 管理")
        self.btn_task = QPushButton("⏰ 任务")
        self.btn_log = QPushButton("📋 日志")
        self.btn_train = QPushButton("🧠 模型训练")  # 训练入口
        self.btn_train.setStyleSheet("color: #e67e22; font-weight: bold;")
        self.btn_start_api = QPushButton("🚀 启动语音后台")
        self.btn_start_api.setStyleSheet("color: #3498db; font-weight: bold;")

        h_box.addWidget(self.btn_manage)
        h_box.addWidget(self.btn_task)
        h_box.addWidget(self.btn_log)
        h_box.addWidget(self.btn_train)
        h_box.addWidget(self.btn_train)  # 添加训练按钮
        h_box.addWidget(self.btn_start_api)
        h_box.addStretch()
        left.addLayout(h_box)


        # 语料列表
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["标题", "内容摘要"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        left.addWidget(self.table)
        left.addWidget(QLabel("💡 双击列表项可直接填入播报内容"))

        # --- 右侧布局 ---
        right = QVBoxLayout()

        # 数据看板
        stats_frame = QFrame()
        stats_frame.setStyleSheet("background: white; border: 1px solid #ddd; border-radius: 5px;")
        s_layout = QHBoxLayout(stats_frame)
        self.lbl_stat_count = QLabel("📊 今日播报: --")
        self.lbl_stat_task = QLabel("⏰ 活跃任务: --")
        s_layout.addWidget(self.lbl_stat_count)
        s_layout.addStretch()
        s_layout.addWidget(self.lbl_stat_task)
        right.addWidget(stats_frame)

        # 文本输入区
        right.addWidget(QLabel("🎙️ 临时播报"))
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("在此输入广播内容...")
        right.addWidget(self.text_edit)

        # === 声音控制区 (整合 角色/语速/音量) ===
        ctrl_frame = QFrame()
        ctrl_frame.setStyleSheet("background-color: #f8f9fa; border-radius: 5px; padding: 5px;")
        ctrl_layout = QVBoxLayout(ctrl_frame)

        # 1. 角色选择
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("🗣️ 播报员:"))
        self.combo_voice = QComboBox()
        self.combo_voice.addItems(["ghls","losl", "nwlt"])
        row1.addWidget(self.combo_voice, 1)
        ctrl_layout.addLayout(row1)

        # 2. 语速调节 (0.1x - 2.0x)
        # 滑块范围 1-20，对应 0.1-2.0
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("🐇 语速:"))
        self.slider_speed = QSlider(Qt.Orientation.Horizontal)
        self.slider_speed.setRange(1, 20)
        self.slider_speed.setValue(10)  # 默认 1.0x
        self.lbl_speed_val = QLabel("1.0x")
        self.lbl_speed_val.setFixedWidth(40)

        row2.addWidget(self.slider_speed)
        row2.addWidget(self.lbl_speed_val)
        ctrl_layout.addLayout(row2)

        # 3. 音量调节 (0% - 100%)
        row3 = QHBoxLayout()
        row3.addWidget(QLabel("🔊 音量:"))
        self.slider_vol = QSlider(Qt.Orientation.Horizontal)
        self.slider_vol.setRange(0, 100)
        self.slider_vol.setValue(100)  # 默认 100%
        self.lbl_vol_val = QLabel("100%")
        self.lbl_vol_val.setFixedWidth(40)

        row3.addWidget(self.slider_vol)
        row3.addWidget(self.lbl_vol_val)
        ctrl_layout.addLayout(row3)

        right.addWidget(ctrl_frame)
        # ====================================

        # 播放按钮
        btn_layout = QHBoxLayout()
        self.btn_play = QPushButton("🚀 立即播报")
        self.btn_play.setStyleSheet("background-color: #2ecc71; color: white; height: 40px; font-weight: bold;")
        self.btn_stop = QPushButton("🛑 紧急停止")
        self.btn_stop.setStyleSheet("background-color: #e74c3c; color: white; height: 40px; font-weight: bold;")
        btn_layout.addWidget(self.btn_play)
        btn_layout.addWidget(self.btn_stop)
        right.addLayout(btn_layout)

        # 用户信息
        self.btn_user = QPushButton("👤 当前用户: admin")
        self.btn_user.setFlat(True)
        right.addWidget(self.btn_user)

        main_layout.addLayout(left, 4)
        main_layout.addLayout(right, 6)

        # --- 信号绑定 ---
        self.btn_play.clicked.connect(self.on_broadcast)
        self.btn_stop.clicked.connect(self.stop_signal.emit)
        self.table.doubleClicked.connect(self.on_double_click)
        self.btn_train.clicked.connect(self.open_training_win)
        self.btn_train.clicked.connect(self.open_training_win)
        # 滑块数值变动时更新标签文字
        self.slider_speed.valueChanged.connect(self.update_speed_label)
        self.slider_vol.valueChanged.connect(self.update_vol_label)

    def on_broadcast(self):
        text = self.text_edit.toPlainText().strip()
        if text: self.broadcast_signal.emit(text)

    def on_double_click(self):
        row = self.table.currentRow()
        if row >= 0:
            content = self.table.item(row, 1).data(Qt.ItemDataRole.UserRole)
            self.text_edit.setText(content)

    def open_training_win(self):
        win = TrainingWindow(self)
        win.exec()

    def update_speed_label(self, val):
        self.lbl_speed_val.setText(f"{val / 10.0}x")

    def update_vol_label(self, val):
        self.lbl_vol_val.setText(f"{val}%")

    def open_training_win(self):
        TrainingWindow(self).exec()
# ui/login_window.py
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QLineEdit,
                             QPushButton, QMessageBox, QFrame)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont


class LoginWindow(QWidget):
    # 定义一个信号：当登录成功时，发送“我是谁”给主程序
    login_success_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("系统登录 - 监狱公共信息自动播报系统")
        self.setFixedSize(400, 300)
        self.setStyleSheet("background-color: #f0f2f5;")

        layout = QVBoxLayout()
        layout.setContentsMargins(50, 40, 50, 40)
        layout.setSpacing(20)

        # 标题
        title = QLabel("👮 警务播报系统")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setFont(QFont("Microsoft YaHei", 18, QFont.Weight.Bold))
        title.setStyleSheet("color: #2c3e50;")
        layout.addWidget(title)

        # 输入框容器
        input_frame = QFrame()
        input_frame.setStyleSheet("""
            QFrame { background-color: white; border-radius: 8px; border: 1px solid #dcdfe6; }
            QLineEdit { border: none; padding: 10px; font-size: 14px; }
        """)
        input_layout = QVBoxLayout(input_frame)

        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("请输入警号/账号")

        # 分割线
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background-color: #e4e7ed;")

        self.pwd_input = QLineEdit()
        self.pwd_input.setPlaceholderText("请输入密码")
        self.pwd_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd_input.returnPressed.connect(self.on_login_click)  # 回车直接登录

        input_layout.addWidget(self.user_input)
        input_layout.addWidget(line)
        input_layout.addWidget(self.pwd_input)
        layout.addWidget(input_frame)

        # 登录按钮
        self.btn_login = QPushButton("登  录")
        self.btn_login.setFixedHeight(45)
        self.btn_login.clicked.connect(self.on_login_click)
        self.btn_login.setStyleSheet("""
            QPushButton {
                background-color: #3498db; color: white; 
                font-size: 16px; border-radius: 5px; font-weight: bold;
            }
            QPushButton:hover { background-color: #2980b9; }
            QPushButton:pressed { background-color: #1abc9c; }
        """)
        layout.addWidget(self.btn_login)

        self.setLayout(layout)

    def on_login_click(self):
        """点击登录按钮触发，具体的验证逻辑发射信号出去，让 main.py 处理"""
        user = self.user_input.text().strip()
        pwd = self.pwd_input.text().strip()

        if not user or not pwd:
            QMessageBox.warning(self, "提示", "账号和密码不能为空")
            return

        # 发射信号，通知主程序去查数据库
        self.login_success_signal.emit(f"{user}|{pwd}")
# ui/profile_window.py
import hashlib
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QLineEdit,
                             QPushButton, QMessageBox, QFormLayout)
from sqlalchemy import text
from core.database import get_db


class ProfileWindow(QDialog):
    def __init__(self, parent=None, username="admin"):
        super().__init__(parent)
        self.username = username
        self.setWindowTitle("个人中心 - 修改密码")
        self.resize(400, 300)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # 顶部提示
        layout.addWidget(QLabel(f"👤 当前登录用户: {self.username}"))
        layout.addWidget(QLabel("🔒 为了账号安全，建议定期修改密码"))

        # 表单区域
        form_layout = QFormLayout()

        self.input_old = QLineEdit()
        self.input_old.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_old.setPlaceholderText("请输入原密码")

        self.input_new = QLineEdit()
        self.input_new.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_new.setPlaceholderText("请输入新密码")

        self.input_confirm = QLineEdit()
        self.input_confirm.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_confirm.setPlaceholderText("请再次输入新密码")

        form_layout.addRow("原密码:", self.input_old)
        form_layout.addRow("新密码:", self.input_new)
        form_layout.addRow("确认密码:", self.input_confirm)

        layout.addLayout(form_layout)

        # 按钮
        self.btn_save = QPushButton("💾 确认修改")
        self.btn_save.clicked.connect(self.change_password)
        self.btn_save.setStyleSheet("background-color: #3498db; color: white; padding: 8px;")

        layout.addWidget(self.btn_save)
        self.setLayout(layout)

    def change_password(self):
        old_pwd = self.input_old.text()
        new_pwd = self.input_new.text()
        confirm_pwd = self.input_confirm.text()

        # 1. 基础校验
        if not old_pwd or not new_pwd:
            QMessageBox.warning(self, "提示", "密码不能为空")
            return

        if new_pwd != confirm_pwd:
            QMessageBox.warning(self, "错误", "两次输入的新密码不一致")
            return

        if len(new_pwd) < 6:
            QMessageBox.warning(self, "提示", "新密码长度建议不少于6位")
            return

        db = get_db()
        try:
            # 2. 验证原密码
            old_hash = hashlib.sha256(old_pwd.encode()).hexdigest()
            sql_check = text("SELECT id FROM admin WHERE username = :u AND password = :p")
            user = db.execute(sql_check, {"u": self.username, "p": old_hash}).fetchone()

            if not user:
                QMessageBox.critical(self, "错误", "原密码错误！")
                return

            # 3. 更新密码
            new_hash = hashlib.sha256(new_pwd.encode()).hexdigest()
            sql_update = text("UPDATE admin SET password = :p WHERE username = :u")
            db.execute(sql_update, {"p": new_hash, "u": self.username})
            db.commit()

            QMessageBox.information(self, "成功", "密码修改成功！请记住新密码。")
            self.close()

        except Exception as e:
            QMessageBox.critical(self, "系统错误", f"数据库操作失败: {e}")
        finally:
            db.close()
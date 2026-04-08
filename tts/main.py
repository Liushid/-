import sys
import os
import hashlib
import datetime
import subprocess  # 用于启动外部 GPT-SoVITS 引擎控制台
from PyQt6.QtWidgets import QApplication, QMessageBox, QTableWidgetItem
from PyQt6.QtCore import Qt
from sqlalchemy import text

# 导入所有界面和核心模块
from ui.login_window import LoginWindow
from ui.main_window import MainWindow
from ui.audio_manager import AudioManager
from ui.task_manager import TaskManager
from ui.log_window import LogWindow
from ui.profile_window import ProfileWindow
from core.database import get_db
from core.tts_worker import TTSWorker
from core.player import AudioPlayer
from core.scheduler import SystemScheduler
from core.style import DARK_THEME


class SystemController:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setStyleSheet(DARK_THEME)

        self.player = AudioPlayer()
        self.scheduler = SystemScheduler()

        self.login_win = LoginWindow()
        self.main_win = MainWindow()

        # 信号连接
        self.login_win.login_success_signal.connect(self.handle_login)
        self.main_win.broadcast_signal.connect(self.handle_broadcast)
        self.main_win.stop_signal.connect(self.handle_stop)

        # 菜单栏按钮绑定
        self.main_win.btn_manage.clicked.connect(self.open_audio_mgr)
        self.main_win.btn_task.clicked.connect(self.open_task_mgr)
        self.main_win.btn_log.clicked.connect(self.open_log_win)
        self.main_win.btn_user.clicked.connect(self.open_profile)

        # 绑定一键启动 API 按钮
        self.main_win.btn_start_api.clicked.connect(self.start_gpt_api)

        # 定时任务触发信号
        self.scheduler.trigger_signal.connect(self.handle_broadcast)

        self.login_win.show()

    def handle_login(self, info):
        u, p = info.split('|')
        db = get_db()
        ph = hashlib.sha256(p.encode()).hexdigest()
        user = db.execute(text("SELECT id FROM admin WHERE username=:u AND password=:p"), {"u": u, "p": ph}).fetchone()

        if user:
            self.login_win.close()
            self.init_data()
            self.scheduler.load_tasks_from_db()
            self.update_stats()
            self.main_win.show()
        else:
            QMessageBox.warning(self.login_win, "错误", "账号密码错误")
        db.close()

    def init_data(self):
        try:
            db = get_db()
            rows = db.execute(text("SELECT title, text_content FROM audio_library")).fetchall()
            self.main_win.table.setRowCount(len(rows))
            for i, r in enumerate(rows):
                self.main_win.table.setItem(i, 0, QTableWidgetItem(r[0]))
                it = QTableWidgetItem(r[1][:20] + "...")
                it.setData(Qt.ItemDataRole.UserRole, r[1])
                self.main_win.table.setItem(i, 1, it)
            db.close()
        except Exception as e:
            print(f"初始化数据失败: {e}")

    def update_stats(self):
        try:
            db = get_db()
            today = datetime.date.today()
            cnt = db.execute(text("SELECT count(*) FROM system_log WHERE date(log_time)=:d"), {"d": today}).scalar()
            active = db.execute(text("SELECT count(*) FROM broadcast_task WHERE is_active=1")).scalar()
            self.main_win.lbl_stat_count.setText(f"📊 今日日志: {cnt}")
            self.main_win.lbl_stat_task.setText(f"⏰ 活跃任务: {active}")
            db.close()
        except Exception as e:
            print(f"更新统计失败: {e}")

    def start_gpt_api(self):
        """一键启动 GPT-SoVITS 的 api_v2.py 后台"""
        # GPT-SoVITS 所在的真实物理路径
        gpt_dir = r"D:\Learn\GPT-SoVITS-v2pro-20250604-nvidia50"

        # 拼出 Python 解释器的绝对路径，防止 WinError 2
        python_exe = os.path.join(gpt_dir, "runtime", "python.exe")

        # 将命令拆分为列表形式，这是 subprocess 最稳定的写法
        cmd = [
            python_exe,
            "api_v2.py",
            "-a", "127.0.0.1",
            "-p", "9880",
            "-c", "GPT_SoVITS/configs/tts_infer.yaml"
        ]

        if not os.path.exists(python_exe):
            QMessageBox.critical(self.main_win, "错误",
                                 f"找不到 Python 环境:\n{python_exe}\n请检查 gpt_dir 路径是否填写正确！")
            return

        try:
            # CREATE_NEW_CONSOLE 让 Windows 弹出一个全新独立的黑框框
            subprocess.Popen(
                cmd,
                cwd=gpt_dir,
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
            QMessageBox.information(
                self.main_win,
                "启动中",
                "🚀 语音后台引擎正在启动！\n\n请等待弹出的黑色窗口中出现绿色字体的\n'Application startup complete'\n然后再点击【立即播报】。"
            )
        except Exception as e:
            QMessageBox.critical(self.main_win, "启动失败", f"无法启动语音引擎: {e}")

    def handle_broadcast(self, broadcast_content):
        """处理播报请求"""
        self.main_win.btn_play.setEnabled(False)
        self.main_win.btn_play.setText("⏳ 合成中...")

        # 1. 获取界面参数
        current_voice = self.main_win.combo_voice.currentText()
        speed_val = self.main_win.slider_speed.value() / 10.0
        vol_val = self.main_win.slider_vol.value()

        # 2. 设置播放器音量
        self.player.set_volume(vol_val)

        # 3. 暂存当前文本和参数，用于后续写日志
        self.current_text = broadcast_content
        self.current_voice = current_voice
        self.current_speed = speed_val

        # 4. 启动合成任务
        self.tts = TTSWorker(broadcast_content, character=current_voice, speed=speed_val)
        self.tts.finished_signal.connect(self.tts_done)
        self.tts.error_signal.connect(self.tts_error)
        self.tts.start()

    def tts_done(self, path):
        """合成成功后的处理"""
        print(f"✅ 合成成功: {path}")
        self.player.play(path)

        # 恢复按钮状态
        self.main_win.btn_play.setEnabled(True)
        self.main_win.btn_play.setText("🚀 立即播报")

        # 写入真实的成功日志
        try:
            db = get_db()
            log_msg = f"[GPT成功][{self.current_voice}][{self.current_speed}x] {self.current_text}"
            db.execute(text("INSERT INTO system_log (content) VALUES (:c)"), {"c": log_msg})
            db.commit()
            db.close()
            self.update_stats()
        except Exception as e:
            print(f"日志记录失败: {e}")

        # 清理过期的历史音频垃圾文件
        self.cleanup_old_audio(max_keep=5)

    def tts_error(self, err_msg):
        """合成失败后的处理"""
        # 弹窗准确提示 GPT-SoVITS 及 9880 端口解决方案
        QMessageBox.critical(
            self.main_win,
            "合成失败",
            f"错误详情：{err_msg}\n\n💡 解决方案：\n请点击左上角的【🚀 启动语音后台】，等待出现 'startup complete' 后重试。\n(如已开启，请检查黑框内是否报错)"
        )

        # 恢复按钮状态
        self.main_win.btn_play.setEnabled(True)
        self.main_win.btn_play.setText("🚀 立即播报")

        # 写入真实的失败/异常日志
        try:
            db = get_db()
            # 截取前30个字符防日志过长存入数据库报错
            error_log = f"[GPT异常][{self.current_voice}] 合成失败: {err_msg[:30]}..."
            db.execute(text("INSERT INTO system_log (content) VALUES (:c)"), {"c": error_log})
            db.commit()
            db.close()
            self.update_stats()
        except Exception as e:
            print(f"错误日志记录失败: {e}")

    def cleanup_old_audio(self, max_keep=5):
        """
        清理过期的临时音频文件，防止硬盘爆满。
        :param max_keep: 最多保留最近的几个音频文件（默认保留 5 个）
        """
        folder = "output_audio"
        if not os.path.exists(folder):
            return

        try:
            wav_files = [os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".wav")]
            wav_files.sort(key=os.path.getmtime)

            while len(wav_files) > max_keep:
                oldest_file = wav_files.pop(0)
                try:
                    os.remove(oldest_file)
                    print(f"🧹 已自动清理过期音频: {oldest_file}")
                except PermissionError:
                    # 如果音频正在播放，跳过它等下次删
                    continue
        except Exception as e:
            print(f"⚠️ 自动清理音频时发生错误: {e}")

    def handle_stop(self):
        self.player.stop()

    def open_audio_mgr(self):
        AudioManager(self.main_win).exec()
        self.init_data()

    def open_task_mgr(self):
        TaskManager(self.main_win).exec()
        self.scheduler.load_tasks_from_db()
        self.update_stats()

    def open_log_win(self):
        LogWindow(self.main_win).exec()

    def open_profile(self):
        ProfileWindow(self.main_win).exec()

    def run(self):
        sys.exit(self.app.exec())


if __name__ == "__main__":
    SystemController().run()
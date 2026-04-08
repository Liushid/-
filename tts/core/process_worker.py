import subprocess
import os
from PyQt6.QtCore import QThread, pyqtSignal


class ScriptWorker(QThread):
    """
    专门用于执行外部 .bat 脚本的线程 (支持双向交互)
    """
    log_signal = pyqtSignal(str)  # 实时传回日志
    finished_signal = pyqtSignal()  # 任务结束信号

    def __init__(self, bat_path, work_dir):
        super().__init__()
        self.bat_path = bat_path
        self.work_dir = work_dir
        self.process = None
        self.is_running = True

    def run(self):
        try:
            self.log_signal.emit(f"🚀 正在启动: {self.bat_path} ...\n")

            # === 修改点 1: 增加 stdin=subprocess.PIPE ===
            # 这样我们才能向进程发送数据
            self.process = subprocess.Popen(
                self.bat_path,
                shell=True,
                cwd=self.work_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.PIPE,  # <--- 关键：允许输入
                text=True,
                encoding='utf-8',
                errors='replace',
                bufsize=1  # 行缓冲
            )

            # 实时读取输出
            while self.is_running:
                if self.process.stdout:
                    line = self.process.stdout.readline()
                    if not line and self.process.poll() is not None:
                        break
                    if line:
                        self.log_signal.emit(line.strip())

            # 任务结束
            return_code = self.process.poll()
            if return_code == 0:
                self.log_signal.emit("\n✅ 脚本执行完毕。")
            else:
                self.log_signal.emit(f"\n⚠️ 脚本退出 (代码 {return_code})")

        except Exception as e:
            self.log_signal.emit(f"\n❌ 执行出错: {str(e)}")
        finally:
            self.finished_signal.emit()

    def write_input(self, text):
        """
        === 修改点 2: 向正在运行的进程发送指令 ===
        """
        if self.process and self.process.stdin:
            try:
                # 写入文本并加换行符 (模拟回车)
                self.process.stdin.write(text + "\n")
                self.process.stdin.flush()  # 强制刷新缓冲区
                self.log_signal.emit(f">>> 发送指令: {text}")  # 在日志里回显一下
            except Exception as e:
                self.log_signal.emit(f"❌ 发送失败: {e}")

    def stop(self):
        """强制停止"""
        self.is_running = False
        if self.process:
            self.log_signal.emit("\n🛑 正在强制停止进程...")
            subprocess.run(f"taskkill /F /T /PID {self.process.pid}", shell=True)
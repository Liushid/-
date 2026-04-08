import os
import subprocess
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
                             QTextEdit, QLabel, QMessageBox, QGroupBox, QLineEdit)
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QFont, QTextCursor


class ScriptWorker(QThread):
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(bool)

    def __init__(self, cmd, cwd):
        super().__init__()
        self.cmd = cmd
        self.cwd = cwd
        self.process = None
        self.is_running = True

    def run(self):
        try:
            self.process = subprocess.Popen(
                self.cmd,
                cwd=self.cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding='utf-8',
                bufsize=1,
                creationflags=subprocess.CREATE_NO_WINDOW
            )

            while self.is_running:
                line = self.process.stdout.readline()
                if not line and self.process.poll() is not None:
                    break
                if line:
                    self.log_signal.emit(line.strip())

            self.process.wait()
            success = self.process.returncode == 0
            self.finished_signal.emit(success)

        except Exception as e:
            self.log_signal.emit(f"\n❌ 进程执行异常: {str(e)}")
            self.finished_signal.emit(False)

    def stop(self):
        self.is_running = False
        if self.process:
            self.process.kill()
            self.log_signal.emit("\n🛑 任务已被强制停止。")


class TrainingWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("🧠 GPT-SoVITS 语音训练流水线控制站")
        self.resize(1000, 650)

        # --- 👑 核心路径配置 ---
        self.gpt_dir = r"D:\Learn\GPT-SoVITS-v2pro-20250604-nvidia50"
        self.python_exe = os.path.join(self.gpt_dir, "runtime", "python.exe")

        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout(self)
        left_box = QVBoxLayout()

        group_info = QGroupBox("1. 角色配置")
        info_layout = QVBoxLayout()
        self.edit_role = QLineEdit()
        self.edit_role.setPlaceholderText("请输入角色文件夹名 (如: losl_1)")
        info_layout.addWidget(QLabel("设定训练角色名 (需与文件夹名一致):"))
        info_layout.addWidget(self.edit_role)
        group_info.setLayout(info_layout)
        left_box.addWidget(group_info)

        group_flow = QGroupBox("2. 训练流水线 (按顺序点击)")
        flow_layout = QVBoxLayout()

        self.btn_step1 = QPushButton("Step 1: 原始音频切分")
        self.btn_step2 = QPushButton("Step 2: ASR 自动标注")
        self.btn_step3 = QPushButton("Step 3: 语义特征提取")
        self.btn_step4 = QPushButton("Step 4: 模型微调训练")

        self.btn_step1.clicked.connect(lambda: self.execute_task("step1"))
        self.btn_step2.clicked.connect(lambda: self.execute_task("step2"))
        self.btn_step3.clicked.connect(lambda: self.execute_task("step3"))
        self.btn_step4.clicked.connect(lambda: self.execute_task("step4"))

        buttons = [self.btn_step1, self.btn_step2, self.btn_step3, self.btn_step4]
        for btn in buttons:
            btn.setMinimumHeight(45)
            btn.setStyleSheet("QPushButton { text-align: left; padding-left: 15px; font-weight: bold; }")
            flow_layout.addWidget(btn)
        group_flow.setLayout(flow_layout)
        left_box.addWidget(group_flow)

        self.btn_stop = QPushButton("🛑 终止当前进程")
        self.btn_stop.setStyleSheet("background-color: #c0392b; color: white; font-weight: bold;")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self.stop_task)
        left_box.addWidget(self.btn_stop)
        left_box.addStretch()

        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setStyleSheet(
            "background-color: #0c0c0c; color: #00ff00; font-family: 'Consolas', monospace; font-size: 10pt;")
        self.log_area.append(">>> 系统初始化完毕，等待任务启动...")

        layout.addLayout(left_box, 1)
        layout.addWidget(self.log_area, 2)

    def execute_task(self, step):
        role = self.edit_role.text().strip()
        if not role:
            QMessageBox.warning(self, "错误", "必须先输入角色名称！")
            return

        project_root = os.getcwd().replace('\\', '/')
        raw_audio_dir = os.path.join(project_root, "training_data", role).replace('\\', '/')
        exp_dir = os.path.join(self.gpt_dir, "logs", role).replace('\\', '/')

        if step == "step1":
            if not os.path.exists(raw_audio_dir):
                self.log_area.append(f"\n❌ [拦截] 找不到角色文件夹！\n期望路径: {raw_audio_dir}")
                self.log_area.moveCursor(QTextCursor.MoveOperation.End)
                return
            has_wav = any(f.lower().endswith('.wav') for f in os.listdir(raw_audio_dir))
            if not has_wav:
                self.log_area.append(f"\n❌ [拦截] 文件夹存在，但里面没有找到 .wav 音频文件！")
                self.log_area.moveCursor(QTextCursor.MoveOperation.End)
                return

        cmd = []
        work_dir = self.gpt_dir

        if step == "step1":
            cmd = [
                self.python_exe, "tools/slice_audio.py",
                raw_audio_dir, f"{exp_dir}/0-raw",
                "-34", "4000", "300", "10", "500", "0.9", "0.25", "0", "1"
            ]

        elif step == "step2":
            cmd = [
                self.python_exe, "tools/asr/funasr_asr.py",
                "-i", f"{exp_dir}/0-raw",
                "-o", f"{exp_dir}/2-asr"
            ]

        elif step == "step3":
            # 🚀 绝杀版：底层调用 + 多进程后缀自动合并
            bridge_py = os.path.join(project_root, "run_step3.py").replace('\\', '/')
            asr_dir = f"{exp_dir}/2-asr"
            wav_dir = f"{exp_dir}/0-raw"
            gpt_dir_forward = self.gpt_dir.replace('\\', '/')

            with open(bridge_py, "w", encoding="utf-8") as f:
                f.write(f'''import os, subprocess, glob, sys, shutil
python_exe = r"{self.python_exe}"
exp_name = "{role}"
asr_dir = r"{asr_dir}"
wav_dir = r"{wav_dir}"
opt_dir = r"{exp_dir}"
gpt_dir = r"{gpt_dir_forward}"

os.makedirs(opt_dir, exist_ok=True)

list_files = glob.glob(f"{{asr_dir}}/*.list")
if not list_files:
    print("❌ 找不到 ASR 生成的 .list 文件，请确认 Step 2 是否已成功。")
    sys.exit(1)
list_path = list_files[0]

env = os.environ.copy()
env.update({{
    "exp_name": exp_name,
    "inp_text": list_path,
    "inp_wav_dir": wav_dir,
    "opt_dir": opt_dir,
    "i_part": "0",
    "all_parts": "1",
    "is_half": "True",
    "bert_pretrained_dir": "GPT_SoVITS/pretrained_models/chinese-roberta-wwm-ext-large",
    "cnhubert_base_dir": "GPT_SoVITS/pretrained_models/chinese-hubert-base",
    "pretrained_s2G": "GPT_SoVITS/pretrained_models/gsv-v2final-pretrained/s2G2333k.pth",
    "s2config_path": "GPT_SoVITS/configs/s2.json",
    "version": "v2Pro"
}})

scripts = [
    ("1/3 文本分词", "GPT_SoVITS/prepare_datasets/1-get-text.py"),
    ("2/3 SSL特征提取", "GPT_SoVITS/prepare_datasets/2-get-hubert-wav32k.py"),
    ("3/3 语义Token提取", "GPT_SoVITS/prepare_datasets/3-get-semantic.py")
]

for name, script in scripts:
    print(f"\\n---> 开始执行: {{name}}")
    result = subprocess.run([python_exe, script], cwd=gpt_dir, env=env)
    if result.returncode != 0:
        print(f"❌ {{name}} 执行失败！")
        sys.exit(1)

# ===================================================
# 💡 核心修复：抹平多进程产生的分块文件后缀 (-0)
# ===================================================
print("\\n---> 正在处理输出文件，去除分块后缀...")
file2_part = os.path.join(opt_dir, "2-name2text-0.txt")
file2_full = os.path.join(opt_dir, "2-name2text.txt")
if os.path.exists(file2_part):
    shutil.copy2(file2_part, file2_full)
    print("✔️ 已成功修复: 2-name2text.txt")

file6_part = os.path.join(opt_dir, "6-name2semantic-0.tsv")
file6_full = os.path.join(opt_dir, "6-name2semantic.tsv")
if os.path.exists(file6_part):
    shutil.copy2(file6_part, file6_full)
    print("✔️ 已成功修复: 6-name2semantic.tsv")

print("\\n===========================================")
print("✅ 特征提取代码执行完毕！正在进行文件自检...")
check_files = ["2-name2text.txt", "6-name2semantic.tsv"]
all_passed = True
for cf in check_files:
    path = os.path.join(opt_dir, cf)
    if os.path.exists(path):
        print(f"✔️ 完美命中关键文件: {{cf}}")
    else:
        print(f"❌ 严重警告: 依然找不到 {{cf}}，请检查是否有报错。")
        all_passed = False

if all_passed:
    print("🎉 一键三连完美竣工！由于修复了后缀Bug，现在可以去网页放心训练了。")
else:
    print("⚠️ 文件自检未通过。")
print("===========================================")
''')
            cmd = [self.python_exe, bridge_py]
            work_dir = project_root

        elif step == "step4":
            self.log_area.append("\n=======================================================")
            self.log_area.append("🛑 [系统安全机制启动] Step 4 微调训练拦截！")
            self.log_area.append("👉 为保证绝对的安全与稳定性，避免显存不足导致系统崩溃：")
            self.log_area.append("👉 请关闭当前训练窗口，点击主界面左上角的【🚀 启动语音后台】按钮。")
            self.log_area.append("👉 在弹出的浏览器网页中，进入【1B-微调训练】面板。")
            self.log_area.append("👉 填入您的角色名，直接点击【开启SoVITS训练】和【开启GPT训练】！")
            self.log_area.append("=======================================================")
            self.log_area.moveCursor(QTextCursor.MoveOperation.End)
            return

        if not cmd: return

        self.log_area.append(f"\n========================================")
        self.log_area.append(f"🚀 [任务启动] 执行 {step}...")
        self.log_area.append(f"📂 角色名: {role}")
        self.log_area.append(f"========================================")

        self.btn_stop.setEnabled(True)
        for btn in [self.btn_step1, self.btn_step2, self.btn_step3, self.btn_step4]:
            btn.setEnabled(False)

        self.worker = ScriptWorker(cmd, work_dir)
        self.worker.log_signal.connect(self.update_log)
        self.worker.finished_signal.connect(self.on_finished)
        self.worker.start()

    def update_log(self, text):
        self.log_area.append(text)
        self.log_area.moveCursor(QTextCursor.MoveOperation.End)

    def on_finished(self, success):
        self.btn_stop.setEnabled(False)
        for btn in [self.btn_step1, self.btn_step2, self.btn_step3, self.btn_step4]:
            btn.setEnabled(True)

        status = "✅ 成功完成" if success else "❌ 执行失败或被终止"
        self.log_area.append(f"\n>>> 任务结束状态: {status}")
        self.log_area.moveCursor(QTextCursor.MoveOperation.End)

    def stop_task(self):
        if hasattr(self, 'worker') and self.worker.isRunning():
            self.worker.stop()
            self.log_area.append("\n⚠️ 正在发送强行终止信号...")
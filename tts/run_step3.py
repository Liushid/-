import os, subprocess, glob, sys, shutil
python_exe = r"D:\Learn\GPT-SoVITS-v2pro-20250604-nvidia50\runtime\python.exe"
exp_name = "losl_1"
asr_dir = r"D:/Learn/GPT-SoVITS-v2pro-20250604-nvidia50/logs/losl_1/2-asr"
wav_dir = r"D:/Learn/GPT-SoVITS-v2pro-20250604-nvidia50/logs/losl_1/0-raw"
opt_dir = r"D:/Learn/GPT-SoVITS-v2pro-20250604-nvidia50/logs/losl_1"
gpt_dir = r"D:/Learn/GPT-SoVITS-v2pro-20250604-nvidia50"

os.makedirs(opt_dir, exist_ok=True)

list_files = glob.glob(f"{asr_dir}/*.list")
if not list_files:
    print("❌ 找不到 ASR 生成的 .list 文件，请确认 Step 2 是否已成功。")
    sys.exit(1)
list_path = list_files[0]

env = os.environ.copy()
env.update({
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
})

scripts = [
    ("1/3 文本分词", "GPT_SoVITS/prepare_datasets/1-get-text.py"),
    ("2/3 SSL特征提取", "GPT_SoVITS/prepare_datasets/2-get-hubert-wav32k.py"),
    ("3/3 语义Token提取", "GPT_SoVITS/prepare_datasets/3-get-semantic.py")
]

for name, script in scripts:
    print(f"\n---> 开始执行: {name}")
    result = subprocess.run([python_exe, script], cwd=gpt_dir, env=env)
    if result.returncode != 0:
        print(f"❌ {name} 执行失败！")
        sys.exit(1)

# ===================================================
# 💡 核心修复：抹平多进程产生的分块文件后缀 (-0)
# ===================================================
print("\n---> 正在处理输出文件，去除分块后缀...")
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

print("\n===========================================")
print("✅ 特征提取代码执行完毕！正在进行文件自检...")
check_files = ["2-name2text.txt", "6-name2semantic.tsv"]
all_passed = True
for cf in check_files:
    path = os.path.join(opt_dir, cf)
    if os.path.exists(path):
        print(f"✔️ 完美命中关键文件: {cf}")
    else:
        print(f"❌ 严重警告: 依然找不到 {cf}，请检查是否有报错。")
        all_passed = False

if all_passed:
    print("🎉 一键三连完美竣工！由于修复了后缀Bug，现在可以去网页放心训练了。")
else:
    print("⚠️ 文件自检未通过。")
print("===========================================")

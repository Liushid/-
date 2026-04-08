import os
import time
import requests
import glob
from PyQt6.QtCore import QThread, pyqtSignal
#角色与模型的映射字典
VOICE_MODELS = {
    # 角色1：losl【微调模式】
    "losl": {
        "gpt_path": r"D:\Learn\GPT-SoVITS-v2pro-20250604-nvidia50\GPT_weights_v2Pro\losl_1-e15.ckpt",
        "sovits_path": r"D:\Learn\GPT-SoVITS-v2pro-20250604-nvidia50\SoVITS_weights_v2Pro\losl_1_e4_s5104.pth",
        "ref_audio": r"D:\Learn\PrisonBroadcastSystem\assets\refs\losl_1.wav",
        "ref_text": "也就是说，如果这把武器的确是和之前走私案的赃物一并流入枫丹的，那么我们很可能遗漏了一位嫌疑犯",
        "ref_lang": "zh"
    },
    # 角色2：nwlt【Zero-Shot模式】
    "nwlt": {
        "gpt_path": "",
        "sovits_path": "",
        "ref_audio": r"D:\Learn\PrisonBroadcastSystem\assets\refs\nwlt.wav",
        "ref_text": "论口感的话，果酒湖的水温暖，轻策庄的水抒情，柑田村的水平静",
        "ref_lang": "zh"
    }
}


class TTSWorker(QThread):
    finished_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)

    def __init__(self, text, character="losl", speed=1.0):
        super().__init__()
        self.text = text
        self.character = character
        self.speed = speed
        self.api_url = "http://127.0.0.1:9880"
        self.gpt_dir = r"D:\Learn\GPT-SoVITS-v2pro-20250604-nvidia50"

    def run(self):
        config = VOICE_MODELS.get(self.character)
        if not config:
            self.error_signal.emit(f"❌ 找不到角色 [{self.character}] 的配置，请检查字典拼写！")
            return

        try:
            # ---------------------------------------------------------
            # 动作 A: 智能决策模型路径
            # ---------------------------------------------------------
            target_gpt = config.get("gpt_path", "")
            target_sovits = config.get("sovits_path", "")

            if not target_gpt or not target_sovits or not os.path.exists(target_gpt):
                print(f"\n🔍 角色 [{self.character}] 启动【Zero-Shot 仅音频推理模式】...")

                # 找v2Pro 文件夹，严格排除 s2D 鉴别器
                search_dirs = [
                    os.path.join(self.gpt_dir, "GPT_SoVITS", "pretrained_models", "v2Pro"),
                    os.path.join(self.gpt_dir, "GPT_SoVITS", "pretrained_models", "gsv-v2final-pretrained"),
                    os.path.join(self.gpt_dir, "GPT_SoVITS", "pretrained_models")
                ]

                found_base = False
                for d in search_dirs:
                    if os.path.exists(d):
                        ckpts = glob.glob(os.path.join(d, "*.ckpt"))
                        # 【绝杀防线】过滤掉所有名字里带有 s2D 的文件，确保只拿 s2G！
                        pths = [f for f in glob.glob(os.path.join(d, "*.pth")) if "s2D" not in f]

                        if ckpts and pths:
                            target_gpt = ckpts[0]
                            target_sovits = pths[0]
                            print(
                                f"✔️ 成功挂载正确底模！\nGPT: {os.path.basename(target_gpt)}\nSoVITS: {os.path.basename(target_sovits)}")
                            found_base = True
                            break

                if not found_base:
                    self.error_signal.emit("❌ 无法降级！找不到 GPT-SoVITS 的官方底模文件。")
                    return
            else:
                print(f"\n👑 角色 [{self.character}] 使用专属微调模型推理模式...")

            # ---------------------------------------------------------
            # 动作 B: 向后台发送“换脑”指令
            # ---------------------------------------------------------
            print("🔄 正在切换 GPT 语言模型...")
            res_gpt = requests.get(f"{self.api_url}/set_gpt_weights", params={"weights_path": target_gpt}, timeout=15)
            if res_gpt.status_code != 200:
                self.error_signal.emit(f"GPT模型切换失败！API 返回: {res_gpt.text}")
                return

            print("🔄 正在切换 SoVITS 声学模型...")
            res_sovits = requests.get(f"{self.api_url}/set_sovits_weights", params={"weights_path": target_sovits},
                                      timeout=15)
            if res_sovits.status_code != 200:
                self.error_signal.emit(f"SoVITS模型切换失败！API 返回: {res_sovits.text}")
                return

            # ---------------------------------------------------------
            # 动作 C: 请求生成语音 (/tts)
            # ---------------------------------------------------------
            print("模型已就绪，正在合成文本...")
            tts_url = f"{self.api_url}/tts"
            payload = {
                "text": self.text,
                "text_lang": config["ref_lang"],
                "ref_audio_path": config["ref_audio"],
                "prompt_text": config["ref_text"],
                "prompt_lang": config["ref_lang"]
            }

            response = requests.get(tts_url, params=payload, timeout=120)

            if response.status_code == 200:
                if 'audio' in response.headers.get('Content-Type', ''):
                    os.makedirs("output_audio", exist_ok=True)
                    out_path = os.path.join("output_audio", f"broadcast_{int(time.time())}.wav")
                    with open(out_path, "wb") as f:
                        f.write(response.content)
                    self.finished_signal.emit(out_path)
                else:
                    self.error_signal.emit(f"后台返回了非音频数据: {response.text}")
            else:
                try:
                    err_detail = response.json()
                except:
                    err_detail = response.text
                self.error_signal.emit(f"合成被拒绝 (错误码 400)！\nAPI 真实的报错原因：\n{err_detail}")

        except requests.exceptions.ConnectionError:
            self.error_signal.emit("API 连接失败！请确认已启动语音后台。")
        except Exception as e:
            self.error_signal.emit(f"未知异常: {str(e)}")
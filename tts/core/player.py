import os
import time

# 屏蔽 pygame 启动时的欢迎信息
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"
import pygame


class AudioPlayer:
    def __init__(self):
        try:
            pygame.mixer.init()
            # 默认音量 1.0
            self.current_volume = 1.0
        except Exception as e:
            print(f"音频驱动初始化失败: {e}")

    def play(self, file_path):
        """播放音频文件"""
        try:
            if not os.path.exists(file_path):
                print(f"❌ 文件不存在: {file_path}")
                return

            # 加载音频
            pygame.mixer.music.load(file_path)

            # 关键：播放前应用当前音量
            pygame.mixer.music.set_volume(self.current_volume)

            # 开始播放
            pygame.mixer.music.play()

        except Exception as e:
            print(f"播放出错: {e}")

    def stop(self):
        """停止播放"""
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
            pygame.mixer.music.unload()

    def set_volume(self, volume_percent):
        """
        设置音量
        :param volume_percent: 0-100 的整数
        """
        # pygame 需要 0.0 到 1.0 的浮点数
        self.current_volume = volume_percent / 100.0

        # 如果正在播放或已初始化，立即应用
        if pygame.mixer.get_init():
            pygame.mixer.music.set_volume(self.current_volume)
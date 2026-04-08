# core/scheduler.py
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from PyQt6.QtCore import QObject, pyqtSignal
from core.database import get_db, BroadcastTask
from sqlalchemy import text


class SystemScheduler(QObject):
    # 定义一个信号：当任务触发时，把【播报内容】发送给主界面
    trigger_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        # 使用后台调度器，不会卡住界面
        self.scheduler = BackgroundScheduler()
        self.scheduler.start()
        print("⏰ 定时任务调度器已启动...")

    def load_tasks_from_db(self):
        """从数据库读取所有启用的任务，并添加到调度器"""
        self.scheduler.remove_all_jobs()  # 先清空，防止重复
        db = get_db()
        try:
            # 读取所有 is_active = 1 的任务
            # 注意：这里关联了 audio_library 表来获取具体的文本内容
            sql = text("""
                SELECT t.id, t.cron_exp, a.text_content 
                FROM broadcast_task t
                JOIN audio_library a ON t.audio_id = a.id
                WHERE t.is_active = 1
            """)
            tasks = db.execute(sql).fetchall()

            for task in tasks:
                task_id = str(task[0])
                cron_exp = task[1]
                content = task[2]

                try:
                    # 添加任务到调度器
                    # 格式说明：cron_exp 例子 "30 06 * * *" (每天6点30分)
                    self.scheduler.add_job(
                        self.emit_trigger,  # 时间到了执行这个函数
                        CronTrigger.from_crontab(cron_exp),
                        args=[content],  # 传参
                        id=task_id,
                        replace_existing=True
                    )
                    print(f"✅ 已加载任务 ID:{task_id} -> Cron: {cron_exp}")
                except Exception as e:
                    print(f"❌ 任务解析失败 ID:{task_id}: {e}")

        except Exception as e:
            print(f"读取任务失败: {e}")
        finally:
            db.close()

    def emit_trigger(self, content):
        """回调函数：时间到了，发射信号"""
        print(f"⏰ 定时任务触发: {content[:10]}...")
        self.trigger_signal.emit(content)
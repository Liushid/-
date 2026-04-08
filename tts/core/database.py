# core/database.py
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import datetime
import sys
import os

# 路径修正，确保能引用 config
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

Base = declarative_base()

# 1. 管理员模型
class Admin(Base):
    __tablename__ = 'admin'
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(32), unique=True, nullable=False)
    password = Column(String(64), nullable=False)
    role = Column(String(10), default='user')
    createtime = Column(DateTime, default=datetime.datetime.now)

# 2. 语料库模型
class AudioLibrary(Base):
    __tablename__ = 'audio_library'
    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(64), nullable=False)
    category = Column(String(32), default='日常')
    file_path = Column(String(255), nullable=False)
    text_content = Column(Text, nullable=False)
    duration = Column(Integer, default=0)

# 3. 定时任务模型
class BroadcastTask(Base):
    __tablename__ = 'broadcast_task'
    id = Column(Integer, primary_key=True, autoincrement=True)
    task_name = Column(String(64), nullable=False)
    cron_exp = Column(String(32), nullable=False)
    audio_id = Column(Integer, ForeignKey('audio_library.id')) # 关联语料库
    is_active = Column(Boolean, default=True)
    next_run = Column(DateTime)

# 4. 系统日志模型
class SystemLog(Base):
    __tablename__ = 'system_log'
    id = Column(Integer, primary_key=True, autoincrement=True)
    operator = Column(String(32), default='Admin')
    action_type = Column(String(16), default='即时播报')
    content = Column(Text)
    log_time = Column(DateTime, default=datetime.datetime.now)

# 初始化数据库连接
engine = create_engine(config.DB_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)

def get_db():
    """获取数据库会话"""
    return SessionLocal()
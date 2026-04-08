# core/style.py

# 智慧警务深色主题
DARK_THEME = """
/* 全局设定 */
QWidget {
    background-color: #f4f6f9;
    font-family: "Microsoft YaHei", "Segoe UI";
    color: #2c3e50;
}

/* 主窗口背景 */
QMainWindow {
    background-color: #f4f6f9;
}

/* 按钮通用样式 */
QPushButton {
    background-color: #ffffff;
    border: 1px solid #dcdfe6;
    border-radius: 4px;
    padding: 8px 15px;
    font-weight: bold;
    color: #606266;
}
QPushButton:hover {
    background-color: #ecf5ff;
    color: #409eff;
    border-color: #c6e2ff;
}
QPushButton:pressed {
    background-color: #d9ecff;
}

/* 重点按钮：立即播报 (绿色/蓝色) */
QPushButton[objectName="btn_broadcast"] {
    background-color: #2ecc71;
    color: white;
    border: none;
    font-size: 16px;
}
QPushButton[objectName="btn_broadcast"]:hover {
    background-color: #27ae60;
}

/* 紧急停止按钮 (红色) */
QPushButton[objectName="btn_stop"] {
    background-color: #e74c3c;
    color: white;
    border: none;
}

/* 表格样式 */
QTableWidget {
    background-color: white;
    border: 1px solid #e6e6e6;
    gridline-color: #f0f0f0;
    selection-background-color: #d6eaf8; /* 选中行颜色：淡蓝 */
    selection-color: #2c3e50;
    font-size: 13px;
}
QHeaderView::section {
    background-color: #34495e; /* 表头背景：深蓝 */
    color: white;
    padding: 8px;
    border: none;
    font-weight: bold;
}

/* 输入框 */
QLineEdit, QTextEdit {
    background-color: white;
    border: 1px solid #dcdfe6;
    border-radius: 4px;
    padding: 5px;
    selection-background-color: #409eff;
}
QLineEdit:focus, QTextEdit:focus {
    border: 1px solid #409eff;
}

/* 左侧标题 */
QLabel {
    font-size: 14px;
}
"""
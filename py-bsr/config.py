import torch

# 设备配置
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Using device: {device}")

# 数据库配置 
db_config_jol = {
    'host': '',  # 远程服务器
    'port': 3306,
    'user': '',
    'password': '',
    'database': ''
}

# bsr数据库配置 
db_config_bsr = {
    'host': '',
    'port': 3306,
    'user': '',
    'password': '',
    'database': ''
}

db_config_bsr_classic = {
    'host': '',
    'port': 3306,
    'user': '',
    'password': '',
    'database': ''
}

# 推荐参数
difficulty_factor = 100
recommendation_top_k = 10
coarse_filter_top_k = 50

# 模块阈值配置
WEAK_MODULE_THRESHOLD = 0.5      # 薄弱模块阈值 < 50%
MIDDLE_MODULE_THRESHOLD = 0.85   # 一般模块阈值 50%-85%
KNOWLEDGE_MASTERY_THRESHOLD = 0.85  # 知识点掌握阈值
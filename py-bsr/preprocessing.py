
from datetime import datetime, timedelta
import numpy as np
from sklearn.preprocessing import MinMaxScaler
from data_fetch import fetch_labels, fetch_modules, get_user_done_problem_ids  # 新增导入
from config import device, db_config_bsr  # 新增数据库配置导入
import pymysql

def get_user_problem_correctness(user_id):
    """从 user_problem_record 表获取用户做题的真实结果（is_correct）"""
    connection = None
    cursor = None
    try:
        connection = pymysql.connect(**db_config_bsr)
        cursor = connection.cursor(pymysql.cursors.DictCursor)
        query = """
            SELECT problem_id, is_correct 
            FROM user_problem_record 
            WHERE user_id = %s
        """
        cursor.execute(query, (user_id,))
        # 返回 {problem_id: is_correct} 字典，方便后续关联
        return {str(row['problem_id']): row['is_correct'] for row in cursor.fetchall()}
    except Exception as e:
        print(f"❌ 获取用户做题结果失败: {e}")
        return {}
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

def get_new_submissions(submissions, last_processed_time):
    """保留原有逻辑，无修改"""
    new_submissions = [
        submission for submission in submissions 
        if datetime.combine(submission['in_date'], datetime.min.time()) > last_processed_time
    ]
    return new_submissions

# preprocessing.py -> merge_data()
def merge_data(submissions, problem_pool, user_id):
    """修复：关联 user_problem_record，加入真实标签 is_correct"""
    # 1. 获取当前用户的做题真实结果
    user_correctness = get_user_problem_correctness(user_id)
    
    # 2. 原有逻辑：合并题目池数据
    if isinstance(problem_pool, tuple):
        problem_pool = list(problem_pool)
    problem_dict = {
        item.get('problem_id', item.get('id')): {
            'topic': item.get('topic', ''),
            'module': item.get('module', ''),
            'rating': item.get('rating', 500)
        } for item in problem_pool
    }
    
    merged_data = []
    completed_problems = set()
    for submission in submissions:
        problem_id = str(submission['problem_id'])  # 统一为字符串，避免类型不匹配
        if problem_id in problem_dict:
            problem_info = problem_dict[problem_id]
            submission['topic'] = problem_info['topic']
            submission['module'] = problem_info['module']
            submission['rating'] = problem_info['rating']
            
            # 3. 核心补充：加入真实标签 is_correct（无结果则过滤）
            submission['is_correct'] = user_correctness.get(problem_id)
            if submission['is_correct'] is None:  # 跳过未批改/无结果的记录
                continue
            
            merged_data.append(submission)
            completed_problems.add(problem_id)
    print(f"✅ 数据合并完成: {len(merged_data)}条有效记录（含真实标签）")
    return merged_data, completed_problems

def preprocess_data(submissions):
    """修复：保留真实标签 is_correct，作为模型训练的目标标签"""
    if not submissions:
        print("⚠️ 输入数据为空，使用默认特征")
        return get_default_features()
    
    features = []
    label_map = fetch_labels()
    ratings = []
    timestamps = []
    correct_labels = []  # 存储真实标签（单独列，避免与特征混淆）
    
    # 1. 提取基础特征+真实标签
    for submission in submissions:
        # 提取真实标签（True→1.0，False→0.0，适配BCELoss）
        is_correct = submission.get('is_correct')
        correct_labels.append(1.0 if is_correct else 0.0)
        
        # 原有特征提取逻辑
        rating = submission.get('rating', 500)
        ratings.append(rating)
        
        in_date = submission.get('in_date')
        if in_date:
            try:
                if isinstance(in_date, str):
                    submission_date = datetime.strptime(in_date, '%Y-%m-%d')
                else:
                    submission_date = in_date
                timestamp = datetime.combine(submission_date.date(), datetime.min.time()).timestamp()
            except:
                timestamp = datetime.now().timestamp()
        else:
            timestamp = datetime.now().timestamp()
        timestamps.append(timestamp)
    
    # 2. 特征归一化（原有逻辑不变）
    scaler = MinMaxScaler()
    ratings_norm = scaler.fit_transform(np.array(ratings).reshape(-1, 1)).flatten() if ratings else [0.5]*len(submissions)
    one_month_ago = (datetime.now() - timedelta(days=30)).date()
    
    # 3. 组装特征（最后一列加入真实标签，方便训练时提取）
    for idx, submission in enumerate(submissions):
        topic = submission.get('topic', '通用')
        topic_idx = label_map.get(topic, 50) / 104.0  # 归一化到0-1
        result = 1 if submission.get('result') == 4 else 0  # 原有提交结果标记
        rating = ratings_norm[idx] if idx < len(ratings_norm) else 0.5
        
        # 权重计算（原有逻辑不变）
        submission_date = submission.get('in_date')
        if submission_date:
            try:
                if isinstance(submission_date, str):
                    submission_date = datetime.strptime(submission_date, '%Y-%m-%d').date()
                elif isinstance(submission_date, datetime):
                    submission_date = submission_date.date()
                weight = 2 if submission_date >= one_month_ago else 1
            except:
                weight = 1
        else:
            weight = 1
        
        # 核心：特征列表最后一列加入真实标签（correct_labels[idx]）
        features.append([topic_idx, result, weight, rating, correct_labels[idx]])
    
    print(f"✅ 特征工程完成: {len(features)}条特征（含真实标签）")
    return features

def get_default_features():
    """默认特征（含默认标签，避免无数据时崩溃）"""
    return [
        [0.3, 1, 1, 0.3, 1.0],  # 最后一列1.0=默认AC标签
        [0.5, 0, 1, 0.5, 0.0],  # 最后一列0.0=默认未AC标签
        [0.7, 1, 1, 0.7, 1.0]
    ]

__all__ = ['get_new_submissions', 'merge_data', 'preprocess_data', 'get_default_features']
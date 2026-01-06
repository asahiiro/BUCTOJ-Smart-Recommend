import pymysql
from config import db_config_jol, db_config_bsr, db_config_bsr_classic
import random
from datetime import datetime, timedelta

def fetch_user_data(user_id):
    """获取用户提交数据和积分 - 入口函数（保留原有逻辑）"""
    return fetch_real_user_data(user_id)

def fetch_real_user_data(user_id):
    """修复：拆分跨库查询，避免用jol连接访问bsr表"""
    try:
        # 第一步：从jol库查用户提交记录（仅查jol内的字段）
        jol_conn = pymysql.connect(**db_config_jol)
        jol_cursor = jol_conn.cursor(pymysql.cursors.DictCursor)
        print(f"🔍 查找真实用户 {user_id} 的数据...")
        
        # 1. 检查用户是否存在（仅查jol.solution）
        jol_cursor.execute("SELECT COUNT(*) as count FROM solution WHERE user_id = %s", (user_id,))
        user_exists = jol_cursor.fetchone()['count'] > 0
        
        if not user_exists:
            # （保留原有用户替换逻辑，仅操作jol库）
            jol_cursor.execute("""
                SELECT DISTINCT user_id FROM solution 
                WHERE user_id LIKE %s 
                LIMIT 5
            """, (f"%{user_id}%",))
            similar_users = jol_cursor.fetchall()
            
            if similar_users:
                user_id = similar_users[0]['user_id']
                print(f"🔄 使用用户 {user_id} 代替")
            else:
                jol_cursor.execute("""
                    SELECT user_id FROM solution 
                    GROUP BY user_id 
                    ORDER BY COUNT(*) DESC 
                    LIMIT 1
                """)
                active_user = jol_cursor.fetchone()
                if active_user:
                    user_id = active_user['user_id']
                    print(f"🔄 使用活跃用户 {user_id} 代替")
                else:
                    raise Exception("数据库中没有任何用户提交记录")
        
        # 2. 查jol的用户提交（仅jol库字段，不关联bsr）
        jol_cursor.execute("""
            SELECT 
                s.solution_id,
                s.problem_id,
                s.user_id,
                s.in_date,
                s.result,
                s.time,
                s.memory,
                s.pass_rate
            FROM solution s
            WHERE s.user_id = %s
            ORDER BY s.in_date DESC 
        """, (user_id,))
        user_submissions = jol_cursor.fetchall()
        jol_cursor.close()
        jol_conn.close()
        
        # 第二步：从bsr库查题目信息（用bsr的连接）
        bsr_conn = pymysql.connect(**db_config_bsr)
        bsr_cursor = bsr_conn.cursor(pymysql.cursors.DictCursor)
        
        # 提取所有需要查的problem_id，批量查询（提升性能）
        problem_ids = [str(sub['problem_id']) for sub in user_submissions]
        if problem_ids:
            placeholders = ','.join(['%s'] * len(problem_ids))
            bsr_cursor.execute(f"""
                SELECT 
                    p.problem_id,
                    COALESCE(p.rating, 1000) as problem_rating,
                    COALESCE(t.topic_name, '通用') as topic,
                    COALESCE(m.module_name, '基础算法') as module
                FROM problem_pool p
                LEFT JOIN bsr.topic_label t ON p.topic_id = t.topic_id
                LEFT JOIN bsr.module_label m ON p.module_id = m.module_id
                WHERE p.problem_id IN ({placeholders})
            """, problem_ids)
            problem_info = {str(row['problem_id']): row for row in bsr_cursor.fetchall()}
        else:
            problem_info = {}
        
        # 合并数据（补充bsr的题目信息）
        merged_submissions = []
        for sub in user_submissions:
            pid_str = str(sub['problem_id'])
            merged_sub = sub.copy()
            # 补充bsr的题目信息，无则用默认值
            merged_sub['problem_rating'] = problem_info.get(pid_str, {}).get('problem_rating', 1000)
            merged_sub['topic'] = problem_info.get(pid_str, {}).get('topic', '通用')
            merged_sub['module'] = problem_info.get(pid_str, {}).get('module', '基础算法')
            merged_submissions.append(merged_sub)
        
        bsr_cursor.close()
        bsr_conn.close()
        
        # 计算积分（保留原有逻辑）
        user_score = calculate_real_user_score(merged_submissions)
        
        print(f"✅ 获取到真实用户 {user_id} 的数据: {len(merged_submissions)}条提交, 积分: {user_score}")
        return merged_submissions, user_score
        
    except pymysql.err.OperationalError as e:
        if e.args[0] == 1142:  # 权限错误
            print(f"❌ 数据库权限错误：{e}，请联系DBA授予gjr用户bsr.problem_pool的SELECT权限")
        else:
            print(f"❌ 数据库连接/操作错误：{e}")
        return get_mock_user_data(user_id), 500
    except Exception as e:
        print(f"❌ 未知错误：{e}")
        import traceback
        traceback.print_exc()
        return get_mock_user_data(user_id), 500
    
def calculate_real_user_score(submissions):
    """基于真实题目难度计算用户积分 - 完全保留你的定制逻辑"""
    if not submissions:
        return 500
    
    total_difficulty = 0
    ac_count = 0
    total_submissions = len(submissions)
    
    for submission in submissions:
        problem_rating = submission.get('problem_rating', 1000)
        result = submission.get('result')
        
        if result == 4:  # AC
            ac_count += 1
            total_difficulty += problem_rating
            
            # 你的定制奖励规则：高通过率+快速解题加分
            pass_rate = submission.get('pass_rate', 0.0)
            time_used = submission.get('time', 0)
            
            if pass_rate > 0.9:
                total_difficulty += 100  # 高通过率奖励
            if time_used > 0 and time_used < 100:
                total_difficulty += 50   # 快速解题奖励
    
    ac_rate = ac_count / total_submissions if total_submissions > 0 else 0
    
    # 你的积分计算核心公式
    if ac_count > 0:
        avg_difficulty = total_difficulty / ac_count
    else:
        avg_difficulty = 1000
    
    base_score = 500
    difficulty_score = avg_difficulty * 0.3
    ac_bonus = ac_rate * 500
    
    final_score = base_score + difficulty_score + ac_bonus
    return min(2500, int(final_score))

def get_mock_user_data(user_id):
    """生成模拟用户数据 - 保留降级功能"""
    mock_data = [
        {
            'problem_id': '1001',
            'result': 4,  # AC
            'in_date': '2024-10-01',
            'topic': '数组',
            'module': '基础算法',
            'problem_rating': 800
        },
        {
            'problem_id': '1002', 
            'result': 4,
            'in_date': '2024-10-02',
            'topic': '字符串',
            'module': '基础算法', 
            'problem_rating': 900
        },
        {
            'problem_id': '1003',
            'result': 6,  # WA
            'in_date': '2024-10-03', 
            'topic': '动态规划',
            'module': '进阶算法',
            'problem_rating': 1200
        }
    ]
    print(f"🔄 使用模拟数据 for 用户 {user_id}")
    return mock_data

def fetch_problem_pool():
    """获取普通题目池 - 入口函数（保留原有逻辑）"""
    return fetch_real_problem_pool()

def fetch_real_problem_pool():
    """获取真实题目数据 - 核心修复：删除sub_topic，关联标签表转ID为名称"""
    try:
        connection = pymysql.connect(**db_config_bsr)
        cursor = connection.cursor(pymysql.cursors.DictCursor)
        
        # 核心修复：添加 p.title 字段查询
        query = """
            SELECT 
                p.problem_id,
                p.title,  -- 新增：获取题目标题
                t.topic_name AS topic,    -- 子模块真实名称（如“背包 DP”）
                m.module_name AS module,  -- 大模块真实名称（如“动态规划”）
                p.rating,
                p.type_idx  -- 保留题目类型描述（表中如有该字段，无则删除此列）
            FROM problem_pool p
            LEFT JOIN bsr.topic_label t ON p.topic_id = t.topic_id  -- 子模块ID→名称
            LEFT JOIN bsr.module_label m ON p.module_id = m.module_id  -- 大模块ID→名称
            WHERE p.rating IS NOT NULL
            ORDER BY p.problem_id 
        """
        cursor.execute(query)
        problems = cursor.fetchall()
        
        cursor.close()
        connection.close()
        
        # 2. 转换题目格式（保留title字段）
        converted_problems = []
        for problem in problems:
            converted_problems.append({
                'id': str(problem['problem_id']),
                'title': problem['title'],  # 保留title字段
                'topic': problem['topic'] or '通用',
                'module': problem['module'] or '基础算法',
                'rating': problem['rating'],
            })
        
        # 3. 日志与降级处理
        if converted_problems:
            min_rating = min(p['rating'] for p in converted_problems)
            max_rating = max(p['rating'] for p in converted_problems)
            print(f"✅ 获取到真实题目: {len(converted_problems)}道")
            print(f"   难度范围: {min_rating}-{max_rating}")
        else:
            print("⚠️ 真实题目数据为空，使用模拟题目数据")
            converted_problems = get_mock_problems()
        
        return converted_problems
        
    except Exception as e:
        print(f"❌ 获取真实题目失败: {e}")
        import traceback
        traceback.print_exc()
        return get_mock_problems()

def get_mock_problems():
    """生成模拟题目数据 - 保留降级功能"""
    mock_problems = []
    topics = ['数组', '字符串', '动态规划', '树', '图', '哈希表', '排序', '搜索']
    
    for i in range(50):
        topic = topics[i % len(topics)]
        mock_problems.append({
            'id': f'{1000 + i}',
            'topic': topic,
            'module': topic,
            'rating': 500 + (i % 10) * 100  # 500-1400难度分布
        })
    
    print("🔄 使用模拟题目数据")
    return mock_problems

def fetch_classic_problems():
    """获取经典题目 - 保留原有逻辑，无修改"""
    try:
        connection = pymysql.connect(**db_config_bsr)
        cursor = connection.cursor(pymysql.cursors.DictCursor)
        
        query = """
            SELECT 
                problem_id,
                title,
                difficulty_rating as rating,
                topic,
                module,
                classic_level,
                teaching_value
            FROM classic_problems 
            WHERE is_active = TRUE
            ORDER BY classic_level DESC
        """
        cursor.execute(query)
        classic_problems = cursor.fetchall()
        
        cursor.close()
        connection.close()
        
        # 转换格式
        converted_problems = []
        for problem in classic_problems:
            converted_problems.append({
                'problem_id': str(problem['problem_id']),
                'title': problem['title'],
                'rating': problem['rating'],
                'topic': problem['topic'],
                'module': problem['module'],
                'classic_level': problem['classic_level'],
                'teaching_value': float(problem['teaching_value']),
            })
        
        if converted_problems:
            min_rating = min(p['rating'] for p in converted_problems)
            max_rating = max(p['rating'] for p in converted_problems)
            print(f"✅ 获取到经典题目: {len(converted_problems)}道")
            print(f"   难度范围: {min_rating}-{max_rating}")
        else:
            print("⚠️ 经典题目数据为空")
        
        return converted_problems
        
    except Exception as e:
        print(f"❌ 获取经典题目失败: {e}")
        return []

def fetch_labels():
    """获取子模块标签映射 - 修复：从标签表正确获取，避免默认值"""
    try:
        connection = pymysql.connect(**db_config_bsr)
        cursor = connection.cursor(pymysql.cursors.DictCursor)
        # 查真实标签表：topic_id→topic_name 映射
        query = "SELECT topic_id AS id, topic_name AS topic FROM topic_label"
        cursor.execute(query)
        data = cursor.fetchall()
        cursor.close()
        connection.close()
        return {item['topic']: item['id'] for item in data}
    except Exception as e:
        print(f"❌ 获取标签映射失败: {e}")
        # 降级默认值（仅当标签表查询失败时使用）
        return {
            '哈希表': 1, '排序': 2, '树': 3, '动态规划': 4, '图论': 5,
            '字符串': 6, '数组': 7, '数学': 8, '模拟': 9, '递归': 10
        }

def fetch_modules():
    """获取大模块标签映射 - 修复：从标签表正确获取，避免默认值"""
    try:
        connection = pymysql.connect(**db_config_bsr)
        cursor = connection.cursor(pymysql.cursors.DictCursor)
        # 查真实标签表：module_id→module_name 映射
        query = "SELECT module_id AS id, module_name AS module FROM module_label"
        cursor.execute(query)
        data = cursor.fetchall()
        cursor.close()
        connection.close()
        return {item['module']: item['id'] for item in data}
    except Exception as e:
        print(f"❌ 获取模块映射失败: {e}")
        # 降级默认值（仅当标签表查询失败时使用）
        return {
            '哈希表': 1, '排序': 2, '树': 3, '动态规划': 4, '图论': 5,
            '字符串': 6, '数组': 7, '数学': 8, '模拟': 9, '递归': 10
        }

def get_enhanced_mock_user_data(user_id):
    """增强模拟用户数据 - 保留原有功能"""
    topics = ['数组', '字符串', '动态规划', '树', '哈希表', '排序', '搜索', '递归', '图', '堆']
    modules = ['基础算法', '数据结构', '进阶算法', '技巧算法']
    
    mock_data = []
    base_date = datetime.now() - timedelta(days=30)
    
    for i in range(25):
        topic = topics[i % len(topics)]
        module = modules[i % len(modules)]
        
        mock_data.append({
            'problem_id': f'{1000 + (i % 15)}',
            'result': 4 if random.random() > 0.25 else 6,  # 75% AC率
            'in_date': (base_date + timedelta(days=i)).strftime('%Y-%m-%d'),
            'topic': topic,
            'module': module,
            'problem_rating': 600 + (i % 10) * 100  # 600-1500难度
        })
    
    return mock_data

def get_enhanced_mock_problems():
    """增强模拟题目数据 - 保留原有功能"""
    topics = ['数组', '字符串', '动态规划', '树', '图', '哈希表', '排序', '搜索', '递归', '回溯', '贪心', '数学']
    modules = ['基础算法', '数据结构', '进阶算法', '技巧算法']
    
    mock_problems = []
    for i in range(50):
        topic = topics[i % len(topics)]
        module = modules[i % len(modules)]
        
        mock_problems.append({
            'id': f'{1000 + i}',
            'title': f'{topic}问题-{i+1}',
            'topic': topic,
            'module': module,
            'rating': 500 + (i % 15) * 70  # 500-1550难度
        })
    
    return mock_problems

def sync_jol_user_to_local(user_id):
    """适配jol库：仅同步数字学号（char型），过滤非数字user_id（如liuyong）"""
    try:
        # 前置校验：传入的user_id必须是数字（学号），否则直接返回失败
        if not str(user_id).isdigit():
            print(f"❌ 传入的用户ID{user_id}不是数字学号，无需同步")
            return False
        
        # 1. 连接jol库，将数字学号转为字符串（匹配char型user_id）
        jol_user_id_str = str(user_id)
        jol_conn = pymysql.connect(**db_config_jol)
        jol_cursor = jol_conn.cursor(pymysql.cursors.DictCursor)
        
        # 2. 校验jol库中是否存在该数字学号的提交记录（过滤liuyong等非数字）
        jol_cursor.execute("""
            SELECT COUNT(*) AS count FROM solution 
            WHERE user_id = %s AND user_id REGEXP '^[0-9]+$'  -- 仅匹配纯数字user_id
        """, (jol_user_id_str,))
        user_count = jol_cursor.fetchone()['count']
        
        if user_count == 0:
            print(f"❌ jol库中无数字学号{user_id}的提交记录（已过滤非数字数据）")
            jol_cursor.close()
            jol_conn.close()
            return False
        
        # 3. 构造用户信息（数字学号直接用）
        jol_user = {
            'user_id': user_id,  # 程序用的数字学号
            'username': f'学号{user_id}',  # 用户名：学号+数字
            'email': f'student_{user_id}@bsr.com'  # 学号专属邮箱
        }
        
        # 4. 同步到bsr.user表（解决外键约束）
        bsr_conn = pymysql.connect(**db_config_bsr)
        bsr_cursor = bsr_conn.cursor()
        
        # 密码加密（sha256，避免明文）
        import hashlib
        default_pwd = '123456'  # 初始默认密码
        encrypted_pwd = hashlib.sha256(default_pwd.encode()).hexdigest()
        create_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 存在则更新，不存在则插入
        query = """
            INSERT INTO user (user_id, user_name, password, email, create_time)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                user_name = %s,
                email = %s,
                create_time = %s
        """
        bsr_cursor.execute(query, (
            jol_user['user_id'], jol_user['username'], encrypted_pwd, jol_user['email'], create_time,
            jol_user['username'], jol_user['email'], create_time
        ))
        bsr_conn.commit()
        print(f"✅ 同步jol库数字学号{user_id}到本地user表成功（已过滤非数字数据）")
        
        # 关闭连接
        jol_cursor.close()
        jol_conn.close()
        bsr_cursor.close()
        bsr_conn.close()
        return True
    
    except Exception as e:
        print(f"❌ 同步用户失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
def sync_jol_submission_to_local(user_id):
    """修复：批量查重复ID，提升同步性能"""
    try:
        if not sync_jol_user_to_local(user_id):
            print(f"⚠️ 用户{user_id}同步失败，跳过提交记录同步")
            return False
        
        if not str(user_id).isdigit():
            print(f"❌ 用户ID{user_id}不是数字学号，跳过提交记录同步")
            return False
        
        # 1. 查询bsr的有效problem_id
        bsr_conn = pymysql.connect(**db_config_bsr)
        bsr_cursor = bsr_conn.cursor(pymysql.cursors.DictCursor)
        bsr_cursor.execute("SELECT problem_id FROM problem_pool")
        valid_problem_ids = {str(row['problem_id']) for row in bsr_cursor.fetchall()}
        
        # 2. 查jol的提交记录
        jol_conn = pymysql.connect(**db_config_jol)
        jol_cursor = jol_conn.cursor(pymysql.cursors.DictCursor)
        jol_cursor.execute("""
            SELECT problem_id, result, in_date AS submit_time 
            FROM solution 
            WHERE user_id = %s AND user_id REGEXP '^[0-9]+$'
        """, (str(user_id),))
        jol_submissions = jol_cursor.fetchall()
        if not jol_submissions:
            print(f"❌ jol库无数字学号{user_id}的提交记录")
            return False
        
        # 3. 批量提取需要插入的ID，并查重复
        valid_submissions = []
        pid_list = []
        for sub in jol_submissions:
            pid_str = str(sub['problem_id'])
            if pid_str not in valid_problem_ids:
                continue
            valid_submissions.append(sub)
            pid_list.append(pid_str)
        
        # 批量查重复ID（一次查询代替循环）
        duplicate_pids = set()
        if pid_list:
            placeholders = ','.join(['%s'] * len(pid_list))
            bsr_cursor.execute(f"""
                SELECT problem_id FROM user_problem_record
                WHERE user_id = %s AND problem_id IN ({placeholders})
            """, [user_id] + pid_list)
            duplicate_pids = {str(row['problem_id']) for row in bsr_cursor.fetchall()}
        
        # 4. 批量插入有效记录
        success_count = 0
        fail_count = 0
        duplicate_count = 0
        insert_sql = """
        INSERT INTO user_problem_record (user_id, problem_id, is_correct, submit_time)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
        is_correct = VALUES(is_correct),
        submit_time = VALUES(submit_time)
        """
        insert_data = []
        for sub in valid_submissions:
            pid_str = str(sub['problem_id'])
            if pid_str in duplicate_pids:
                duplicate_count += 1
                continue
            # 统一时间格式
            submit_time = sub['submit_time'].strftime('%Y-%m-%d %H:%M:%S') if isinstance(sub['submit_time'], datetime) else str(sub['submit_time'])
            is_correct = 1 if sub['result'] == 4 else 0
            insert_data.append((user_id, pid_str, is_correct, submit_time))
        
        # 批量执行插入
        if insert_data:
            bsr_cursor.executemany(insert_sql, insert_data)
            success_count = len(insert_data)
        bsr_conn.commit()
        
        print(f"✅ 同步完成：成功{success_count}条 | 无效problem_id{len(jol_submissions)-len(valid_submissions)}条 | 重复{duplicate_count}条")
        return True if success_count > 0 else False
        
    except Exception as e:
        print(f"❌ 同步历史提交记录失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def get_user_done_problem_ids(user_id):
    """修复：统一ID格式+过滤无效ID"""
    try:
        done_ids = set()  # 用set自动去重，提升效率
        
        # 1. 查本地bsr表
        bsr_conn = pymysql.connect(**db_config_bsr)
        bsr_cursor = bsr_conn.cursor()
        # 先查bsr的有效problem_id（避免无效ID干扰）
        bsr_cursor.execute("SELECT DISTINCT problem_id FROM problem_pool")
        valid_pids = {str(row[0]) for row in bsr_cursor.fetchall()}
        
        # 查用户已做ID并过滤
        bsr_cursor.execute("SELECT DISTINCT problem_id FROM user_problem_record WHERE user_id = %s", (user_id,))
        done_ids.update([str(row[0]) for row in bsr_cursor.fetchall() if str(row[0]) in valid_pids])
        bsr_cursor.close()
        bsr_conn.close()
        
        # 2. 查jol库（补充历史数据）
        jol_conn = pymysql.connect(**db_config_jol)
        jol_cursor = jol_conn.cursor()
        jol_cursor.execute("SELECT DISTINCT problem_id FROM solution WHERE user_id = %s", (user_id,))
        done_ids.update([str(row[0]) for row in jol_cursor.fetchall() if str(row[0]) in valid_pids])
        jol_cursor.close()
        jol_conn.close()
        
        return list(done_ids)
    except Exception as e:
        print(f"获取用户已完成题目ID失败: {e}")
        return []
    
# data_fetch.py 调整后的 get_latest_jol_submission_topic 函数
def get_latest_jol_submission_topic(user_id):
    """根据用户ID查询jol最近提交记录的nick（仅返回用户名）"""
    try:
        # 仅查询最新提交的nick（保留in_date用于排序，无需其他字段）
        jol_conn = pymysql.connect(**db_config_jol)
        jol_cursor = jol_conn.cursor(pymysql.cursors.DictCursor)
        jol_query = """
            SELECT nick
            FROM solution
            WHERE user_id = %s 
            ORDER BY in_date DESC
            LIMIT 1
        """
        jol_cursor.execute(jol_query, (str(user_id),))
        latest_jol_sub = jol_cursor.fetchone()
        
        # 关闭连接（无论是否有数据，都要关闭）
        jol_cursor.close()
        jol_conn.close()

        # 有记录则返回nick，无则返回None
        if latest_jol_sub:
            return latest_jol_sub['nick']  # 直接返回nick字符串
        return None

    except Exception as e:
        print(f"❌ 查询用户nick失败: {e}")
        return None
          
# 导出函数列表（确保其他文件能正确导入）
__all__ = [
    'fetch_user_data', 'fetch_real_user_data',
    'fetch_problem_pool', 'fetch_real_problem_pool',
    'fetch_classic_problems', 'fetch_labels', 'fetch_modules',
    'get_mock_user_data', 'get_mock_problems',
    'get_enhanced_mock_user_data', 'get_enhanced_mock_problems',
    'calculate_real_user_score','sync_jol_user_to_local','sync_jol_submission_to_local','get_latest_jol_submission_topic'
]
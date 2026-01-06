from datetime import datetime, timedelta
import pymysql
from config import db_config_bsr

def get_last_run_time(user_id):
    """获取最后运行时间、用户积分、难度区间（修复strptime类型错误）"""
    print(f"⏰ 获取用户{user_id}的最后运行时间")
    try:
        with pymysql.connect(**db_config_bsr) as connection:
            with connection.cursor(pymysql.cursors.DictCursor) as cursor:
                query = """
                    SELECT last_run_time, user_score, lower_bound, upper_bound 
                    FROM last_processed_time 
                    WHERE user_id = %s 
                    ORDER BY last_run_time DESC 
                    LIMIT 1
                """
                cursor.execute(query, (user_id,))
                result = cursor.fetchone()
                
                if result:
                    last_run_time_val = result['last_run_time']
                    if isinstance(last_run_time_val, datetime):
                        run_time = last_run_time_val
                    else:
                        run_time = datetime.strptime(str(last_run_time_val), '%Y-%m-%d %H:%M:%S')
                    return (
                        run_time,
                        result['user_score'],
                        result['lower_bound'],
                        result['upper_bound']
                    )
                else:
                    # 新用户默认值
                    return datetime.min, 500, 500, 600
    except Exception as e:
        print(f"❌ 获取最后运行时间失败: {e}")
        return datetime.min, 500, 500, 600

def insert_run_history(user_id, user_score, lower_bound, upper_bound):
    """插入/更新用户运行记录（修复datetime.now()错误）"""
    try:
        # 使用with语句自动管理连接和cursor，无需手动close/rollback
        with pymysql.connect(**db_config_bsr) as connection:
            with connection.cursor() as cursor:
                # 核心修复：datetime.now() 而非 datetime.datetime.now()（因导入方式统一）
                current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                query = """
                    INSERT INTO last_processed_time (user_id, last_run_time, user_score, lower_bound, upper_bound)
                    VALUES (%s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        last_run_time = %s,
                        user_score = %s,
                        lower_bound = %s,
                        upper_bound = %s
                """
                cursor.execute(query, (
                    user_id, current_time, user_score, lower_bound, upper_bound,
                    current_time, user_score, lower_bound, upper_bound
                ))
                connection.commit()
                print(f"✅ 用户{user_id}的运行记录已更新到last_processed_time表")
    except Exception as e:
        # with语句中连接异常会自动rollback，无需手动处理
        print(f"❌ 插入运行记录失败: {str(e)}")

def get_user_score_history(user_id):
    """获取用户历史积分记录（用于前端展示）"""
    print(f"📈 获取用户{user_id}的历史积分记录")
    try:
        with pymysql.connect(**db_config_bsr) as connection:
            with connection.cursor(pymysql.cursors.DictCursor) as cursor:
                query = """
                    SELECT last_run_time, user_score 
                    FROM last_processed_time 
                    WHERE user_id = %s 
                    ORDER BY last_run_time ASC
                """
                cursor.execute(query, (user_id,))
                return cursor.fetchall()
    except Exception as e:
        print(f"❌ 获取历史积分失败: {e}")
        return []
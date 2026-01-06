from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from data_fetch import fetch_user_data, fetch_problem_pool, fetch_classic_problems, sync_jol_submission_to_local, sync_jol_user_to_local, get_latest_jol_submission_topic
from preprocessing import preprocess_data, merge_data
from training import train_model
from recommendation_engine import UnifiedRecommendationEngine
from last_run_time import get_last_run_time, insert_run_history, get_user_score_history
import traceback
from datetime import datetime
from config import WEAK_MODULE_THRESHOLD, MIDDLE_MODULE_THRESHOLD, difficulty_factor, db_config_bsr
import pymysql
import traceback 

app = Flask(__name__)
CORS(app)

# 初始化推荐引擎
recommendation_engine = UnifiedRecommendationEngine()

def build_frontend_response(user_id, user_score, all_recommendations, user_nick=None):
    """构建符合前端要求的响应格式（保留，仅一份）"""
    
    # 转换问题数据格式
    def convert_problem_format(problems, recommendation_type):
        converted = []
        for idx, problem in enumerate(problems, 1):  # idx从1开始（1-based排序）
            # 优先使用数据库title，为空则显示"problem X"（X为排序号）
            title = problem.get('title')
            if title and title.strip():  # 确保title非空且非空白
                problem_name = title.strip()
            else:
                problem_name = f"problem {idx}"  # 排序号：第1道显示problem 1
            
            # 统一问题格式
            converted_problem = {
                "id": problem.get('problem_id') or problem.get('id'),
                "name": problem_name,  # 使用修复后的标题
                "category": problem.get('module') or problem.get('topic', '通用'),
                "rating": problem.get('rating', 500)
            }   
            # 转换难度等级
            rating = problem.get('rating', 500)
            if rating < 1000:
                difficulty = "简单"
            elif rating < 1500:
                difficulty = "中等"
            else:
                difficulty = "困难"
            converted_problem["difficulty"] = difficulty
            
            # 保留额外信息
            converted_problem["extra"] = {
                "recommendation_type": problem.get('recommendation_type'),
                "recommendation_reason": problem.get('recommendation_reason'),
                "classic_level": problem.get('classic_level'),
                "teaching_value": problem.get('teaching_value')
            }
            
            converted.append(converted_problem)
        return converted
    
    # 获取模块列表
    def get_modules_list(user_analysis):
        weak_modules = list(user_analysis.get('weak_modules', {}).keys())
        middle_modules = list(user_analysis.get('middle_modules', {}).keys())
        
        # 经典模块（从经典题目中提取）
        classic_modules = []
        for problem in all_recommendations.get('classic_recommendations', []):
            module = problem.get('module')
            if module and module not in classic_modules:
                classic_modules.append(module)
        
        # 新模块（从新题型中提取）
        new_modules = []
        for problem in all_recommendations.get('new_topic_recommendations', []):
            module = problem.get('module')
            if module and module not in new_modules and module not in weak_modules + middle_modules:
                new_modules.append(module)
        
        return {
            "classic": classic_modules[:4],  # 限制数量
            "weak": weak_modules[:4],
            "general": middle_modules[:4],
            "new": new_modules[:4]
        }
    
    # 构建响应数据
    user_analysis = all_recommendations.get('user_analysis', {})
    
    response_data = {
        'success': True,
        'user': {  # ✅ 新的用户信息块
            'name': user_nick if user_nick else f'用户{user_id[-4:]}',  # 优先使用nick
            'studentId': user_id,
            'avatarUrl': '/cool-ghost.png'  # 默认头像
        },
        'score': {  # ✅ 新的分数信息块
            'value': user_score,
            'recommendedRange': [max(500, user_score - 100), user_score + 100]  # ±100的范围
        },
        'user_id': user_id,  # 保持兼容性
        'timestamp': datetime.now().isoformat(),
        'recommendations': {
            'classic': {
                'problems': convert_problem_format(all_recommendations.get('classic_recommendations', []), 'classic')
            },
            'weak': {
                'problems': convert_problem_format(all_recommendations.get('weak_module_recommendations', []), 'weak')
            },
            'general': {
                'problems': convert_problem_format(all_recommendations.get('middle_module_recommendations', []), 'general')
            },
            'new': {
                'problems': convert_problem_format(all_recommendations.get('new_topic_recommendations', []), 'new')
            }
        },
        'modules': get_modules_list(user_analysis),  # ✅ 新的模块信息块
        'user_analysis': user_analysis  # 保持原有分析数据
    }
    
    return response_data

@app.route("/api-bsr/", methods=['GET'])
def loading_page():
    """加载页面（保留）"""
    return render_template("loading.html")

@app.route("/api-bsr/get_recommendations", methods=['GET'])
def get_recommendations():
    """统一推荐接口（保留，修复积分更新逻辑）"""
    try:
        user_id = request.args.get('id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': '用户ID不能为空'
            }), 400
        
        sync_jol_user_to_local(user_id)
        sync_jol_submission_to_local(user_id)

        print(f"\n{'='*60}")
        print(f"📥 收到推荐请求，用户ID: {user_id}")
        print(f"⏰ 请求时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}")
        
        # 1. 获取最后运行时间（仅用时间，积分改用真实计算值）
        last_run_time, _, lower_bound, upper_bound = get_last_run_time(user_id)  # 不再取旧积分
        
        # 2. 获取用户数据 - 添加详细错误处理
        try:
            print("🔍 获取用户数据...")
            user_submissions, current_score = fetch_user_data(user_id)  # 真实积分
            print(f"✅ 用户数据获取成功: {len(user_submissions)}条提交, 积分: {current_score}")  # 新增：打印真实积分
        except Exception as e:
            print(f"❌ 获取用户数据失败: {e}")
            user_submissions, current_score = [], 500  # 降级默认值
        
        try:
            print("🔍 获取经典题目...")
            classic_problems = fetch_classic_problems()
            print(f"✅ 经典题目获取成功: {len(classic_problems)}道")
        except Exception as e:
            print(f"❌ 获取经典题目失败: {e}")
            classic_problems = []
        
        try:
            print("🔍 获取普通题目...")
            problem_pool = fetch_problem_pool()
            print(f"✅ 普通题目获取成功: {len(problem_pool)}道")
        except Exception as e:
            print(f"❌ 获取普通题目失败: {e}")
            problem_pool = []
        
        # 3. 修复：打印真实积分current_score
        print(f"📊 数据统计:")
        print(f"   👤 用户积分: {current_score}")  # 关键修改：用current_score
        print(f"   📝 用户提交记录: {len(user_submissions)}条")
        print(f"   📚 经典题目: {len(classic_problems)}道")
        print(f"   🎯 普通题目: {len(problem_pool)}道")
        
        # 训练模型（无修改）
        try:
            print("🔧 开始模型训练...")
            processed_data = preprocess_data(user_submissions)
            model = train_model(processed_data)
            print("✅ 模型训练完成")
        except Exception as e:
            # （异常处理部分无修改，仅注意此处降级时用current_score）
            print(f"❌ 模型训练失败: {e}")
            return jsonify({
                'success': True,
                'user': {
                    'name': user_nick if user_nick else f'用户{user_id[-4:]}',
                    'studentId': user_id,
                    'avatarUrl': '/cool-ghost.png'
                },
                'score': {
                    'value': current_score,  # 修复：用current_score
                    'recommendedRange': [max(500, current_score - 100), current_score + 100]
                },
                # 其余降级响应字段同理替换为current_score...
            })
        
        # 4. 修复：生成推荐时传递真实积分current_score
        try:
            print("🎯 开始生成推荐...")
            all_recommendations = recommendation_engine.generate_all_recommendations(
                 current_score,  # 关键修改：替换user_score为current_score
                 user_submissions, classic_problems, problem_pool, model,
                 user_id=user_id
            )
            print("✅ 推荐生成完成")
        except Exception as e:
            print(f"❌ 推荐生成失败: {e}")
            import traceback
            traceback.print_exc()
            raise
        
        # 新增：查询用户最新提交记录的nick（用户名）
        user_nick = get_latest_jol_submission_topic(user_id) 
     
        # 5. 修复：更新运行记录时存储真实积分current_score
        insert_run_history(user_id, current_score, lower_bound, upper_bound)  # 关键修改
        
        # 6. 构建响应时也用真实积分
        response_data = build_frontend_response(user_id, current_score, all_recommendations, user_nick)  # 关键修改
        
        response_data['user_nick'] = user_nick
        
        # 打印推荐统计（无修改）
        print(f"\n📈 推荐结果统计:")
        print(f"   📚 经典题目: {len(all_recommendations['classic_recommendations'])}道")
        print(f"   📉 薄弱模块: {len(all_recommendations['weak_module_recommendations'])}道")
        print(f"   📊 一般模块: {len(all_recommendations['middle_module_recommendations'])}道")
        print(f"   🆕 新题型: {len(all_recommendations['new_topic_recommendations'])}道")
        
        total_recommendations = (
            len(all_recommendations['classic_recommendations']) +
            len(all_recommendations['weak_module_recommendations']) +
            len(all_recommendations['middle_module_recommendations']) +
            len(all_recommendations['new_topic_recommendations'])
        )
        print(f"   ✅ 总推荐: {total_recommendations}道")
        print(f"{'='*60}")
        
        return jsonify(response_data)
        
    except Exception as e:
        # 异常处理部分同理，响应中的score用current_score（需提前定义）
        print(f"💥 推荐过程出现异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'推荐系统内部错误: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500
    
@app.route("/api-bsr/submit_answer", methods=['POST'])
def submit_answer():
    """用户提交题目答案接口（触发user_problem_record自动录入）"""
    try:
        data = request.json
        required_fields = ['user_id', 'problem_id', 'is_correct']
        if not all(field in data for field in required_fields):
            return jsonify({'success': False, 'error': '缺少必要字段（user_id/problem_id/is_correct）'}), 400
        
        user_id = data['user_id']
        problem_id = int(data['problem_id'])
        is_correct = int(data['is_correct'])  # 1=AC，0=WA
        submit_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 写入本地user_problem_record表
        conn = pymysql.connect(**db_config_bsr)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO user_problem_record (user_id, problem_id, is_correct, submit_time)
            VALUES (%s, %s, %s, %s)
        """, (user_id, problem_id, is_correct, submit_time))
        conn.commit()
        conn.close()
        
        print(f"✅ 用户{user_id}提交题目{problem_id}，结果{'AC' if is_correct else 'WA'}，已录入user_problem_record表")
        return jsonify({
            'success': True,
            'message': '答案提交成功，记录已保存',
            'data': {'record_id': cursor.lastrowid}
        })
    except Exception as e:
        print(f"❌ 提交答案失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route("/api-bsr/recommendation_types", methods=['GET'])
def get_recommendation_types():
    """获取推荐类型说明（保留）"""
    return jsonify({
        'success': True,
        'recommendation_types': [
            {
                'type': 'classic',
                'name': '经典题目推荐',
                'description': '精选经典必刷题目，夯实算法基础',
                'target': '所有用户',
                'icon': '📚',
                'algorithm': '难度匹配 + 经典程度 + 深度学习模型'
            },
            {
                'type': 'weak_module', 
                'name': '薄弱模块提升',
                'description': '针对薄弱环节进行专项训练',
                'target': '需要补短板的用户',
                'icon': '🎯',
                'algorithm': '模块正确率分析 + 难度适配'
            },
            {
                'type': 'middle_module',
                'name': '一般模块巩固', 
                'description': '巩固中等掌握程度的模块，平衡提升',
                'target': '希望全面提升的用户',
                'icon': '⚖️',
                'algorithm': '子模块薄弱度排序 + 难度梯度'
            },
            {
                'type': 'new_topic',
                'name': '新题型拓展',
                'description': '拓展新的算法知识点和题型',
                'target': '希望拓展知识面的用户',
                'icon': '🌟',
                'algorithm': '知识点探索性 + 知识价值评估'
            }
        ]
    })

@app.route("/api-bsr/user/summary", methods=['GET'])
def get_user_summary():
    """用户摘要信息端点（保留，修复积分获取）"""
    try:
        user_id = request.args.get('id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': '用户ID不能为空'
            }), 400
        
        # 新增：获取用户nick
        user_nick = get_latest_jol_submission_topic(user_id)
        
        # 获取用户基本信息（从数据库查询）
        last_run_time, user_score, _, _ = get_last_run_time(user_id)
        
        # 获取用户提交数据来计算模块信息
        user_submissions, _ = fetch_user_data(user_id)
        merged_data, _ = merge_data(user_submissions, [], user_id)
        engine = UnifiedRecommendationEngine()
        module_correctness = engine.compute_module_correctness(merged_data, train_model([]))
        
        # 分类模块
        weak_modules = [
            module for module, score in module_correctness.items() 
            if score < WEAK_MODULE_THRESHOLD
        ]
        
        middle_modules = [
            module for module, score in module_correctness.items() 
            if WEAK_MODULE_THRESHOLD <= score < MIDDLE_MODULE_THRESHOLD
        ]
        
        # 构建响应
        response_data = {
            'success': True,
            'user': {
                'id': user_id,
                'name': user_nick if user_nick else f'用户{user_id[-4:]}',  # 优先显示nick
                'avatarUrl': '/cool-ghost.png'
            },
            'score': {
                'value': user_score,
                'recommendedRange': [max(500, user_score - 100), user_score + 100]
            },
            'modules': {
                'weak': weak_modules[:4],
                'general': middle_modules[:4],
                'classic': ['排序', '图', '动态规划', '树'],  # 默认经典模块
                'new': ['AI', '区块链', '机器学习', '深度学习']  # 默认新模块
            }
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        print(f"❌ 获取用户摘要失败: {e}")
        return jsonify({
            'success': False,
            'error': f'获取用户摘要失败: {str(e)}'
        }), 500

@app.route("/api-bsr/system_info", methods=['GET'])
def get_system_info():
    """获取系统信息（保留）"""
    return jsonify({
        'success': True,
        'system_name': '四模块智能推荐系统',
        'version': '2.0',
        'description': '基于粗排+精排两阶段架构的完整推荐系统',
        'modules': [
            {
                'name': '经典题目推荐',
                'status': 'active',
                'coarse_filter': '基于难度和经典程度筛选50道',
                'refined_sort': '深度学习模型 + 用户兴趣度'
            },
            {
                'name': '薄弱模块推荐',
                'status': 'active', 
                'coarse_filter': '基于模块匹配和难度过滤50道',
                'refined_sort': '薄弱程度 + 难度匹配度'
            },
            {
                'name': '一般模块推荐',
                'status': 'active',
                'coarse_filter': '基于子模块薄弱程度筛选50道', 
                'refined_sort': '难度适配 + 模块薄弱度'
            },
            {
                'name': '新题型推荐',
                'status': 'active',
                'coarse_filter': '基于知识点新颖性筛选50道',
                'refined_sort': '探索性 + 知识价值 + 难度匹配'
            }
        ],
        'algorithm_architecture': '两阶段推荐（粗排50道 → 精排10道）'
    })

@app.route("/api-bsr/health", methods=['GET'])
def health_check():
    """健康检查接口（保留）"""
    return jsonify({
        'status': 'healthy',
        'service': 'four-module-recommendation-system',
        'version': '2.0',
        'timestamp': datetime.now().isoformat(),
        'modules': ['classic', 'weak_module', 'middle_module', 'new_topic']
    })

# 兼容原有接口
@app.route("/api-bsr/get_content", methods=['GET'])
def get_content():
    """兼容原有接口（保留）"""
    return get_recommendations()

@app.route("/api-bsr/adjust-difficulty", methods=['GET'])
def adjust_difficulty():
    """修复：手动调节难度，更新数据库中的难度区间"""
    user_id = request.args.get('id')
    action = request.args.get('action')
    if not user_id or not action:
        return jsonify({
            "success": False,
            "error": "用户ID（id）和操作类型（action=increase/decrease）不能为空"
        }), 400
    
    # 获取当前用户的积分和难度区间
    _, user_score, current_lower, current_upper = get_last_run_time(user_id)
    
    # 根据操作调整难度（步长与config.py一致）
    if action == "increase":
        new_lower = min(2500 - difficulty_factor, current_lower + difficulty_factor)
        new_upper = min(2500, current_upper + difficulty_factor)
    elif action == "decrease":
        new_lower = max(500, current_lower - difficulty_factor)
        new_upper = max(new_lower + difficulty_factor, current_upper - difficulty_factor)
    else:
        return jsonify({
            "success": False,
            "error": "操作类型仅支持 increase（增加难度）/ decrease（降低难度）"
        }), 400
    
    # 更新数据库中的难度区间
    update_success = insert_run_history(user_id, user_score, new_lower, new_upper)
    if not update_success:
        return jsonify({
            "success": False,
            "error": "难度区间更新失败，请重试"
        }), 500
    
    return jsonify({
        "success": True,
        "difficulty": f"{new_lower}-{new_upper}",
        "message": f"难度区间已{'成功增加' if action == 'increase' else '成功降低'}"
    })

@app.route('/api-bsr/user/history/<user_id>', methods=['GET'])
def user_score_history(user_id):
    """用户历史记录（兼容原有接口，修复：从数据库获取）"""
    history_data = get_user_score_history(user_id)
    return jsonify({
        'success': True,
        'user_id': user_id,
        'data': history_data,
        'message': '历史记录查询成功'
    })

# 测试端点
@app.route("/api-bsr/test", methods=['GET'])
def test_endpoint():
    """测试端点（保留）"""
    user_id = request.args.get('id', '2024040022')
    
    return jsonify({
        'success': True,
        'user': {
            'name': f'测试用户{user_id[-4:]}',
            'studentId': user_id,
            'avatarUrl': '/cool-ghost.png'
        },
        'score': {
            'value': 1200,
            'recommendedRange': [1100, 1300]
        },
        'recommendations': {
            'classic': {
                'problems': [
                    {
                        'id': 'LC-1',
                        'name': '两数之和',
                        'category': '数组',
                        'difficulty': '简单',
                        'rating': 800
                    }
                ]
            },
            'weak': {'problems': []},
            'general': {'problems': []},
            'new': {'problems': []}
        },
        'modules': {
            'classic': ['排序', '图'],
            'weak': ['动态规划'],
            'general': ['数组', '字符串'],
            'new': ['AI']
        }
    })

if __name__ == "__main__":
    try:
        app.run(host='127.0.0.1', port=3570, debug=True)
    except Exception as e:
        print(f" 服务器启动失败: {e}")
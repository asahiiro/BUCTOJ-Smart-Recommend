import torch
import numpy as np
from typing import List, Dict, Any, Set
from config import device, recommendation_top_k, coarse_filter_top_k
from config import WEAK_MODULE_THRESHOLD, MIDDLE_MODULE_THRESHOLD, KNOWLEDGE_MASTERY_THRESHOLD
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

class UnifiedRecommendationEngine:
    """四模块推荐引擎 - 完整保留粗排+精排架构"""
    
    def __init__(self):
        self.recommendation_types = ['classic', 'weak', 'middle', 'new_topic']
    
    # ==================== 经典题目推荐模块 ====================
    def coarse_filter_classic(self, user_score: int, classic_problems: List[Dict[str, Any]], completed_problems: Set[str]) -> List[Dict[str, Any]]:
        """经典题目粗排序：基于难度和经典程度筛选 + 过滤已完成题目"""
        print(f"   🎯 经典题目粗排序开始...")
        scored_problems = []
    
        for problem in classic_problems:
             # 核心过滤：排除用户已完成的题目
             problem_id = str(problem.get('problem_id', problem.get('id')))
             if problem_id in completed_problems:
                 continue
        
             difficulty_diff = abs(problem['rating'] - user_score)
             if difficulty_diff > 500:
                 continue
            
             difficulty_score = 1 - (difficulty_diff / 500)
             classic_score = problem.get('classic_level', 3) / 5.0
             teaching_score = problem.get('teaching_value', 0.5)
        
             coarse_score = difficulty_score * 0.6 + classic_score * 0.4
             scored_problems.append((problem, coarse_score))
    
        scored_problems.sort(key=lambda x: x[1], reverse=True)
        result = [p[0] for p in scored_problems[:coarse_filter_top_k]]
        print(f"   ✅ 经典题目粗排序完成: {len(result)}道")
        return result
    
    def refined_sort_classic(self, coarse_problems: List[Dict[str, Any]], model, user_interests: Dict[str, float]) -> List[Dict[str, Any]]:
        """经典题目精排序：深度学习模型精细推荐"""
        print(f"   🎯 经典题目精排序开始...")
        if not coarse_problems:
            return []
        
        # 创建模拟数据用于模型预测
        simulated_submissions = []
        for p in coarse_problems:
            simulated_submissions.append({
                'problem_id': p['problem_id'], 
                'result': 4,
                'rating': p.get('rating', 500),
                'topic': p.get('topic', '通用'),
                'module': p.get('module', '通用'),
                'in_date': '2024-01-01'
            })
        
        # 修复导入路径：优先相对导入
        try:
            from .preprocessing import preprocess_data
        except ImportError:
            from preprocessing import preprocess_data
        
        processed_data = preprocess_data(simulated_submissions)
        
        if not processed_data:
            result = coarse_problems[:recommendation_top_k]
            print(f"   ✅ 经典题目精排序完成: {len(result)}道")
            return result
        
        data_tensor = torch.tensor(processed_data, dtype=torch.float32).to(device)
        
        model.eval()
        with torch.no_grad():
            # 使用前3个特征
            inputs = data_tensor[:, :3].unsqueeze(1)  # 只使用前3个特征
            weights = data_tensor[:, 2].unsqueeze(1)
            
            # 验证输入维度
            if inputs.size(-1) != 4:
                if inputs.size(-1) == 3:
                    batch_size, seq_len, _ = inputs.shape
                    extra_feature = torch.ones((batch_size, seq_len, 1)).to(inputs.device)
                    inputs = torch.cat([inputs, extra_feature], dim=-1)
            
            predictions = model(inputs, weights).squeeze().cpu().numpy()
        
        refined_scores = []
        for i, problem in enumerate(coarse_problems):
            model_score = predictions[i] if i < len(predictions) else 0.5
            interest_score = user_interests.get(problem.get('module', ''), 0)
            classic_bonus = problem.get('classic_level', 3) / 5.0 * 0.1
            
            refined_score = model_score * 0.6 + interest_score * 0.3 + classic_bonus
            refined_scores.append((problem, refined_score))
        
        refined_scores.sort(key=lambda x: x[1], reverse=True)
        result = [p[0] for p in refined_scores[:recommendation_top_k]]
        
        # 添加推荐信息
        for problem in result:
            problem['recommendation_type'] = 'classic'
            problem['recommendation_reason'] = self._generate_classic_reason(problem)
        
        print(f"   ✅ 经典题目精排序完成: {len(result)}道")
        return result
    
    # ==================== 薄弱模块推荐模块 ====================
    def coarse_filter_weak_modules(self, 
                                 user_score: int, 
                                 problem_pool: List[Dict[str, Any]], 
                                 weak_modules: List[str],
                                 completed_problems: Set[str]) -> List[Dict[str, Any]]:
        """薄弱模块粗排序：硬条件过滤"""
        print(f"   📉 薄弱模块粗排序开始...")
        recommendations = []
        
        for problem in problem_pool:
            topic = problem.get('topic') or problem.get('module')
            if not topic or topic not in weak_modules:
                continue
                
            if problem['id'] in completed_problems:
                continue
            
            # 难度过滤
            difficulty_diff = abs(problem['rating'] - user_score)
            if difficulty_diff > 500:
                continue
                
            recommendations.append(problem)
        
        result = recommendations[:coarse_filter_top_k]
        print(f"   ✅ 薄弱模块粗排序完成: {len(result)}道")
        return result
    
    def refined_sort_weak_modules(self, 
                                coarse_problems: List[Dict[str, Any]], 
                                weak_modules: Dict[str, float],
                                user_score: int) -> List[Dict[str, Any]]:
        """薄弱模块精排序：基于薄弱程度和难度匹配"""
        print(f"   📉 薄弱模块精排序开始...")
        if not coarse_problems:
            return []
        
        scored_problems = []
        
        for problem in coarse_problems:
            topic = problem.get('topic') or problem.get('module')
            if not topic or topic not in weak_modules:
                continue
            
            # 薄弱程度得分
            weakness_score = 1 - weak_modules[topic]
            
            # 难度匹配得分
            difficulty_diff = abs(problem['rating'] - user_score)
            difficulty_score = 1 - (difficulty_diff / 500) if difficulty_diff <= 500 else 0
            
            # 综合得分
            total_score = weakness_score * 0.7 + difficulty_score * 0.3
            
            problem['recommendation_type'] = 'weak_module'
            problem['recommendation_reason'] = self._generate_weak_module_reason(topic, weakness_score)
            problem['weakness_score'] = round(weakness_score, 4)
            problem['difficulty_score'] = round(difficulty_score, 4)
            problem['total_score'] = round(total_score, 4)
            
            scored_problems.append((problem, total_score))
        
        scored_problems.sort(key=lambda x: x[1], reverse=True)
        result = [prob for prob, score in scored_problems[:recommendation_top_k]]
        print(f"   ✅ 薄弱模块精排序完成: {len(result)}道")
        return result
    
    # ==================== 一般模块推荐模块 ====================
    def coarse_sort_mid_problems(self, 
                               problem_pool: List[Dict[str, Any]], 
                               mid_modules: List[str], 
                               completed_problems: Set[str], 
                               lower_bound: int, 
                               upper_bound: int,
                               module_correctness: Dict[str, float]) -> List[Dict[str, Any]]:
        """一般模块粗排序：从一般模块中筛选50道题"""
        print(f"   📊 一般模块粗排序开始...")
        candidate_problems = []
        
        for prob in problem_pool:
            # 匹配一般模块
            is_in_mid = prob.get("topic") in mid_modules or prob.get("module") in mid_modules
            # 难度符合
            is_diff_ok = lower_bound <= prob["rating"] <= upper_bound
            # 未完成
            is_not_done = prob["id"] not in completed_problems
            
            if is_in_mid and is_diff_ok and is_not_done:
                candidate_problems.append(prob)
        
        # 按子模块的薄弱程度排序
        sub_module_probs = {}
        for prob in candidate_problems:
            sub_module = prob.get("topic") or prob.get("module")
            if sub_module not in sub_module_probs:
                sub_module_probs[sub_module] = []
            sub_module_probs[sub_module].append(prob)
        
        # 子模块排序：正确率越低（越薄弱）越优先
        sorted_sub_modules = sorted(
            sub_module_probs.keys(),
            key=lambda x: module_correctness.get(x, 0.5),
            reverse=False
        )
        
        # 按排序后的子模块选题目
        coarse_50 = []
        for sub_mod in sorted_sub_modules:
            if len(coarse_50) >= coarse_filter_top_k:
                break
            # 子模块内题目按难度升序
            sub_probs_sorted = sorted(sub_module_probs[sub_mod], key=lambda x: x["rating"])
            need = coarse_filter_top_k - len(coarse_50)
            coarse_50.extend(sub_probs_sorted[:need])
        
        print(f"   ✅ 一般模块粗排序完成: {len(coarse_50)}道")
        return coarse_50
    
    def fine_sort_mid_problems(self, 
                             coarse_50_problems: List[Dict[str, Any]], 
                             user_score: int, 
                             module_correctness: Dict[str, float],
                             lower_bound: int, 
                             upper_bound: int) -> List[Dict[str, Any]]:
        """一般模块精排序：从粗选的50道中选10道"""
        print(f"   📊 一般模块精排序开始...")
        if not coarse_50_problems:
            return []
        
        # 避免难度跨度为0导致除零错误
        diff_span = upper_bound - lower_bound if (upper_bound - lower_bound) != 0 else 100
        
        scored_problems = []
        for prob in coarse_50_problems:
            sub_module = prob.get("topic") or prob.get("module")
            
            # 指标1：难度适配度（越接近用户积分越好）
            diff_fit = 1 - abs(prob["rating"] - user_score) / diff_span
            
            # 指标2：模块薄弱度（正确率越低，薄弱度越高）
            mod_weakness = 1 - module_correctness.get(sub_module, 0.5)
            
            # 综合得分（薄弱度权重更高，优先补短板）
            total_score = 0.4 * diff_fit + 0.6 * mod_weakness
            
            prob['recommendation_type'] = 'middle_module'
            prob['recommendation_reason'] = self._generate_middle_module_reason(sub_module, module_correctness.get(sub_module, 0.5))
            prob['difficulty_fit'] = round(diff_fit, 4)
            prob['module_weakness'] = round(mod_weakness, 4)
            prob['total_score'] = round(total_score, 4)
            
            scored_problems.append((prob, total_score))
        
        # 按综合得分降序排序，取前10道
        fine_10 = sorted(scored_problems, key=lambda x: x[1], reverse=True)[:recommendation_top_k]
        result = [item[0] for item in fine_10]
        print(f"   ✅ 一般模块精排序完成: {len(result)}道")
        return result
    
    # ==================== 新题型推荐模块 ====================
    def coarse_filter_new_topics(self,
                               user_score: int,
                               problem_pool: List[Dict[str, Any]],
                               user_known_topics: Set[str],
                               completed_problems: Set[str]) -> List[Dict[str, Any]]:
        """新题型粗排序：筛选用户未掌握的知识点"""
        print(f"   🆕 新题型粗排序开始...")
        candidate_problems = []
        
        for problem in problem_pool:
            topic = problem.get('topic') or problem.get('module')
            if not topic:
                continue
                
            if problem['id'] in completed_problems:
                continue
                
            # 筛选新知识点
            if topic not in user_known_topics:
                # 难度过滤（适当放宽）
                difficulty_diff = abs(problem['rating'] - user_score)
                if difficulty_diff <= 600:  # 新题型允许更大难度范围
                    candidate_problems.append(problem)
        
        result = candidate_problems[:coarse_filter_top_k]
        print(f"   ✅ 新题型粗排序完成: {len(result)}道")
        return result
    
    def refined_sort_new_topics(self, coarse_problems: List[Dict[str, Any]], user_score: int, user_known_topics: Set[str]) -> List[Dict[str, Any]]:
        print(f"   🆕 新题型精排序开始...")
        if not coarse_problems:
            return []
    
        # 1. 计算精排得分（原有逻辑不变，仅增加注释）
        scored_problems = []
        for problem in coarse_problems:
            topic = problem.get('topic') or problem.get('module')
            if not topic:
                continue
            
            # 探索性得分（新知识点权重最高）
            exploration_score = 1.0 if topic not in user_known_topics else 0.3
            # 难度匹配得分（保持±700范围，确保候选充足）
            difficulty_diff = abs(problem['rating'] - user_score)
            difficulty_score = 1 - (difficulty_diff / 700) if difficulty_diff <= 700 else 0
            # 知识价值得分（按知识点重要性加权）
            knowledge_value = self._calculate_knowledge_value(topic)
            # 微小随机扰动（避免得分相同导致排序固定）
            random_bonus = np.random.uniform(0.01, 0.05)
            
            # 综合得分（优先新知识点、其次难度匹配）
            total_score = (exploration_score * 0.6 + 
                        difficulty_score * 0.2 + 
                        knowledge_value * 0.15 + 
                        random_bonus)
            problem['total_score'] = total_score  # 记录得分，用于后续排序
            scored_problems.append(problem)
        
        # 2. 核心修复：按得分降序排序（确保高分题优先保留）
        scored_problems.sort(key=lambda x: x['total_score'], reverse=True)
        
        # 3. 放宽知识点去重：同一知识点最多保留3道（原逻辑仅保留1道）
        used_topic_count = {}  # 记录每个知识点的已保留数量
        final_result = []
        for prob in scored_problems:
            if len(final_result) >= recommendation_top_k:  # 已选满10道，终止
                break
            
            topic = prob.get('topic') or prob.get('module')
            # 统计当前知识点的保留数量，最多3道
            current_count = used_topic_count.get(topic, 0)
            if current_count < 3:  # 允许同一知识点保留3道
                final_result.append(prob)
                used_topic_count[topic] = current_count + 1  # 更新计数
                # 补充推荐理由（原有逻辑）
                prob['recommendation_type'] = 'new_topic'
                exploration_score = 1.0 if topic not in user_known_topics else 0.3
                prob['recommendation_reason'] = self._generate_new_topic_reason(topic, exploration_score)
        
        # 4. 兜底：若仍不足10道，直接补充剩余（避免数量不够）
        if len(final_result) < recommendation_top_k:
            remaining_needed = recommendation_top_k - len(final_result)
            # 从已排序的 scored_problems 中补充未选中的高分题（忽略知识点重复）
            for prob in scored_problems:
                if prob not in final_result and len(final_result) < recommendation_top_k:
                    final_result.append(prob)
                    prob['recommendation_type'] = 'new_topic'
                    topic = prob.get('topic') or prob.get('module')
                    exploration_score = 1.0 if topic not in user_known_topics else 0.3
                    prob['recommendation_reason'] = self._generate_new_topic_reason(topic, exploration_score)
        
        print(f"   ✅ 新题型精排序完成：{len(final_result)}道（同一知识点最多保留3道）")
        return final_result
    
    # ==================== 主推荐流程 ====================
    def generate_all_recommendations(self,
                              user_score: int,
                              user_submissions: List[Dict[str, Any]],
                              classic_problems: List[Dict[str, Any]],
                              problem_pool: List[Dict[str, Any]],
                              model: torch.nn.Module,
                              user_id: str) -> Dict[str, Any]:  # 1. 新增 user_id 参数

    
        print("🎯 开始四模块推荐流程...")
    
        # 合并数据：2. 调用 merge_data 时传入 user_id（关键！）
        try:
             from .preprocessing import merge_data
        except ImportError:
             from preprocessing import merge_data
    
        # 确保所有输入都是列表
        if not isinstance(problem_pool, list):
             problem_pool = list(problem_pool)
        if not isinstance(classic_problems, list):
             classic_problems = list(classic_problems)
        all_problems = problem_pool + classic_problems
    
        # 核心修改：merge_data 传入 user_id，用于关联真实标签
        merged_data, completed_problems = merge_data(user_submissions, all_problems, user_id)
        
        # 计算模块掌握程度和用户兴趣
        module_correctness = self.compute_module_correctness(merged_data, model)
        user_interests = self.compute_user_interests(merged_data)
        
        # 识别各类模块
        weak_modules_list = [
            module for module, score in module_correctness.items() 
            if score < WEAK_MODULE_THRESHOLD
        ]
        
        middle_modules_list = [
            module for module, score in module_correctness.items() 
            if WEAK_MODULE_THRESHOLD <= score < MIDDLE_MODULE_THRESHOLD
        ]
        
        # 获取用户已掌握知识点
        user_known_topics = self.get_user_known_topics(user_submissions)
        
        # 设置难度边界
        lower_bound = max(500, user_score - 200)
        upper_bound = user_score + 200
        
        print(f"   🔍 用户分析: 积分{user_score}, 薄弱模块{len(weak_modules_list)}个, 一般模块{len(middle_modules_list)}个")
        
        # 1. 经典题目推荐（粗排+精排）
        classic_coarse = self.coarse_filter_classic(user_score, classic_problems, completed_problems)
        classic_recs = self.refined_sort_classic(classic_coarse, model, user_interests)
        
        # 2. 薄弱模块推荐（粗排+精排）
        weak_coarse = self.coarse_filter_weak_modules(
            user_score, problem_pool, weak_modules_list, completed_problems
        )
        weak_module_recs = self.refined_sort_weak_modules(
            weak_coarse, module_correctness, user_score
        )
        
        # 3. 一般模块推荐（粗排+精排）
        middle_coarse = self.coarse_sort_mid_problems(
            problem_pool, middle_modules_list, completed_problems, 
            lower_bound, upper_bound, module_correctness
        )
        middle_module_recs = self.fine_sort_mid_problems(
            middle_coarse, user_score, module_correctness, lower_bound, upper_bound
        )
        
        # 4. 新题型推荐（粗排+精排）
        new_topic_coarse = self.coarse_filter_new_topics(
            user_score, problem_pool, user_known_topics, completed_problems
        )
        new_topic_recs = self.refined_sort_new_topics(
            new_topic_coarse, user_score, user_known_topics
        )
        
        print("🎉 四模块推荐流程完成!")
        
        return {
            'classic_recommendations': classic_recs,
            'weak_module_recommendations': weak_module_recs,
            'middle_module_recommendations': middle_module_recs,
            'new_topic_recommendations': new_topic_recs,
            'user_analysis': {
                'user_score': user_score,
                'weak_modules': {k: v for k, v in module_correctness.items() if k in weak_modules_list},
                'middle_modules': {k: v for k, v in module_correctness.items() if k in middle_modules_list},
                'known_topics': list(user_known_topics),
                'completed_problems_count': len(completed_problems),
                'module_correctness': module_correctness
            },
            'coarse_filter_stats': {
                'classic_coarse': len(classic_coarse),
                'weak_coarse': len(weak_coarse),
                'middle_coarse': len(middle_coarse),
                'new_topic_coarse': len(new_topic_coarse)
            }
        }
    
    # ==================== 辅助方法 ====================
    def compute_user_interests(self, submissions: List[Dict[str, Any]]) -> Dict[str, float]:
        """计算用户对各个模块的兴趣度"""
        module_interest = {}
        
        for submission in submissions:
            module = submission.get('module', '')
            if not module:
                continue
                
            if module not in module_interest:
                module_interest[module] = []
            
            # 根据提交结果计算兴趣度
            result_score = 1.0 if submission.get('result') == 4 else 0.3
            module_interest[module].append(result_score)
        
        # 计算平均兴趣度
        for module in module_interest:
            module_interest[module] = sum(module_interest[module]) / len(module_interest[module])
        
        return module_interest
    
    # recommendation_engine.py -> compute_module_correctness 函数
    def compute_module_correctness(self, submissions, model):
        """优化：用真实 is_correct 计算模块正确率，而非模型预测"""
        module_stats = {}
        for submission in submissions:
            topic = submission.get('topic') or submission.get('module', '通用')
            is_correct = submission.get('is_correct', 0)
            if topic not in module_stats:
                module_stats[topic] = {'correct': 0, 'total': 0}
            module_stats[topic]['correct'] += is_correct
            module_stats[topic]['total'] += 1
    
        #     计算正确率（避免除零）
        module_correctness = {}
        for module, stats in module_stats.items():
            if stats['total'] == 0:
                module_correctness[module] = 0.0
            else:
                module_correctness[module] = stats['correct'] / stats['total']
        return module_correctness
    
    def get_user_known_topics(self, submissions: List[Dict[str, Any]]) -> Set[str]:
        """获取用户已掌握知识点（降低判定门槛）"""
        known_topics = set()
        topic_stats = {}
    
        for submission in submissions:
            topic = submission.get('topic') or submission.get('module')
            if not topic:
                continue
            
            if topic not in topic_stats:
                topic_stats[topic] = {'correct': 0, 'total': 0}
        
            topic_stats[topic]['total'] += 1
            if submission.get('result') == 4:  # AC视为正确
                topic_stats[topic]['correct'] += 1
    
        for topic, stats in topic_stats.items():
            # 调整门槛：至少2次提交 + 正确率≥70%（原3次+85%）
            if stats['total'] >= 2:
                correctness = stats['correct'] / stats['total']
                if correctness >= 0.7:  # 从0.85下调到0.7
                    known_topics.add(topic)
    
        print(f"✅ 用户已掌握知识点：{known_topics}")
        return known_topics
    
    def _generate_classic_reason(self, problem: Dict[str, Any]) -> str:
        classic_score = problem.get('classic_level', 3) / 5.0
        if classic_score >= 0.8:
            return "经典必刷题目，具有很高的学习价值"
        elif classic_score >= 0.6:
            return "重要经典题目，适合巩固基础"
        else:
            return "经典基础题目，教学效果良好"
    
    def _generate_weak_module_reason(self, topic: str, weakness_score: float) -> str:
        if weakness_score > 0.7:
            return f"「{topic}」是您的重点薄弱环节，需要加强练习"
        elif weakness_score > 0.5:
            return f"「{topic}」掌握程度有待提高"
        else:
            return f"适合巩固「{topic}」基础知识"
    
    def _generate_middle_module_reason(self, topic: str, mastery_score: float) -> str:
        if mastery_score >= 0.8:
            return f"「{topic}」掌握良好，适合进一步提升"
        elif mastery_score >= 0.7:
            return f"「{topic}」基础扎实，可挑战更高难度"
        else:
            return f"「{topic}」有提升空间，建议加强练习"
    
    def _generate_new_topic_reason(self, topic: str, exploration_score: float) -> str:
        if exploration_score >= 0.8:
            return f"全新知识点「{topic}」，拓展知识面"
        elif exploration_score >= 0.5:
            return f"「{topic}」有新的进阶内容可学"
        else:
            return f"巩固「{topic}」的进阶应用"
    
    def _calculate_knowledge_value(self, topic: str) -> float:
        high_value_topics = {"动态规划", "图论", "树", "字符串", "排序", "二分查找"}
        medium_value_topics = {"哈希表", "贪心", "递归", "回溯", "栈", "队列"}
        
        if topic in high_value_topics:
            return 1.0
        elif topic in medium_value_topics:
            return 0.7
        else:
            return 0.5
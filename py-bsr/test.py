import requests
import json

def test_recommendations():
    """测试推荐接口"""
    base_url = "http://127.0.0.1:3570"
    
    # 测试健康检查
    print("测试健康检查...")
    try:
        health_response = requests.get(f"{base_url}/api/health")
        print(f"健康检查状态: {health_response.status_code}")
        print(f"响应: {health_response.json()}")
        print()
    except Exception as e:
        print(f"健康检查失败: {e}")
        return
    
    # 测试推荐接口
    print("测试推荐接口...")
    user_id = "2024040022"
    try:
        rec_response = requests.get(f"{base_url}/get_recommendations?id={user_id}")
        
        if rec_response.status_code == 200:
            data = rec_response.json()
            print(f"请求成功: {data['success']}")
            
            # 检查新字段是否存在
            required_fields = ['user', 'score', 'modules']
            for field in required_fields:
                if field in data:
                    print(f"✅ {field} 字段存在")
                else:
                    print(f"❌ {field} 字段缺失")
            
            # 检查推荐类型重命名
            rec_types = ['classic', 'weak', 'general', 'new']
            for rec_type in rec_types:
                if rec_type in data.get('recommendations', {}):
                    print(f"✅ {rec_type} 推荐类型存在")
                    problems = data['recommendations'][rec_type]['problems']
                    print(f"   - 题目数量: {len(problems)}")
                    if problems:
                        problem = problems[0]
                        required_problem_fields = ['id', 'name', 'category', 'difficulty']
                        for p_field in required_problem_fields:
                            if p_field in problem:
                                print(f"   ✅ 题目字段 {p_field}: {problem[p_field]}")
                            else:
                                print(f"   ❌ 题目字段 {p_field} 缺失")
                else:
                    print(f"❌ {rec_type} 推荐类型缺失")
            
            # 打印用户和分数信息
            print(f"用户信息: {data.get('user', {})}")
            print(f"分数信息: {data.get('score', {})}")
            print(f"模块信息: {data.get('modules', {})}")
            
        else:
            print(f"请求失败: {rec_response.status_code}")
            print(rec_response.text)
        
        print()
        
        # 测试用户摘要接口
        print("测试用户摘要接口...")
        summary_response = requests.get(f"{base_url}/api/user/summary?id={user_id}")
        if summary_response.status_code == 200:
            summary_data = summary_response.json()
            print(f"用户摘要请求成功: {summary_data['success']}")
            print(f"用户信息: {summary_data.get('user', {})}")
            print(f"分数信息: {summary_data.get('score', {})}")
            print(f"模块信息: {summary_data.get('modules', {})}")
        else:
            print(f"用户摘要请求失败: {summary_response.status_code}")
            
    except Exception as e:
        print(f"测试过程中出现异常: {e}")

if __name__ == "__main__":
    test_recommendations()
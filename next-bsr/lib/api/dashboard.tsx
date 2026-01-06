'use client';

import {createContext, useContext, useEffect, useMemo, useState, type ReactNode} from "react";
// const API_BASE_URL = "http://111.228.59.119:3570";
const API_BASE_URL = "http://localhost:3570";

export type DifficultyLabel = "简单" | "中等" | "困难";

export type ModuleKey = "general" | "weak" | "classic" | "new";

export interface DashboardProblem {
  id: string;
  name: string;
  difficulty: DifficultyLabel;
  category: string;
  rating?: number;
  extra?: {
    recommendation_type?: string;
    recommendation_reason?: string;
    classic_level?: number | null;
    teaching_value?: number | null;
  };
}

export interface DashboardData {
  user: {
    name: string;
    studentId: string;
    avatarUrl: string;
  };
  score: {
    value: number;
    recommendedRange: [number, number];
  };
  difficultyBaseline: number;
  modules: {
    general: string[];
    weak: string[];
    classic: string[];
    new: string[];
  };
  problems: Record<ModuleKey, DashboardProblem[]>;
}

// 根据后端实际返回格式定义接口
interface BackendProblem {
  id: string;
  name: string;
  difficulty: string;
  category: string;
  rating?: number;
  extra?: {
    recommendation_type?: string;
    recommendation_reason?: string;
    classic_level?: number | null;
    teaching_value?: number | null;
  };
}

interface BackendRecommendations {
  classic?: {
    problems: BackendProblem[];
  };
  weak?: {
    problems: BackendProblem[];
  };
  general?: {
    problems: BackendProblem[];
  };
  new?: {
    problems: BackendProblem[];
  };
}

interface BackendUserAnalysis {
  user_score?: number;
  weak_modules?: Record<string, number>;
  middle_modules?: Record<string, number>;
  module_correctness?: Record<string, number>;
  completed_problems_count?: number;
  known_topics?: string[];
}

interface BackendResponse {
  success?: boolean;
  user_id?: string;
  user?: {
    name: string;
    studentId: string;
    avatarUrl: string;
  };
  score?: {
    value: number;
    recommendedRange: [number, number];
  };
  modules?: {
    classic: string[];
    general: string[];
    new: string[];
    weak: string[];
  };
  recommendations?: BackendRecommendations;
  user_analysis?: BackendUserAnalysis;
}

// ... 保持 DEFAULT_PROBLEMS 和 DEFAULT_DASHBOARD_DATA 不变 ...

const DEFAULT_PROBLEMS: Record<ModuleKey, DashboardProblem[]> = {
  classic: [
    {id: "3001", name: "快速排序", difficulty: "中等", category: "排序"},
    {id: "3002", name: "归并排序", difficulty: "中等", category: "排序"},
    {id: "3003", name: "N皇后问题", difficulty: "困难", category: "回溯"},
    {id: "3004", name: "LRU缓存", difficulty: "中等", category: "设计"},
    {id: "3005", name: "岛屿数量", difficulty: "中等", category: "DFS"},
    {id: "3006", name: "单词搜索", difficulty: "中等", category: "回溯"},
    {id: "3007", name: "最小生成树", difficulty: "困难", category: "图"},
    {id: "3008", name: "滑动窗口中位数", difficulty: "困难", category: "滑动窗口"},
    {id: "3009", name: "正则表达式匹配", difficulty: "困难", category: "动态规划"},
    {id: "3010", name: "接雨水", difficulty: "困难", category: "双指针"},
  ],
  general: [
    {id: "1001", name: "两数之和", difficulty: "简单", category: "数组"},
    {id: "1002", name: "反转字符串", difficulty: "简单", category: "字符串"},
    {id: "1003", name: "最大子数组和", difficulty: "中等", category: "动态规划"},
    {id: "1004", name: "链表反转", difficulty: "简单", category: "链表"},
    {id: "1005", name: "二分查找", difficulty: "简单", category: "二分查找"},
    {id: "1006", name: "栈的实现", difficulty: "中等", category: "栈"},
    {id: "1007", name: "队列操作", difficulty: "简单", category: "队列"},
    {id: "1008", name: "二叉树遍历", difficulty: "中等", category: "树"},
    {id: "1009", name: "图的BFS", difficulty: "中等", category: "图"},
    {id: "1010", name: "滑动窗口最大值", difficulty: "困难", category: "滑动窗口"},
  ],
  new: [
    {id: "4001", name: "新兴算法1", difficulty: "简单", category: "新兴"},
    {id: "4002", name: "量子计算入门", difficulty: "中等", category: "量子"},
    {id: "4003", name: "机器学习基础", difficulty: "中等", category: "AI"},
    {id: "4004", name: "区块链验证", difficulty: "困难", category: "区块链"},
    {id: "4005", name: "神经网络优化", difficulty: "困难", category: "AI"},
    {id: "4006", name: "大数据处理", difficulty: "中等", category: "大数据"},
    {id: "4007", name: "云计算部署", difficulty: "简单", category: "云"},
    {id: "4008", name: "AR开发", difficulty: "中等", category: "AR/VR"},
    {id: "4009", name: "物联网安全", difficulty: "困难", category: "IoT"},
    {id: "4010", name: "5G应用", difficulty: "简单", category: "网络"},
  ],
  weak: [
    {id: "2001", name: "最长回文子串", difficulty: "中等", category: "字符串"},
    {id: "2002", name: "KMP算法", difficulty: "困难", category: "字符串"},
    {id: "2003", name: "并查集应用", difficulty: "中等", category: "并查集"},
    {id: "2004", name: "线段树基础", difficulty: "困难", category: "线段树"},
    {id: "2005", name: "动态规划进阶", difficulty: "困难", category: "动态规划"},
    {id: "2006", name: "最小路径和", difficulty: "中等", category: "动态规划"},
    {id: "2007", name: "拓扑排序", difficulty: "中等", category: "图"},
    {id: "2008", name: "Dijkstra算法", difficulty: "困难", category: "图"},
    {id: "2009", name: "背包问题", difficulty: "中等", category: "动态规划"},
    {id: "2010", name: "trie树实现", difficulty: "中等", category: "字典树"},
  ],
};

export const DEFAULT_DASHBOARD_DATA: DashboardData = {
  user: {
    name: "用户名",
    studentId: "@20240400XX",
    avatarUrl: "/cool-ghost.png",
  },
  score: {
    value: 1200,
    recommendedRange: [1100, 1300],
  },
  difficultyBaseline: 1200,
  modules: {
    general: ["数组", "字符串"],
    weak: ["动态规划", "图"],
    classic: ["排序", "回溯", "图"],
    new: ["AI", "区块链", "AR/VR"],
  },
  problems: {
    classic: [...DEFAULT_PROBLEMS.classic],
    general: [...DEFAULT_PROBLEMS.general],
    new: [...DEFAULT_PROBLEMS.new],
    weak: [...DEFAULT_PROBLEMS.weak],
  },
};

// ... 保持 DashboardDataProvider 和 useDashboardData 不变 ...

interface DashboardState {
  data: DashboardData;
  loading: boolean;
  error?: string;
}

const DashboardDataContext = createContext<DashboardState>({
  data: DEFAULT_DASHBOARD_DATA,
  loading: false,
});

export function DashboardDataProvider({
  userId,
  children,
}: {
  userId: string;
  children: ReactNode;
}) {
  const [state, setState] = useState<DashboardState>({
    data: DEFAULT_DASHBOARD_DATA,
    loading: true,
  });

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const data = await fetchDashboardData(userId);
        if (!cancelled && data) {
          setState({data, loading: false});
        }
      } catch (error) {
        if (!cancelled) {
          setState({
            data: DEFAULT_DASHBOARD_DATA,
            loading: false,
            error: error instanceof Error ? error.message : String(error),
          });
        }
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [userId]);

  const value = useMemo(() => state, [state]);

  return (
    <DashboardDataContext.Provider value={value}>
      {children}
    </DashboardDataContext.Provider>
  );
}

export function useDashboardData() {
  return useContext(DashboardDataContext);
}

async function fetchDashboardData(userId: string): Promise<DashboardData> {
  const url = `${API_BASE_URL}/api-bsr/get_recommendations?id=${encodeURIComponent(userId)}`;
  const response = await fetch(url, {
    headers: {
      Accept: "application/json",
    },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`请求失败: ${response.status}`);
  }

  const payload = (await response.json()) as BackendResponse;
  if (!payload.success) {
    throw new Error("推荐接口返回失败");
  }

  return transformBackendResponse(payload);
}

function transformBackendResponse(payload: BackendResponse): DashboardData {
  // 使用后端返回的数据，如果不存在则使用默认值
  const user = payload.user ?? DEFAULT_DASHBOARD_DATA.user;
  const score = payload.score ?? DEFAULT_DASHBOARD_DATA.score;
  const modules = payload.modules ?? DEFAULT_DASHBOARD_DATA.modules;
  const recommendations = payload.recommendations ?? {};
  
  // 构建问题数据
  const problems: Record<ModuleKey, DashboardProblem[]> = {
    classic: mapProblems(recommendations.classic?.problems),
    weak: mapProblems(recommendations.weak?.problems),
    general: mapProblems(recommendations.general?.problems),
    new: mapProblems(recommendations.new?.problems),
  };

  return {
    user,
    score,
    difficultyBaseline: score.value,
    modules: {
      classic: modules.classic ?? DEFAULT_DASHBOARD_DATA.modules.classic,
      general: modules.general ?? DEFAULT_DASHBOARD_DATA.modules.general,
      new: modules.new ?? DEFAULT_DASHBOARD_DATA.modules.new,
      weak: modules.weak ?? DEFAULT_DASHBOARD_DATA.modules.weak,
    },
    problems,
  };
}

function mapProblems(list?: BackendProblem[]): DashboardProblem[] {
  if (!list || list.length === 0) {
    return [];
  }

  return list.map((item) => {
    // 确保ID是字符串类型
    const id = String(item.id);
    
    // 构建问题对象
    const problem: DashboardProblem = {
      id: id,
      name: item.name ?? "未知题目",
      category: item.category ?? "通用",
      difficulty: toDifficultyLabel(item.difficulty, item.rating),
      rating: item.rating,
    };
    
    // 如果有extra信息，也包含进来
    if (item.extra) {
      problem.extra = item.extra;
    }
    
    return problem;
  });
}

function toDifficultyLabel(fromBackend?: string, rating?: number): DifficultyLabel {
  // 首先检查后端返回的difficulty字段
  if (fromBackend === "简单" || fromBackend === "中等" || fromBackend === "困难") {
    return fromBackend;
  }

  // 如果没有difficulty字段但提供了rating，根据rating判断
  if (typeof rating === "number") {
    if (rating < 1000) {
      return "简单";
    }
    if (rating <= 1600) {
      return "中等";
    }
    return "困难";
  }

  // 如果提供了字符串但不是中文，尝试解析
  if (typeof fromBackend === "string") {
    const normalized = fromBackend.trim().toLowerCase();
    if (normalized.includes("easy") || normalized.includes("简单")) return "简单";
    if (normalized.includes("medium") || normalized.includes("mid") || normalized.includes("中等")) return "中等";
    if (normalized.includes("hard") || normalized.includes("困难")) return "困难";
  }

  // 默认返回中等
  return "中等";
}
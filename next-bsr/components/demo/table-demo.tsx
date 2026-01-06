import { Table, TableHeader, TableColumn, TableBody, TableRow, TableCell,Tooltip } from "@heroui/react";
import { useDashboardData, type DashboardProblem, type ModuleKey } from "@/lib/api/dashboard";
import { LinkPreview } from "@/components/ui/link-preview";

// 定义模块类型
type ModuleType = ModuleKey;

// 表格组件，接收题目数据和标题
interface ProblemTableProps {
  problems: DashboardProblem[];
  title: string;
}

const difficultyColors: Record<string, string> = {
  简单: "text-green-500",
  中等: "text-yellow-500",
  困难: "text-red-500",
};

function ProblemTable({ problems, title }: ProblemTableProps) {
  return (
    <div className="p-4">
      <Table
        isStriped
        hideHeader
        selectionMode="single"
        aria-label={`${title} table`}
        className="w-full"
      >
        <TableHeader>
          <TableColumn>ID</TableColumn>
          <TableColumn>题目名</TableColumn>
          <TableColumn>难度</TableColumn>
          <TableColumn>类别</TableColumn>
        </TableHeader>
        <TableBody>
          {problems.map((problem) => (
            <TableRow key={problem.id}>
              <TableCell className="text-1xl">
                <Tooltip content="ID" placement="top-start" delay={800}>
                  {problem.id}
                </Tooltip>
              </TableCell>
              <TableCell className="text-1xl">
                {" "}
                <Tooltip content="题目名称" placement="top-start" delay={800}>
                  <LinkPreview 
                    url={`https://www.buctcoder.com/problem.php?id=${problem.id}`}
                  >
                    {problem.name}
                  </LinkPreview>
                </Tooltip>
              </TableCell>
              <TableCell className={difficultyColors[problem.difficulty] || "text-1xl"}>
                <Tooltip content="难度" placement="top-start" delay={800}>
                  {problem.difficulty}
                </Tooltip>
              </TableCell>
              <TableCell className="text-1xl">
                <Tooltip content="类别" placement="top-start" delay={800}>
                  {problem.category}
                </Tooltip>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

// 主组件，根据模块类型参数返回对应的问题列表
interface TableDemoProps {
  module: ModuleType;
}

export default function TableDemo({ module }: TableDemoProps) {
  const { data } = useDashboardData();
  const titles: Record<ModuleType, string> = {
    general: "一般模块",
    weak: "薄弱模块",
    classic: "经典模块",
    new:"新题型模块"
  };

  const selectedProblems = data.problems[module] && data.problems[module].length > 0
    ? data.problems[module]
    : data.problems.general;
  const title = titles[module] || "一般模块";

  return <ProblemTable problems={selectedProblems} title={title} />;
}
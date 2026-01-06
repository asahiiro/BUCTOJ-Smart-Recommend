"use client";

import { format } from "date-fns";
import { zhCN } from "date-fns/locale"; // 导入中文本地化
import { useEffect, useState } from "react";

export function DateDisplay() {
  const [currentDate, setCurrentDate] = useState(new Date());

  // 格式化日期为“9月7日 星期日”格式
  const formattedDate = format(currentDate, "M/d", { locale: zhCN });

  return (
    <div>
      {formattedDate}
    </div>
  );
}
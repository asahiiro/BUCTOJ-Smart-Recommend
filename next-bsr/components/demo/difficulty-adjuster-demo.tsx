"use client";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { MagicCard } from "@/components/magicui/magic-card";
import { NumberTicker } from "@/components/magicui/number-ticker"; // 假设 NumberTicker 的路径正确
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import { AnimatedGradientText } from "../magicui/animated-gradient-text";
import { useDashboardData } from "@/lib/api/dashboard";

export function DifficultyAdjuster() {
  const { theme } = useTheme();
  const { data } = useDashboardData();
  const [difficulty, setDifficulty] = useState(data.difficultyBaseline);

  useEffect(() => {
    setDifficulty(data.difficultyBaseline);
  }, [data.difficultyBaseline]);

  const handleIncrease = () => {
    setDifficulty((prev) => prev + 100);
  };

  const handleDecrease = () => {
    setDifficulty((prev) => Math.max(prev - 100, 0)); // 防止难度低于 0
  };

  return (
    <Card className="p-0 max-w-sm w-full shadow border-none">
      <MagicCard
        gradientColor={theme === "dark" ? "#262626" : "#D9D9D955"}
        className="p-0"
      >
        <CardHeader className="border-b border-border p-4 [.border-b]:pb-4">
          <CardTitle>
            <AnimatedGradientText>难度基准</AnimatedGradientText>
          </CardTitle>
        </CardHeader>
        <CardContent className="p-4 flex flex-col items-center">
          <NumberTicker
            value={difficulty}
            className="text-3xl sm:text-4xl font-bold"
          />
        </CardContent>
        {/* <CardFooter className="p-4 border-t border-border [.border-t]:pt-4 flex justify-evenly">
          <Button variant="outline"  size="icon" className=" shadow rounded-full" onClick={handleDecrease}>
            <AnimatedGradientText className="text-2xl semi-bold">-</AnimatedGradientText>
          </Button>
          <Button variant="outline" size="icon" className=" shadow rounded-full" onClick={handleIncrease}>
            <AnimatedGradientText className="text-2xl semi-bold">+</AnimatedGradientText>
          </Button>
        </CardFooter> */}
      </MagicCard>
    </Card>
  );
}
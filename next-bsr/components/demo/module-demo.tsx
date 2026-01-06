"use client";

import { MagicCard } from "@/components/magicui/magic-card";
import { useTheme } from "next-themes";
import {
  Card,
  CardContent,
} from "@/components/ui/card";
import { AnimatedGradientText } from "../magicui/animated-gradient-text";
import { useDashboardData } from "@/lib/api/dashboard";


export function  ModuleDemo() {
  const { theme } = useTheme();
  const { data } = useDashboardData();
  const { general, weak , classic } = data.modules;
  const newModules = data.modules["new"]; // 使用方括号访问
  return (
    <Card className="p-0 max-w-sm w-full shadow border-none">
      <MagicCard
        gradientColor={theme === "dark" ? "#262626" : "#D9D9D955"}
        className="p-3 flex flex-col items-center"
      >
        <CardContent className="p-3 flex flex-col items-center">
          <AnimatedGradientText
            className={`text-xl sm:text-2xl font-semibold tracking-tight`}
          >
            一般模块
          </AnimatedGradientText>
          {general.join(" ")}
          <AnimatedGradientText
            className={`text-xl sm:text-2xl font-semibold tracking-tight mt-6`}
          >
            薄弱模块
          </AnimatedGradientText>
          {weak.join(" ")}
          <AnimatedGradientText
            className={`text-xl sm:text-2xl font-semibold tracking-tight mt-6`}
          >
            经典模块
          </AnimatedGradientText>
          {classic.join(" ")}
          <AnimatedGradientText
            className={`text-xl sm:text-2xl font-semibold tracking-tight mt-6`}
          >
            新模块
          </AnimatedGradientText>
          {newModules.join(" ")}
        </CardContent>
      </MagicCard>
    </Card>
  );
}
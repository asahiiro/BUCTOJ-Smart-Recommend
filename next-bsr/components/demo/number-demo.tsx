"use client";

import { MagicCard } from "@/components/magicui/magic-card";
import { useTheme } from "next-themes";
import { NumberTicker } from "../magicui/number-ticker";
import {
  Card,
  CardContent,
} from "@/components/ui/card";
import { AnimatedGradientText } from "../magicui/animated-gradient-text";
import { useDashboardData } from "@/lib/api/dashboard";


export function  NumberDemo() {
  const { theme } = useTheme();
  const { data } = useDashboardData();
  const {
    score: { value, recommendedRange },
  } = data;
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
            你的积分
          </AnimatedGradientText>

          <NumberTicker
            value={value}
            className={`text-2xl sm:text-3xl font-bold mt-2`}
          />
          <AnimatedGradientText
            className={`text-xl sm:text-2xl font-semibold tracking-tight mt-6`}
          >
            推荐难度区间
          </AnimatedGradientText>

          <span
            className={`flex items-baseline gap-1 text-2xl sm:text-3xl mt-2`}
          >
            <NumberTicker
              value={recommendedRange[0]}
              startValue={value}
              className={`text-2xl sm:text-3xl font-bold`}
            />
            ~
            <NumberTicker
              value={recommendedRange[1]}
              startValue={value}
              className={`text-2xl sm:text-3xl font-bold`}
            />
          </span>
        </CardContent>
      </MagicCard>
    </Card>
  );
}


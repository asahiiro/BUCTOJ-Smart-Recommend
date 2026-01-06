"use client";

import { useTheme } from "next-themes";
import { FlipWords } from "../ui/flip-words";
import { Highlighter } from "../magicui/highlighter";

export function TextDemo() {
  const { resolvedTheme } = useTheme();
  const shadowColor = resolvedTheme === "dark" ? "white" : "black";
  return (
    <div className="flex flex-col ">
      <h4 className="text-balance text-2xl font-semibold leading-none tracking-tighter p-2 sm:text-5xl md:text-6xl lg:text-7xl">
        <FlipWords words={["BUCTOJ", "Smart","Recommend","智能推荐"]} 
        />
        {/* <LineShadowText className="italic" shadowColor={shadowColor}>
          SRS
        </LineShadowText> */}
      </h4>
      <p className="mt-4 ml-2 text-balance text-lg sm:text-xl md:text-2xl text-gray-600 dark:text-gray-300">
        SRS(Smart Recommend System) 
        <Highlighter action="highlight" color="#FF9800">
          更精准、更高效！
        </Highlighter>
      </p>
      <p className="mt-2 ml-2 text-balance text-base sm:text-lg md:text-xl text-gray-500 dark:text-gray-400">
        为编程学习者提供题目
                <Highlighter action="underline" color="#9c40ff">
        个性化推荐
        </Highlighter>
        服务
      </p>
    </div>
  );
}
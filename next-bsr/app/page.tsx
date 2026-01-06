"use client";

import { HeroUIProvider } from "@heroui/react";
import { useSearchParams } from "next/navigation";
import { TextDemo } from "@/components/demo/text-demo";
import { cn } from "@/lib/utils";
import { GlobeDemo } from "@/components/demo/globe-demo";
import { TabsDemo } from "@/components/demo/tabs-demo";
import { AvatarDemo } from "@/components/demo/avatar-demo";
import { NumberDemo } from "@/components/demo/number-demo";
import { DifficultyAdjuster } from "@/components/demo/difficulty-adjuster-demo";
import { ModuleDemo } from "@/components/demo/module-demo";
import { DashboardDataProvider } from "@/lib/api/dashboard";
import { Suspense } from "react";

// 创建一个使用 useSearchParams 的子组件
function HomeContent() {
  const searchParams = useSearchParams();
  const userId = searchParams.get("id") || "2024040000";

  return (
    <DashboardDataProvider userId={userId}>
      <div className="flex">
        <aside className={cn("w-[300px] p-4", "flex flex-col space-y-4")}>
          <AvatarDemo />
          <NumberDemo />
          <DifficultyAdjuster />
        </aside>
        <main className="flex-1 p-4" suppressHydrationWarning>
          <header className="mb-4 flex items-center justify-between">
            <TextDemo />
          </header>
          <TabsDemo />
        </main>
        <aside className={cn("w-[300px] p-4", "flex flex-col space-y-4")}>
          <GlobeDemo />
          <ModuleDemo/>
        </aside>
      </div>
    </DashboardDataProvider>
  );
}

export default function Home() {
  return (
    <HeroUIProvider>
      <Suspense fallback={
        <div className="flex min-h-screen items-center justify-center">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-gray-900 mx-auto"></div>
            <p className="mt-4 text-lg">加载中...</p>
          </div>
        </div>
      }>
        <HomeContent />
      </Suspense>
    </HeroUIProvider>
  );
}
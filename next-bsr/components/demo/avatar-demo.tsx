"use client";

import { MagicCard } from "@/components/magicui/magic-card";
import { useTheme } from "next-themes";
import React from "react";
import {Card, CardHeader, Avatar} from "@heroui/react";
import { SparklesText } from "@/components/magicui/sparkles-text";
import { useDashboardData } from "@/lib/api/dashboard";

export function AvatarDemo() {
  const { theme } = useTheme();
  const { data } = useDashboardData();
  const { user } = data;
  return (
    <Card className="max-w-[340px]">
      <MagicCard
        gradientColor={theme === "dark" ? "#262626" : "#D9D9D955"}
        className="p-0"
      >
        <CardHeader className="justify-between">
          <div className="flex gap-5">
            <Avatar isBordered radius="full" size="lg" src={user.avatarUrl} />
            <div className="flex flex-col gap-1 items-start justify-center">
              <SparklesText
                sparklesCount={5}
                className={`text-1xl font-semibold leading-none text-default-600 `}
              >
                {user.name}
              </SparklesText>
              {/* <h4 className="text-medium font-semibold leading-none text-default-600">
                用户名
              </h4> */}
              <h5 className="text-small tracking-tight text-default-400">
                {user.studentId}
              </h5>
            </div>
          </div>
        </CardHeader>
      </MagicCard>
    </Card>
  );
}

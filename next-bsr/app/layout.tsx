import type { Metadata } from "next";
import { Inter, Noto_Sans_SC } from "next/font/google";
import { Viewport } from "next";
import { NavbarDemo } from "@/components/demo/nav-bar-demo";
import { ThemeProvider } from "@/components/magicui/theme-provider";
import { AuroraBackground } from "@/components/ui/aurora-background";

import "./globals.css";

export const viewport: Viewport = {
  themeColor: "black",
};

// 配置 Inter 字体（英文）
const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"], // 选择常用字重
});

// 配置 Noto Sans SC 字体（中文）
const notoSansSC = Noto_Sans_SC({
  variable: "--font-noto-sans-sc",
  subsets: ["latin"], // Noto Sans SC 包含中文支持，latin 用于 fallback
  weight: ["400", "500", "700"], // 选择常用字重
});

export const metadata: Metadata = {
  title: "BUCT 多目标题目推荐",
  description: "题目推荐系统",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN" suppressHydrationWarning>
      <body
        className={`${inter.variable} ${notoSansSC.variable} antialiased font-inter font-noto-sans-sc`}
      >
        <ThemeProvider
          attribute="class"
          defaultTheme="system"
          enableSystem
          disableTransitionOnChange
        >
          <AuroraBackground>
          <NavbarDemo />
          {children}
          </AuroraBackground>
        </ThemeProvider>
      </body>
    </html>
  );
}
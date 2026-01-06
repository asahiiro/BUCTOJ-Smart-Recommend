import type { NextConfig } from "next";

const nextConfig = {
  output: 'export',  // 启用静态导出
  trailingSlash: true,
  images: {
    unoptimized: true, // 静态导出时需要
  },
}

export default nextConfig;

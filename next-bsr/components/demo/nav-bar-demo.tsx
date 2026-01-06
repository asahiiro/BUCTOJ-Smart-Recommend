"use client";
import {
  Navbar,
  NavBody,
  NavItems,
  NavbarLogo,
  NavbarButton,
} from "@/components/ui/resizable-navbar";
import { useState } from "react";
import { AnimatedThemeToggler } from "../magicui/animated-theme-toggler";

export function NavbarDemo() {
  const navItems = [
    {
      name: "智能推荐",
      link: "http://111.228.59.119:91",
    },
    {
      name: "课程地图",
      link: "http://111.228.59.119:1340",
    },
    {
      name: "AI问答",
      link: "http://111.228.59.119:5443",
    },
    {
      name: "更多",
      link: "http://111.228.59.119:92",
    },
  ];

  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

  return (
    <div className="relative w-full">
      <Navbar>
        {/* Desktop Navigation */}
        <NavBody>
          <NavbarLogo />
          <NavItems items={navItems} />
          <div className="flex items-center gap-4">
            <NavbarButton variant="secondary">
              <AnimatedThemeToggler className="p-2 rounded-full hover:bg-gray-200 dark:hover:bg-gray-700" />
            </NavbarButton>
          </div>
        </NavBody>
      </Navbar>

      {/* Navbar */}
    </div>
  );
}

import {Tabs, Tab} from "@heroui/react";
import TableDemo from "./table-demo";
import { InteractiveHoverButton } from "@/components/magicui/interactive-hover-button";


export function TabsDemo() {
  return (
    <div className="flex w-full flex-col">
      <Tabs
        aria-label="Options"
        classNames={{
          tabList:
            "gap-6 w-full relative rounded-none p-0 border-b border-divider",
          tab: "max-w-fit px-0 h-12",
        }}
        color="default"
        variant="underlined"
        suppressHydrationWarning
      >
        <Tab
          key="Normal"
          title={
            <div className="flex items-center space-x-2">
              <InteractiveHoverButton>一般</InteractiveHoverButton>
            </div>
          }
          suppressHydrationWarning
        >
          <TableDemo module="general" />
        </Tab>
        <Tab
          key="Weak"
          title={
            <div className="flex items-center space-x-2">
              <InteractiveHoverButton>薄弱</InteractiveHoverButton>
            </div>
          }
          suppressHydrationWarning
        >
          <TableDemo module="weak" />
        </Tab>
        <Tab
          key="Classical"
          title={
            <div className="flex items-center space-x-2">
              <InteractiveHoverButton>经典</InteractiveHoverButton>
            </div>
          }
          suppressHydrationWarning
        >
          <TableDemo module="classic" />
        </Tab>
        <Tab
          key="new"
          title={
            <div className="flex items-center space-x-2">
              <InteractiveHoverButton>新题型</InteractiveHoverButton>
            </div>
          }
          suppressHydrationWarning
        >
          <TableDemo module="new" />
        </Tab>
      </Tabs>
    </div>
  );
}

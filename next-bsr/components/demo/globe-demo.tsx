import { DateDisplay } from "../magicui/date-display";
export function GlobeDemo() {
  return (
    <div
      className="relative flex w-full justify-center shadow overflow-hidden rounded-lg border bg-background pt-4 pb-4 md:pt-6 md:pb-8 opacity-85"
    >
      <span className=" pointer-events-none whitespace-pre-wrap bg-gradient-to-b from-gray-500 to-gray-300/80 bg-clip-text text-center text-6xl sm:text-7xl font-semibold leading-none text-transparent dark:from-white dark:to-slate-900/10">
        <DateDisplay />
      </span>
    </div>
  );
}


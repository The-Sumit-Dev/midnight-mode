import { BlurFade } from "@/components/BlurFade";
import { WavingHand } from "@/components/WavingHand";
import { ZigzagUnderline } from "@/components/ZigzagUnderline";
import { WorkspaceWidgets } from "@/components/WorkspaceWidgets";

export function DashboardHome() {
  return (
    <div className="p-6 md:p-8">
      <div className="mb-10">
        <BlurFade delay={0.05}>
          <div className="flex items-center gap-2.5">
            <div className="relative inline-block pb-3 pr-2">
              <h2 className="text-2xl md:text-3xl font-bold tracking-tight text-foreground">
                Hello Sumit
              </h2>
              <ZigzagUnderline
                className="absolute bottom-0 left-0 w-[calc(100%-0.5rem)] h-[7px] overflow-visible text-primary"
                delay={0.7}
              />
            </div>
            <WavingHand className="w-7 h-7 md:w-8 md:h-8 text-foreground" />
          </div>
        </BlurFade>
        <BlurFade delay={0.18}>
          <p className="mt-2 text-[15px] font-medium text-foreground/70">Nice to meet you.</p>
        </BlurFade>
      </div>

      <BlurFade delay={0.26}>
        <div className="mb-10">
          <WorkspaceWidgets />
        </div>
      </BlurFade>

      <div className="w-full bg-card rounded-xl border border-border/50 shadow-sm p-6">
        <div className="w-1/3 h-5 bg-black/5 dark:bg-white/5 rounded-md mb-6" />
        <div className="w-full h-[1px] bg-border/50 mb-6" />
        <div className="flex flex-col gap-4">
          <div className="w-full h-12 bg-black/5 dark:bg-white/5 rounded-lg" />
          <div className="w-full h-12 bg-black/5 dark:bg-white/5 rounded-lg" />
          <div className="w-full h-12 bg-black/5 dark:bg-white/5 rounded-lg" />
          <div className="w-full h-12 bg-black/5 dark:bg-white/5 rounded-lg" />
        </div>
      </div>
    </div>
  );
}

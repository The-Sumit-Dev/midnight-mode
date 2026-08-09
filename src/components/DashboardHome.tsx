import { BlurFade } from "@/components/BlurFade";
import { WavingHand } from "@/components/WavingHand";
import { ZigzagUnderline } from "@/components/ZigzagUnderline";
import { WorldMap } from "@/components/WorldMap";
import { VisitorsTable } from "@/components/VisitorsTable";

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

      <BlurFade delay={0.28}>
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
          <div className="rounded-xl border border-border/50 bg-card p-4 shadow-sm">
            <p className="mb-3 text-[13px] font-bold text-foreground">Visitors by country</p>
            <WorldMap />
          </div>
          <div className="rounded-xl border border-border/50 bg-card p-4 shadow-sm">
            <p className="mb-3 text-[13px] font-bold text-foreground">Recent visitors</p>
            <VisitorsTable />
          </div>
        </div>
      </BlurFade>
    </div>
  );
}

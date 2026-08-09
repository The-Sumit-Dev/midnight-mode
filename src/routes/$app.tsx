import { createFileRoute, notFound } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { WorkspaceShell } from "@/components/WorkspaceShell";
import { RippleLoader } from "@/components/RippleLoader";
import { navItems, workspaceIds } from "@/components/SidebarNav";
import { ContactsTable } from "@/components/ContactsTable";
import { CalendarPanel } from "@/components/CalendarPanel";
import { GmailList } from "@/components/GmailList";
import { KeepNotes } from "@/components/KeepNotes";
import { BlurFade } from "@/components/BlurFade";
import { ZigzagUnderline } from "@/components/ZigzagUnderline";



export const Route = createFileRoute("/$app")({
  beforeLoad: ({ params }) => {
    if (!(workspaceIds as readonly string[]).includes(params.app)) throw notFound();
  },
  head: ({ params }) => {
    const name = params.app.charAt(0).toUpperCase() + params.app.slice(1);
    const title = `${name} — CUBIX Workspace`;
    const description = `Open ${name} inside CUBIX, your unified Google Workspace command center.`;
    return {
      meta: [
        { title },
        { name: "description", content: description },
        { property: "og:title", content: title },
        { property: "og:description", content: description },
        { property: "og:type", content: "website" },
        { name: "twitter:card", content: "summary_large_image" },
      ],
    };
  },
  component: WorkspacePage,
});

function WorkspacePage() {
  const { app } = Route.useParams();
  const item = navItems.find((i) => i.id === app)!;
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    const timer = setTimeout(() => setLoading(false), 1800);
    return () => clearTimeout(timer);
  }, [app]);

  return (
    <WorkspaceShell activeId={app}>
      {loading ? (
        <div className="flex h-full w-full items-center justify-center">
          <RippleLoader icon={item.icon} label={item.title} />
        </div>
      ) : (
        <div className="p-6 md:p-8">
          <BlurFade delay={0.05}>
            <div className="flex items-center gap-2.5">
              <item.icon className="w-7 h-7 md:w-8 md:h-8" />
              <div className="relative inline-block pb-3 pr-2">
                <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-foreground">
                  {item.title}
                </h1>
                <ZigzagUnderline
                  className="absolute bottom-0 left-0 w-[calc(100%-0.5rem)] h-[7px] overflow-visible text-primary"
                  delay={0.7}
                />
              </div>
            </div>
          </BlurFade>
          {app !== "contacts" && app !== "calendar" && app !== "gmail" && app !== "keep" && (
            <BlurFade delay={0.18}>
              <p className="mt-2 text-[15px] font-medium text-foreground/70">
                {item.title} is ready. Content for this workspace will appear here.
              </p>
            </BlurFade>
          )}

          <div className="mt-8">
            {app === "contacts" ? (
              <ContactsTable />
            ) : app === "calendar" ? (
              <CalendarPanel />
            ) : app === "gmail" ? (
              <GmailList />
            ) : app === "keep" ? (
              <KeepNotes />
            ) : (
              <div className="w-full bg-card rounded-xl border border-border/50 shadow-sm p-6">
                <div className="w-1/3 h-5 bg-black/5 dark:bg-white/5 rounded-md mb-6" />
                <div className="w-full h-[1px] bg-border/50 mb-6" />
                <div className="flex flex-col gap-4">
                  <div className="w-full h-12 bg-black/5 dark:bg-white/5 rounded-lg" />
                  <div className="w-full h-12 bg-black/5 dark:bg-white/5 rounded-lg" />
                  <div className="w-full h-12 bg-black/5 dark:bg-white/5 rounded-lg" />
                </div>
              </div>
            )}
          </div>
        </div>

      )}
    </WorkspaceShell>
  );
}

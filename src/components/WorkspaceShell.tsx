import React, { useState } from "react";
import { PanelLeftClose, PanelLeftOpen, Command, X } from "lucide-react";
import { useNavigate } from "@tanstack/react-router";
import { ActionSearchBar } from "@/components/ActionSearchBar";
import { SearchIcon } from "@/components/NavIcons";
import { SidebarNav, navItems, workspaceIds } from "@/components/SidebarNav";

/**
 * Persistent workspace chrome: sidebar + header. Route content renders in the
 * body area, which fills the space left of the sidebar and below the header so
 * loaders can be centered inside it.
 */
export function WorkspaceShell({
  activeId,
  children,
}: {
  activeId: string;
  children: React.ReactNode;
}) {
  const [isOpen, setIsOpen] = useState(true);
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const navigate = useNavigate();
  const activeWorkspace = "CUBIX";

  const activeItem = navItems.find((i) => i.id === activeId);
  const activeTitle = activeItem ? activeItem.title : "Dashboard";

  const handleSelect = (id: string) => {
    if (id === "search") {
      setIsSearchOpen(true);
      return;
    }
    if ((workspaceIds as readonly string[]).includes(id)) {
      navigate({ to: "/$app", params: { app: id } });
      return;
    }
    navigate({ to: "/" });
  };

  return (
    <div className="relative flex w-full h-screen overflow-hidden bg-background">
      <aside
        className={`h-screen transition-all duration-300 ease-in-out shrink-0 overflow-hidden bg-card/50 border-r border-border/50 ${
          isOpen ? "w-[260px] opacity-100" : "w-0 opacity-0 border-none"
        }`}
      >
        <SidebarNav
          className="w-[260px] border-none bg-transparent"
          activeId={activeId}
          onSelect={handleSelect}
          activeWorkspace={activeWorkspace}
        />
      </aside>

      <div className="flex-1 bg-black/[0.02] dark:bg-white/[0.02] flex flex-col min-w-0 transition-all duration-300">
        <header className="h-14 border-b border-border/50 flex items-center px-4 justify-between bg-card shrink-0 z-30">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setIsOpen(!isOpen)}
              className="p-1.5 rounded-md text-muted-foreground hover:bg-black/5 dark:hover:bg-white/5 hover:text-foreground transition-colors"
            >
              {isOpen ? (
                <PanelLeftClose className="w-[18px] h-[18px]" strokeWidth={1.5} />
              ) : (
                <PanelLeftOpen className="w-[18px] h-[18px]" strokeWidth={1.5} />
              )}
            </button>
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <span className="truncate">{activeWorkspace}</span>
              <span>/</span>
              <span className="font-medium text-foreground truncate">{activeTitle}</span>
            </div>
          </div>

          <div className="flex flex-1 items-center justify-end gap-3 min-w-0 pl-4">
            <div className="hidden w-full max-w-md md:block">
              <ActionSearchBar />
            </div>
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary text-[11px] font-semibold text-primary-foreground ring-1 ring-border/60">
              AK
            </div>
          </div>
        </header>

        <main className="flex-1 min-h-0 overflow-y-auto">{children}</main>
      </div>

      {isSearchOpen && (
        <div className="fixed inset-0 z-50 flex items-start justify-center pt-[15vh] bg-background/40 backdrop-blur-sm px-4">
          <div className="absolute inset-0" onClick={() => setIsSearchOpen(false)} />
          <div className="relative w-full max-w-xl bg-card border border-border/50 rounded-xl shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-200">
            <div className="flex items-center px-4 border-b border-border/50">
              <SearchIcon className="w-[18px] h-[18px] text-muted-foreground/70 mr-3 shrink-0" />
              <input
                autoFocus
                className="flex-1 bg-transparent py-4 outline-none text-[14px] text-foreground placeholder:text-muted-foreground/50"
                placeholder="Search projects, docs, or actions..."
              />
              <kbd
                onClick={() => setIsSearchOpen(false)}
                className="hidden sm:inline-flex items-center justify-center h-5 px-1.5 ml-2 text-[10px] font-medium font-mono text-muted-foreground/70 bg-black/5 dark:bg-white/10 border border-black/10 dark:border-white/10 rounded-[4px] cursor-pointer hover:text-foreground hover:bg-black/10 dark:hover:bg-white/20 transition-colors"
              >
                ESC
              </kbd>
              <button
                onClick={() => setIsSearchOpen(false)}
                className="ml-3 p-1 rounded-md text-muted-foreground/70 hover:bg-black/5 dark:hover:bg-white/10 hover:text-foreground transition-colors"
              >
                <X className="w-[18px] h-[18px]" strokeWidth={1.5} />
              </button>
            </div>
            <div className="p-2 py-8 flex flex-col items-center justify-center">
              <Command className="w-6 h-6 text-muted-foreground/30 mb-2" strokeWidth={1.5} />
              <p className="text-[13px] text-muted-foreground font-medium">
                Type a command or search...
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

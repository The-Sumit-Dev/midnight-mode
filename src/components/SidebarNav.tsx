import React, { useState } from "react";
import { CubixLogo } from "@/components/CubixLogo";
import { NotificationList } from "@/components/NotificationList";
import { SearchIcon, HomeIcon, ExitIcon } from "@/components/NavIcons";



import {
  GmailLogo,
  GoogleCalendarLogo,
  GoogleContactsLogo,
  GoogleDriveLogo,
  GoogleKeepLogo,
} from "@/components/GoogleLogos";

export type NavItemData = {
  id: string;
  title: string;
  icon: React.ElementType;
  brand?: boolean;
  badge?: number | string;
  shortcut?: string;
  children?: NavItemData[];
};

export type NavGroupData = {
  heading?: string;
  items: NavItemData[];
};

const mockNavGroups: NavGroupData[] = [
  {
    items: [
      { id: "search", title: "Search", icon: SearchIcon, brand: true, shortcut: "⌘K" },
      { id: "home", title: "Home", icon: HomeIcon, brand: true },

    ],
  },
  {
    heading: "Workspace",
    items: [
      { id: "drive", title: "My Drive", icon: GoogleDriveLogo, brand: true },
      { id: "gmail", title: "Gmail", icon: GmailLogo, brand: true },
      { id: "contacts", title: "My Contacts", icon: GoogleContactsLogo, brand: true },
      { id: "keep", title: "Keep", icon: GoogleKeepLogo, brand: true },
      { id: "calendar", title: "My Calendar", icon: GoogleCalendarLogo, brand: true },
    ],
  },
];

const mockBottomItems: NavItemData[] = [
  { id: "logout", title: "Log out", icon: ExitIcon, brand: true },
];



function WorkspaceSwitcher({ selected }: { selected?: string | undefined }) {
  const current = selected || "CUBIX";

  return (
    <div className="flex items-center justify-between px-2 py-2 mb-4 rounded-lg select-none">
      <div className="flex items-center gap-3 min-w-0">
        <CubixLogo className="w-8 h-8 shrink-0 text-foreground" />


        <div className="flex flex-col overflow-hidden min-w-0">
          <span className="text-[13px] font-bold leading-none text-foreground truncate">
            {current}
          </span>
        </div>

      </div>
    </div>
  );
}


function NavItem({
  item,
  activeId,
  onSelect,
}: {
  item: NavItemData;
  activeId: string;
  onSelect: (id: string) => void;
}) {
  const isActive = activeId === item.id;

  return (
    <div className="flex flex-col w-full">
      <div
        className={`group flex items-center justify-between gap-2 px-2.5 py-[7px] rounded-[6px] cursor-pointer transition-all duration-200 select-none
          ${
            isActive
              ? "bg-black/5 dark:bg-white/10 text-foreground font-bold"
              : "text-foreground/80 font-semibold hover:bg-black/5 dark:hover:bg-white/5 hover:text-foreground"
          }
        `}
        onClick={() => onSelect(item.id)}

      >
        <div className="flex items-center gap-2.5 min-w-0">
          {item.brand ? (
            <item.icon className="w-[17px] h-[17px] shrink-0" />
          ) : (
            <item.icon
              className={`w-[16px] h-[16px] shrink-0 transition-colors
                ${isActive ? "text-foreground" : "text-foreground/60 group-hover:text-foreground"}
              `}
              strokeWidth={1.5}
            />
          )}
          <span className="text-[13px] leading-5 truncate">{item.title}</span>

        </div>


        <div className="flex items-center gap-2 shrink-0">
          {item.shortcut && (
            <kbd className="hidden group-hover:inline-flex items-center justify-center h-5 px-1.5 text-[10px] font-medium font-mono text-foreground/70 bg-background/70 border border-border/50 rounded-[4px] shadow-xs">
              {item.shortcut}
            </kbd>
          )}
          {item.badge && (
            <span className="flex items-center justify-center min-w-[20px] h-5 px-1.5 text-[10px] font-medium rounded-full bg-primary/10 text-primary">
              {item.badge}
            </span>
          )}
        </div>
      </div>
    </div>
  );
}

export function SidebarNav({
  className = "",
  activeId,
  onSelect,
  activeWorkspace,
}: {
  className?: string;
  activeId?: string | undefined;
  onSelect?: ((id: string) => void) | undefined;
  activeWorkspace?: string | undefined;
}) {
  const [internalId, setInternalId] = useState("home");
  const currentId = activeId !== undefined ? activeId : internalId;
  const handleSelect = onSelect || setInternalId;

  return (
    <div
      className={`flex flex-col w-[260px] h-full bg-card/50 border-r border-border/50 p-3 font-sans ${className}`}
    >
      <WorkspaceSwitcher selected={activeWorkspace} />

      <nav className="flex-1 overflow-visible flex flex-col gap-4 mt-2">
        {mockNavGroups.map((group, idx) => (
          <div key={idx} className="flex flex-col gap-0.5">
            {group.heading && (
              <span className="px-2.5 mb-1 text-[11px] font-bold tracking-wider text-foreground/60 uppercase">
                {group.heading}
              </span>
            )}
            {group.items.map((item) => (
              <NavItem key={item.id} item={item} activeId={currentId} onSelect={handleSelect} />
            ))}
          </div>
        ))}
      </nav>

      <div className="mt-auto flex flex-col gap-2">
        <NotificationList />
        <div className="pt-3 border-t border-border/50 flex flex-col gap-0.5">
          {mockBottomItems.map((item) => (
            <NavItem key={item.id} item={item} activeId={currentId} onSelect={handleSelect} />
          ))}
        </div>
      </div>

    </div>
  );
}

const allItems = [...mockNavGroups.flatMap((g) => g.items), ...mockBottomItems];

const flattenItems = (items: NavItemData[]): NavItemData[] => {
  return items.reduce((acc, item) => {
    acc.push(item);
    if (item.children) acc.push(...flattenItems(item.children));
    return acc;
  }, [] as NavItemData[]);
};

export const navItems = flattenItems(allItems);

export const workspaceIds = ["drive", "gmail", "contacts", "keep", "calendar"] as const;


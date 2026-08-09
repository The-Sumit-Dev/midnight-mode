import React, { useState, useEffect } from "react";
import { Input } from "@/components/ui/input";
import { motion, AnimatePresence } from "framer-motion";
import { Send } from "lucide-react";
import { SearchIcon } from "@/components/NavIcons";
import {
  GmailLogo,
  GoogleCalendarLogo,
  GoogleContactsLogo,
  GoogleDriveLogo,
  GoogleKeepLogo,
} from "@/components/GoogleLogos";

function useDebounce<T>(value: T, delay: number = 500): T {
  const [debouncedValue, setDebouncedValue] = useState(value);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedValue(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);

  return debouncedValue;
}

export interface Action {
  id: string;
  label: string;
  icon: React.ReactNode;
  description?: string;
  short?: string;
  end?: string;
}

interface SearchResult {
  actions: Action[];
}

const allActions: Action[] = [
  {
    id: "1",
    label: "/drive",
    icon: <GoogleDriveLogo className="h-4 w-4" />,
    description: "Search files in Drive",
    short: "⌘D",
    end: "Drive",
  },
  {
    id: "2",
    label: "/gmail",
    icon: <GmailLogo className="h-4 w-4" />,
    description: "Search mail in Gmail",
    short: "⌘G",
    end: "Gmail",
  },
  {
    id: "3",
    label: "/contacts",
    icon: <GoogleContactsLogo className="h-4 w-4" />,
    description: "Find people in Contacts",
    short: "⌘P",
    end: "Contacts",
  },
  {
    id: "4",
    label: "/keep",
    icon: <GoogleKeepLogo className="h-4 w-4" />,
    description: "Search notes in Keep",
    short: "⌘N",
    end: "Keep",
  },
  {
    id: "5",
    label: "/calendar",
    icon: <GoogleCalendarLogo className="h-4 w-4" />,
    description: "Search events in Calendar",
    short: "⌘E",
    end: "Calendar",
  },
];

export function ActionSearchBar({ actions = allActions }: { actions?: Action[] }) {
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<SearchResult | null>(null);
  const [isFocused, setIsFocused] = useState(false);
  const [selectedAction, setSelectedAction] = useState<Action | null>(null);
  const debouncedQuery = useDebounce(query, 200);

  useEffect(() => {
    if (!isFocused) {
      setResult(null);
      return;
    }

    if (!debouncedQuery) {
      setResult({ actions });
      return;
    }

    const normalizedQuery = debouncedQuery.toLowerCase().trim();
    setResult({
      actions: actions.filter(
        (a) =>
          a.label.toLowerCase().includes(normalizedQuery) ||
          (a.description ?? "").toLowerCase().includes(normalizedQuery),
      ),
    });
  }, [debouncedQuery, isFocused, actions]);

  const container = {
    hidden: { opacity: 0, height: 0 },
    show: {
      opacity: 1,
      height: "auto" as const,
      transition: { height: { duration: 0.4 }, staggerChildren: 0.1 },
    },
    exit: {
      opacity: 0,
      height: 0,
      transition: { height: { duration: 0.3 }, opacity: { duration: 0.2 } },
    },
  };

  const item = {
    hidden: { opacity: 0, y: 20 },
    show: { opacity: 1, y: 0, transition: { duration: 0.3 } },
    exit: { opacity: 0, y: -10, transition: { duration: 0.2 } },
  };

  return (
    <div className="relative w-full">
      <div className="relative">
        <Input
          type="text"
          value={query}
          placeholder="Type / for commands…"
          onChange={(e) => setQuery(e.target.value)}
          onFocus={() => {
            setSelectedAction(null);
            setIsFocused(true);
          }}
          onBlur={() => setTimeout(() => setIsFocused(false), 200)}
          className="h-8 rounded-md pl-3 pr-9 text-sm focus-visible:ring-offset-0"
        />
        <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2">
          <AnimatePresence mode="popLayout">
            {query.length > 0 ? (
              <motion.div
                key="send"
                initial={{ y: -20, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                exit={{ y: 20, opacity: 0 }}
                transition={{ duration: 0.2 }}
              >
                <Send className="h-4 w-4 text-muted-foreground" />
              </motion.div>
            ) : (
              <motion.div
                key="search"
                initial={{ y: -20, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                exit={{ y: 20, opacity: 0 }}
                transition={{ duration: 0.2 }}
              >
                <SearchIcon className="h-4 w-4 text-muted-foreground" />
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>

      <AnimatePresence>
        {isFocused && result && !selectedAction && (
          <motion.div
            className="absolute left-0 right-0 top-[calc(100%+6px)] z-50 overflow-hidden rounded-lg border border-border/50 bg-card shadow-xl"
            variants={container}
            initial="hidden"
            animate="show"
            exit="exit"
          >
            <motion.ul className="py-1">
              {result.actions.map((action) => (
                <motion.li
                  key={action.id}
                  variants={item}
                  layout
                  onClick={() => setSelectedAction(action)}
                  className="flex cursor-pointer items-center justify-between gap-2 px-3 py-2 hover:bg-black/5 dark:hover:bg-white/5"
                >
                  <div className="flex min-w-0 items-center gap-2">
                    {action.icon}
                    <span className="truncate text-[13px] font-medium text-foreground">
                      {action.label}
                    </span>
                    <span className="truncate text-[11px] text-muted-foreground">
                      {action.description}
                    </span>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <span className="font-mono text-[10px] text-muted-foreground">
                      {action.short}
                    </span>
                    <span className="text-[10px] text-muted-foreground/60">{action.end}</span>
                  </div>
                </motion.li>
              ))}
            </motion.ul>
            <div className="flex items-center justify-between border-t border-border/50 px-3 py-2 text-[10px] text-muted-foreground">
              <span>Press ⌘K to open commands</span>
              <span>ESC to cancel</span>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default ActionSearchBar;

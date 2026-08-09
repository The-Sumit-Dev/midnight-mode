import { useState } from "react";
import { Star, Archive, Trash2, Clock } from "lucide-react";
import { Checkbox } from "@/components/ui/checkbox";
import { cn } from "@/lib/utils";

type Email = {
  id: number;
  sender: string;
  count?: number;
  badge?: string;
  subject: string;
  preview: string;
  time: string;
  unread: boolean;
  unsubscribe?: boolean;
};

const emails: Email[] = [
  {
    id: 1,
    sender: "ChatGPT",
    subject: "More access to advanced tools",
    preview: "Create more images, upload more files, and send more messages wi…",
    time: "",
    unread: false,
    unsubscribe: true,
  },
  {
    id: 2,
    sender: "DigitalOcean",
    badge: "New",
    subject: "Open-weight models ramp up performance",
    preview: "Run Kimi K3 on DigitalOcean Inference Engine",
    time: "02:34",
    unread: true,
  },
  {
    id: 3,
    sender: "Cloudflare",
    badge: "New",
    subject: "You're invited to Cloudflare Connect 2026",
    preview: "Three days to learn, connect, and build - October 19-21 at Moscone West, San Fr…",
    time: "6 Aug",
    unread: true,
  },
  {
    id: 4,
    sender: "Cloudflare",
    badge: "New",
    subject: "It's Agents Week.",
    preview: "Don't miss this week's ships and updates (Plus: $100 off Cloudflare Connect).",
    time: "4 Aug",
    unread: true,
  },
  {
    id: 5,
    sender: "DigitalOcean",
    badge: "New",
    subject: "The DigitalOcean Newsletter: July 2026",
    preview: "Kimi K3 arrives on Inference Engine, plus new models from Anthropic and OpenAI, a…",
    time: "30 Jul",
    unread: true,
  },
  {
    id: 6,
    sender: "GitHub",
    badge: "New",
    subject: "You have codespaces that are about to be deleted",
    preview: "You have codespaces that will soon be deleted Hi @Sumitapse, Some of…",
    time: "29 Jul",
    unread: true,
  },
  {
    id: 7,
    sender: "Google",
    count: 3,
    badge: "New",
    subject: "Your new family group member",
    preview: "Sumit Kumar joined your family group sumit.dev.project@gmail.com Dear Sumit, Sumit Kuma…",
    time: "28 Jul",
    unread: true,
  },
  {
    id: 8,
    sender: "The Higgsfield …",
    badge: "New",
    subject: "Updates to how the platform works, and to our Terms & Privacy",
    preview: "Hi there, We're updating our Terms of Use and Privacy Poli…",
    time: "28 Jul",
    unread: true,
  },
  {
    id: 9,
    sender: "Google Payments",
    subject: "YouTube: Unable to complete refund",
    preview: "YouTube Let's fix your ₹2.00 refund from Google We were unable to complete your refun…",
    time: "26 Jul",
    unread: false,
  },
];

export function GmailList() {
  const [starred, setStarred] = useState<number[]>([]);
  const [selected, setSelected] = useState<number[]>([]);

  const toggle = (list: number[], id: number) =>
    list.includes(id) ? list.filter((x) => x !== id) : [...list, id];

  return (
    <div className="overflow-hidden rounded-xl border border-border/50 bg-card shadow-sm">
      <ul className="divide-y divide-border/40">
        {emails.map((e) => (
          <li
            key={e.id}
            className={cn(
              "group flex items-center gap-3 px-3 py-2.5 transition-colors cursor-pointer",
              e.unread ? "bg-card hover:bg-muted/50" : "bg-muted/40 hover:bg-muted/60",
            )}
          >
            <Checkbox
              checked={selected.includes(e.id)}
              onCheckedChange={() => setSelected((s) => toggle(s, e.id))}
              className="shrink-0"
              aria-label={`Select email from ${e.sender}`}
            />
            <button
              onClick={() => setStarred((s) => toggle(s, e.id))}
              className="shrink-0 text-muted-foreground/60 hover:text-yellow-500 transition-colors"
              aria-label="Star email"
            >
              <Star
                className={cn(
                  "h-4 w-4",
                  starred.includes(e.id) && "fill-yellow-400 text-yellow-400",
                )}
              />
            </button>

            <div className="flex w-[190px] shrink-0 items-center gap-2 min-w-0">
              <span
                className={cn(
                  "truncate text-[13px]",
                  e.unread ? "font-bold text-foreground" : "text-foreground/70",
                )}
              >
                {e.sender}
              </span>
              {e.count && (
                <span className="text-[11px] text-foreground/50">{e.count}</span>
              )}
              {e.badge && (
                <span className="shrink-0 rounded-full bg-primary px-2 py-0.5 text-[10px] font-semibold text-primary-foreground">
                  {e.badge}
                </span>
              )}
            </div>

            <p className="flex-1 truncate text-[13px] min-w-0">
              <span
                className={cn(
                  e.unread ? "font-bold text-foreground" : "font-medium text-foreground/80",
                )}
              >
                {e.subject}
              </span>
              <span className="text-foreground/50"> - {e.preview}</span>
            </p>

            <div className="ml-auto flex shrink-0 items-center gap-1">
              {e.unsubscribe && (
                <span className="mr-1 rounded-md border border-border px-2 py-1 text-[11px] font-medium text-foreground/70">
                  Unsubscribe
                </span>
              )}
              <span className="w-[52px] text-right text-[11px] font-medium text-foreground/60 group-hover:hidden">
                {e.time}
              </span>
              <div className="hidden items-center gap-1 group-hover:flex">
                <button className="rounded p-1 text-foreground/60 hover:bg-black/5 dark:hover:bg-white/10" aria-label="Archive">
                  <Archive className="h-4 w-4" />
                </button>
                <button className="rounded p-1 text-foreground/60 hover:bg-black/5 dark:hover:bg-white/10" aria-label="Delete">
                  <Trash2 className="h-4 w-4" />
                </button>
                <button className="rounded p-1 text-foreground/60 hover:bg-black/5 dark:hover:bg-white/10" aria-label="Snooze">
                  <Clock className="h-4 w-4" />
                </button>
              </div>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default GmailList;

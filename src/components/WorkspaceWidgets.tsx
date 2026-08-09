import { ArrowUpRight, Mail, StickyNote, FileText } from "lucide-react";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import {
  GmailLogo,
  GoogleContactsLogo,
  GoogleDriveLogo,
  GoogleKeepLogo,
} from "@/components/GoogleLogos";

type Email = { subject: string };
type Note = { title: string };
type DriveFile = { name: string; updated: string };
type Contact = { name: string; added: string; avatar: string };

type Widget = {
  id: string;
  title: string;
  href: string;
  Logo: React.ElementType;
  subtitle: string;
  stats: { label: string; value: string }[];
  recentEmails?: Email[];
  recentNotes?: Note[];
  recentFile?: DriveFile;
  recentContacts?: Contact[];
};

const widgets: Widget[] = [
  {
    id: "gmail",
    title: "Gmail",
    subtitle: "Recent emails",
    href: "https://mail.google.com",
    Logo: GmailLogo,
    stats: [],
    recentEmails: [
      { subject: "Project update — Q3 roadmap" },
      { subject: "Invoice #4820 from Design Studio" },
      { subject: "Weekly sync: product & design" },
    ],
  },
  {
    id: "drive",
    title: "Drive",
    subtitle: "Files & storage",
    href: "https://drive.google.com",
    Logo: GoogleDriveLogo,
    stats: [],
    recentFile: { name: "Q3 Roadmap.pdf", updated: "2h ago" },
  },
  {
    id: "keep",
    title: "Keep",
    subtitle: "Notes at a glance",
    href: "https://keep.google.com",
    Logo: GoogleKeepLogo,
    stats: [],
    recentNotes: [
      { title: "Groceries for the weekend" },
      { title: "Standup talking points" },
      { title: "Book flight to Berlin" },
    ],
  },
  {
    id: "contacts",
    title: "Contacts",
    subtitle: "People directory",
    href: "https://contacts.google.com",
    Logo: GoogleContactsLogo,
    stats: [],
    recentContacts: [
      {
        name: "Alex Johnson",
        added: "Added 2d ago",
        avatar:
          "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=96&h=96&dpr=2&q=80",
      },
      {
        name: "Sarah Chen",
        added: "Added 5d ago",
        avatar:
          "https://images.unsplash.com/photo-1519699047748-de8e457a634e?w=96&h=96&dpr=2&q=80",
      },
      {
        name: "David Kim",
        added: "Added 1w ago",
        avatar:
          "https://images.unsplash.com/photo-1607990281513-2c110a25bd8c?w=96&h=96&dpr=2&q=80",
      },
    ],
  },
];

const STORAGE_USAGE = 75;

function storageTone(value: number) {
  if (value >= 80) return "destructive" as const;
  if (value >= 50) return "secondary" as const;
  return "default" as const;
}

function storageText(value: number) {
  if (value >= 80) return "High";
  if (value >= 50) return "Medium";
  return "Low";
}

export function WorkspaceWidgets() {
  return (
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      {widgets.map((w) => (
        <a
          key={w.id}
          href={w.href}
          target="_blank"
          rel="noreferrer"
          className="group relative flex flex-col overflow-hidden rounded-xl border border-border/50 bg-card p-4 shadow-sm transition-shadow hover:shadow-md"
        >
          <div className="flex items-start justify-between gap-3">
            <div className="flex min-w-0 items-start gap-2.5">
              <w.Logo className="mt-0.5 h-[18px] w-[18px] shrink-0 text-foreground/80" />
              <div className="min-w-0">
                <p className="truncate text-[13px] font-bold text-foreground">{w.title}</p>
                <p className="truncate text-[11px] text-foreground/55">{w.subtitle}</p>
              </div>
            </div>

            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-foreground text-background transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5">
              <ArrowUpRight className="h-4 w-4" />
            </span>
          </div>

          {w.id === "gmail" && w.recentEmails ? (
            <div className="mt-4 flex flex-col gap-2">
              {w.recentEmails.slice(0, 3).map((email, i) => (
                <div
                  key={i}
                  className="flex items-center gap-2.5 min-w-0 rounded-lg bg-muted/60 px-2.5 py-2 transition-colors group-hover:bg-muted"
                >
                  <span className="relative flex h-6 w-6 shrink-0 items-center justify-center text-foreground">
                    <Mail className="h-3.5 w-3.5" />
                    <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full bg-green-500 animate-pulse ring-2 ring-background" />
                  </span>
                  <p className="truncate text-[12px] font-medium text-foreground/80">
                    {email.subject}
                  </p>
                </div>
              ))}
            </div>
          ) : w.id === "keep" && w.recentNotes ? (
            <div className="mt-4 flex flex-col gap-2">
              {w.recentNotes.slice(0, 3).map((note, i) => (
                <div
                  key={i}
                  className="flex items-center gap-2.5 min-w-0 rounded-lg bg-muted/60 px-2.5 py-2 transition-colors group-hover:bg-muted"
                >
                  <StickyNote className="h-3.5 w-3.5 shrink-0 text-foreground" />
                  <p className="truncate text-[12px] font-medium text-foreground/80">
                    {note.title}
                  </p>
                </div>
              ))}
            </div>
          ) : w.id === "contacts" && w.recentContacts ? (
            <div className="mt-4 flex flex-col gap-2">
              {w.recentContacts.slice(0, 3).map((c, i) => (
                <div key={i} className="flex items-center gap-2.5 min-w-0">
                  <Avatar className="h-7 w-7 shrink-0">
                    <AvatarImage src={c.avatar} alt={c.name} />
                    <AvatarFallback className="text-[10px]">
                      {c.name
                        .split(" ")
                        .map((n) => n[0])
                        .join("")}
                    </AvatarFallback>
                  </Avatar>
                  <div className="min-w-0">
                    <p className="truncate text-[12px] font-semibold text-foreground">{c.name}</p>
                    <p className="truncate text-[10px] text-foreground/55">{c.added}</p>
                  </div>
                </div>
              ))}
            </div>
          ) : w.id === "drive" && w.recentFile ? (
            <div className="mt-4 flex items-center gap-2.5 min-w-0 rounded-lg bg-muted/60 px-2.5 py-2 transition-colors group-hover:bg-muted">
              <FileText className="h-3.5 w-3.5 shrink-0 text-foreground" />
              <div className="min-w-0">
                <p className="truncate text-[12px] font-medium text-foreground/80">
                  {w.recentFile.name}
                </p>
                <p className="truncate text-[10px] text-foreground/55">
                  Updated {w.recentFile.updated}
                </p>
              </div>
            </div>
          ) : (
            <div className="mt-4 flex items-baseline gap-4">
              {w.stats.map((s) => (
                <div key={s.label} className="min-w-0">
                  <p className="text-[18px] font-bold leading-none text-foreground">{s.value}</p>
                  <p className="mt-1 truncate text-[11px] text-foreground/55">{s.label}</p>
                </div>
              ))}
            </div>
          )}

          {w.id === "drive" && (
            <div className="mt-4">
              <div className="mb-1.5 flex items-center justify-between">
                <span className="text-[11px] font-semibold text-foreground/70">Storage Usage</span>
                <Badge variant={storageTone(STORAGE_USAGE)} className="h-4 px-1.5 text-[9px]">
                  {storageText(STORAGE_USAGE)}
                </Badge>
              </div>
              <Progress value={STORAGE_USAGE} className="h-1.5" />
              <div className="mt-1.5 flex items-center justify-between text-[10px] text-foreground/55">
                <span>7.5 GB of 10 GB used</span>
                <span>{STORAGE_USAGE}%</span>
              </div>
            </div>
          )}
        </a>
      ))}
    </div>
  );
}

export default WorkspaceWidgets;
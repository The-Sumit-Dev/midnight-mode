import { useMemo, useState } from "react";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ChevronDown, ChevronUp, Phone, Search } from "lucide-react";

type Contact = {
  id: string;
  name: string;
  email: string;
  avatar: string;
  phone: string;
  added: string;
  label: string;
};

const contacts: Contact[] = [
  { id: "1", name: "Alex Johnson", email: "alex@example.com", avatar: "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=96&h=96&dpr=2&q=80", phone: "+1 (415) 555-0132", added: "Jan 14, 2026", label: "Work" },
  { id: "2", name: "Sarah Chen", email: "sarah@example.com", avatar: "https://images.unsplash.com/photo-1519699047748-de8e457a634e?w=96&h=96&dpr=2&q=80", phone: "+1 (206) 555-0148", added: "Feb 02, 2026", label: "Family" },
  { id: "3", name: "Michael Rodriguez", email: "michael@example.com", avatar: "https://images.unsplash.com/photo-1584308972272-9e4e7685e80f?w=96&h=96&dpr=2&q=80", phone: "+1 (312) 555-0177", added: "Feb 21, 2026", label: "Work" },
  { id: "4", name: "Emma Wilson", email: "emma@example.com", avatar: "https://images.unsplash.com/photo-1485893086445-ed75865251e0?w=96&h=96&dpr=2&q=80", phone: "+44 20 7946 0912", added: "Mar 08, 2026", label: "Friends" },
  { id: "5", name: "David Kim", email: "david@example.com", avatar: "https://images.unsplash.com/photo-1607990281513-2c110a25bd8c?w=96&h=96&dpr=2&q=80", phone: "+82 2 555 0166", added: "Mar 19, 2026", label: "Work" },
  { id: "6", name: "Aron Thompson", email: "aron@example.com", avatar: "https://images.unsplash.com/photo-1527980965255-d3b416303d12?w=96&h=96&dpr=2&q=80", phone: "+1 (702) 555-0119", added: "Apr 04, 2026", label: "Friends" },
  { id: "7", name: "Maria Garcia", email: "maria@example.com", avatar: "https://images.unsplash.com/photo-1620075225255-8c2051b6c015?w=96&h=96&dpr=2&q=80", phone: "+34 91 555 0143", added: "Apr 27, 2026", label: "Family" },
  { id: "8", name: "James Brown", email: "james@example.com", avatar: "https://images.unsplash.com/photo-1543299750-19d1d6297053?w=96&h=96&dpr=2&q=80", phone: "+1 (646) 555-0188", added: "May 11, 2026", label: "Work" },
  { id: "9", name: "Nick Johnson", email: "nick@example.com", avatar: "https://images.unsplash.com/photo-1485206412256-701ccc5b93ca?w=96&h=96&dpr=2&q=80", phone: "+1 (503) 555-0125", added: "Jun 02, 2026", label: "Friends" },
  { id: "10", name: "Liam Thompson", email: "liam@example.com", avatar: "https://images.unsplash.com/photo-1542595913-85d69b0edbaf?w=96&h=96&dpr=2&q=80", phone: "+61 2 5550 0197", added: "Jun 30, 2026", label: "Work" },
];

const initials = (name: string) =>
  name
    .split(" ")
    .map((n) => n[0])
    .join("");

const PAGE_SIZE = 5;
type SortKey = "name" | "added" | "phone";

export function ContactsTable() {
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<{ key: SortKey; desc: boolean }>({ key: "name", desc: false });
  const [page, setPage] = useState(0);

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = contacts.filter(
      (c) =>
        !q ||
        c.name.toLowerCase().includes(q) ||
        c.email.toLowerCase().includes(q) ||
        c.phone.toLowerCase().includes(q),
    );
    const sorted = [...filtered].sort((a, b) => {
      if (sort.key === "added") {
        return new Date(a.added).getTime() - new Date(b.added).getTime();
      }
      return a[sort.key].localeCompare(b[sort.key]);
    });
    return sort.desc ? sorted.reverse() : sorted;
  }, [query, sort]);

  const pageCount = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  const current = Math.min(page, pageCount - 1);
  const pageRows = rows.slice(current * PAGE_SIZE, current * PAGE_SIZE + PAGE_SIZE);

  const toggleSort = (key: SortKey) => {
    setSort((s) => (s.key === key ? { key, desc: !s.desc } : { key, desc: false }));
    setPage(0);
  };

  const SortHeader = ({ label, sortKey, className }: { label: string; sortKey: SortKey; className?: string }) => (
    <TableHead className={className}>
      <button
        type="button"
        onClick={() => toggleSort(sortKey)}
        className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-foreground/60 transition-colors hover:text-foreground"
      >
        {label}
        {sort.key === sortKey ? (
          sort.desc ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronUp className="h-3.5 w-3.5" />
        ) : null}
      </button>
    </TableHead>
  );

  return (
    <div className="rounded-xl border border-border/60 bg-card shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/60 p-4">
        <div>
          <h2 className="text-sm font-semibold text-foreground">All contacts</h2>
          <p className="text-xs text-foreground/60">{rows.length} people</p>
        </div>
        <div className="relative w-full max-w-xs">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-foreground/40" />
          <Input
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(0);
            }}
            placeholder="Search contacts"
            className="pl-9"
          />
        </div>
      </div>

      <Table>
        <TableHeader>
          <TableRow className="hover:bg-transparent">
            <SortHeader label="Name" sortKey="name" className="w-[45%]" />
            <SortHeader label="Added" sortKey="added" />
            <SortHeader label="Phone number" sortKey="phone" />
            <TableHead className="text-right text-xs font-semibold uppercase tracking-wide text-foreground/60">
              Label
            </TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {pageRows.map((c) => (
            <TableRow key={c.id}>
              <TableCell>
                <div className="flex items-center gap-3">
                  <Avatar className="h-9 w-9">
                    <AvatarImage src={c.avatar} alt={c.name} loading="lazy" />
                    <AvatarFallback>{initials(c.name)}</AvatarFallback>
                  </Avatar>
                  <div className="min-w-0">
                    <div className="truncate text-sm font-semibold text-foreground">{c.name}</div>
                    <div className="truncate text-xs text-foreground/60">{c.email}</div>
                  </div>
                </div>
              </TableCell>
              <TableCell className="text-sm text-foreground/70">{c.added}</TableCell>
              <TableCell>
                <span className="inline-flex items-center gap-2 text-sm font-medium text-foreground/80">
                  <Phone className="h-3.5 w-3.5 text-foreground/50" />
                  {c.phone}
                </span>
              </TableCell>
              <TableCell className="text-right">
                <Badge variant="secondary">{c.label}</Badge>
              </TableCell>
            </TableRow>
          ))}
          {pageRows.length === 0 && (
            <TableRow>
              <TableCell colSpan={4} className="py-10 text-center text-sm text-foreground/60">
                No contacts found.
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>

      <div className="flex items-center justify-between gap-3 border-t border-border/60 p-4">
        <p className="text-xs text-foreground/60">
          Page {current + 1} of {pageCount}
        </p>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" disabled={current === 0} onClick={() => setPage(current - 1)}>
            Previous
          </Button>
          <Button
            variant="outline"
            size="sm"
            disabled={current >= pageCount - 1}
            onClick={() => setPage(current + 1)}
          >
            Next
          </Button>
        </div>
      </div>
    </div>
  );
}

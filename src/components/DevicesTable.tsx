import { useMemo, useState } from "react";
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
import { ChevronDown, ChevronUp, Search } from "lucide-react";
import { DesktopIcon, MobileIcon } from "@/components/DeviceIcons";

type Device = {
  id: string;
  type: "mobile" | "desktop";
  device: string;
  os: string;
  country: string;
  code: string;
  ip: string;
  browser: string;
  lastSync: string;
  status: "Online" | "Idle" | "Offline";
};

const devices: Device[] = [
  { id: "1", type: "mobile", device: "iPhone 15 Pro", os: "iOS 18.2", country: "India", code: "in", ip: "103.216.82.15", browser: "Chrome", lastSync: "2 min ago", status: "Online" },
  { id: "2", type: "desktop", device: "MacBook Pro 14", os: "macOS 15", country: "United States", code: "us", ip: "185.199.108.25", browser: "Edge", lastSync: "4 min ago", status: "Online" },
  { id: "3", type: "desktop", device: "Dell XPS 15", os: "Windows 11", country: "Germany", code: "de", ip: "51.68.23.156", browser: "Chrome", lastSync: "7 min ago", status: "Idle" },
  { id: "4", type: "mobile", device: "Pixel 8", os: "Android 15", country: "Brazil", code: "br", ip: "187.124.45.67", browser: "Firefox", lastSync: "9 min ago", status: "Idle" },
  { id: "5", type: "desktop", device: "ThinkPad X1", os: "Ubuntu 24.04", country: "France", code: "fr", ip: "152.88.196.13", browser: "Brave", lastSync: "12 min ago", status: "Offline" },
  { id: "6", type: "mobile", device: "Galaxy S24", os: "Android 15", country: "Japan", code: "jp", ip: "202.14.88.201", browser: "Safari", lastSync: "21 min ago", status: "Offline" },
  { id: "7", type: "desktop", device: "iMac 24", os: "macOS 15", country: "United Kingdom", code: "gb", ip: "78.129.44.10", browser: "Safari", lastSync: "35 min ago", status: "Idle" },
  { id: "8", type: "mobile", device: "iPad Air", os: "iPadOS 18", country: "Spain", code: "es", ip: "88.20.176.92", browser: "Chrome", lastSync: "1 hr ago", status: "Offline" },
];

const PAGE_SIZE = 5;
type SortKey = "device" | "country" | "ip" | "lastSync";

export function DevicesTable() {
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<{ key: SortKey; desc: boolean }>({ key: "device", desc: false });
  const [page, setPage] = useState(0);

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = devices.filter(
      (d) =>
        !q ||
        d.device.toLowerCase().includes(q) ||
        d.country.toLowerCase().includes(q) ||
        d.ip.toLowerCase().includes(q) ||
        d.browser.toLowerCase().includes(q),
    );
    const sorted = [...filtered].sort((a, b) => a[sort.key].localeCompare(b[sort.key]));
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
          <h2 className="text-sm font-semibold text-foreground">All devices</h2>
          <p className="text-xs text-foreground/60">{rows.length} devices</p>
        </div>
        <div className="relative w-full max-w-xs">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-foreground/40" />
          <Input
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(0);
            }}
            placeholder="Search devices"
            className="pl-9"
          />
        </div>
      </div>

      <div className="overflow-x-auto">
        <Table className="min-w-[760px]">
          <TableHeader>
            <TableRow className="hover:bg-transparent">
              <SortHeader label="Device" sortKey="device" className="w-[28%]" />
              <SortHeader label="Country" sortKey="country" />
              <SortHeader label="IP address" sortKey="ip" />
              <TableHead className="text-xs font-semibold uppercase tracking-wide text-foreground/60">
                Browser
              </TableHead>
              <SortHeader label="Last sync" sortKey="lastSync" />
              <TableHead className="text-right text-xs font-semibold uppercase tracking-wide text-foreground/60">
                Status
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {pageRows.map((d) => (
              <TableRow key={d.id}>
                <TableCell>
                  <div className="flex items-center gap-3">
                    {d.type === "mobile" ? (
                      <MobileIcon className="h-5 w-5 shrink-0 text-foreground" />
                    ) : (
                      <DesktopIcon className="h-5 w-5 shrink-0 text-foreground" />
                    )}
                    <div className="min-w-0">
                      <div className="truncate text-sm font-semibold text-foreground">{d.device}</div>
                      <div className="truncate text-xs text-foreground/60">{d.os}</div>
                    </div>
                  </div>
                </TableCell>
                <TableCell>
                  <span className="flex items-center gap-2 text-sm text-foreground/80">
                    <img
                      src={`https://flagcdn.com/w40/${d.code}.png`}
                      alt={`${d.country} flag`}
                      loading="lazy"
                      className="h-3.5 w-5 shrink-0 rounded-[2px] object-cover"
                    />
                    {d.country}
                  </span>
                </TableCell>
                <TableCell className="font-mono text-[13px] text-foreground/80">{d.ip}</TableCell>
                <TableCell className="text-sm text-foreground/80">{d.browser}</TableCell>
                <TableCell className="text-sm text-foreground/60">{d.lastSync}</TableCell>
                <TableCell className="text-right">
                  <Badge variant={d.status === "Online" ? "default" : "secondary"}>{d.status}</Badge>
                </TableCell>
              </TableRow>
            ))}
            {pageRows.length === 0 && (
              <TableRow>
                <TableCell colSpan={6} className="py-10 text-center text-sm text-foreground/60">
                  No devices found.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>

      <div className="flex items-center justify-between gap-3 border-t border-border/60 p-4">
        <p className="text-xs text-foreground/60">
          Page {current + 1} of {pageCount}
        </p>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" disabled={current === 0} onClick={() => setPage(current - 1)}>
            Previous
          </Button>
          <Button variant="outline" size="sm" disabled={current >= pageCount - 1} onClick={() => setPage(current + 1)}>
            Next
          </Button>
        </div>
      </div>
    </div>
  );
}
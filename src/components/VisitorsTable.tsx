type Visitor = {
  ip: string;
  country: string;
  flag: string;
  browser: string;
  visits: number;
  time: string;
};

const visitors: Visitor[] = [
  { ip: "103.216.82.15", country: "India", flag: "🇮🇳", browser: "Chrome", visits: 42, time: "2 min ago" },
  { ip: "185.199.108.25", country: "United States", flag: "🇺🇸", browser: "Edge", visits: 37, time: "4 min ago" },
  { ip: "51.68.23.156", country: "Germany", flag: "🇩🇪", browser: "Chrome", visits: 29, time: "7 min ago" },
  { ip: "187.124.45.67", country: "Brazil", flag: "🇧🇷", browser: "Firefox", visits: 31, time: "9 min ago" },
  { ip: "152.88.196.13", country: "France", flag: "🇫🇷", browser: "Brave", visits: 18, time: "12 min ago" },
  { ip: "202.14.88.201", country: "Japan", flag: "🇯🇵", browser: "Safari", visits: 12, time: "21 min ago" },
];

export function VisitorsTable() {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[420px] border-collapse text-left">
        <thead>
          <tr className="text-[11px] uppercase tracking-wide text-foreground/50">
            <th className="pb-3 font-semibold">IP Address</th>
            <th className="pb-3 font-semibold">Country</th>
            <th className="pb-3 font-semibold">Browser</th>
            <th className="pb-3 text-right font-semibold">Visits</th>
            <th className="pb-3 text-right font-semibold">Last seen</th>
          </tr>
        </thead>
        <tbody>
          {visitors.map((v) => (
            <tr key={v.ip} className="border-t border-border/50 text-[13px]">
              <td className="py-3 font-medium text-foreground/80">{v.ip}</td>
              <td className="py-3">
                <span className="flex items-center gap-2">
                  <span className="text-base leading-none">{v.flag}</span>
                  <span className="font-semibold text-foreground">{v.country}</span>
                </span>
              </td>
              <td className="py-3 text-foreground/80">{v.browser}</td>
              <td className="py-3 text-right font-semibold text-foreground">{v.visits}</td>
              <td className="py-3 text-right text-foreground/55">{v.time}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default VisitorsTable;
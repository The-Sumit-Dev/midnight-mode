type Visitor = {
  ip: string;
  country: string;
  code: string;
  browser: string;
  visits: number;
  time: string;
};

const visitors: Visitor[] = [
  { ip: "103.216.82.15", country: "India", code: "in", browser: "Chrome", visits: 42, time: "2 min ago" },
  { ip: "185.199.108.25", country: "United States", code: "us", browser: "Edge", visits: 37, time: "4 min ago" },
  { ip: "51.68.23.156", country: "Germany", code: "de", browser: "Chrome", visits: 29, time: "7 min ago" },
  { ip: "187.124.45.67", country: "Brazil", code: "br", browser: "Firefox", visits: 31, time: "9 min ago" },
  { ip: "152.88.196.13", country: "France", code: "fr", browser: "Brave", visits: 18, time: "12 min ago" },
  { ip: "202.14.88.201", country: "Japan", code: "jp", browser: "Safari", visits: 12, time: "21 min ago" },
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
                  <img src={`https://flagcdn.com/w40/${v.code}.png`} alt={`${v.country} flag`} loading="lazy" className="h-3.5 w-5 shrink-0 rounded-[2px] object-cover" />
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
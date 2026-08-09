import { useEffect, useRef, useState } from "react";
import worldAsset from "@/assets/world.svg.asset.json";

const markers = [
  { code: "in", country: "India", ip: "103.216.82.15", x: 69.5, y: 47 },
  { code: "us", country: "United States", ip: "185.199.108.25", x: 20, y: 35 },
  { code: "de", country: "Germany", ip: "51.68.23.156", x: 50.5, y: 27.5 },
  { code: "br", country: "Brazil", ip: "187.124.45.67", x: 33, y: 64 },
  { code: "fr", country: "France", ip: "152.88.196.13", x: 47.5, y: 30.5 },
  { code: "jp", country: "Japan", ip: "202.14.88.201", x: 84, y: 37 },
];

export function WorldMap() {
  const hostRef = useRef<HTMLDivElement>(null);
  const [svg, setSvg] = useState<string>("");

  useEffect(() => {
    let active = true;
    fetch(worldAsset.url)
      .then((r) => r.text())
      .then((t) => {
        if (active) setSvg(t);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const host = hostRef.current;
    if (!host || !svg) return;
    const el = host.querySelector("svg");
    if (el) {
      el.setAttribute("width", "100%");
      el.setAttribute("height", "100%");
      if (!el.getAttribute("viewBox")) el.setAttribute("viewBox", "0 0 1009.6727 665.96301");
      el.setAttribute("preserveAspectRatio", "xMidYMid meet");
      el.classList.add("w-full", "h-auto");
    }
  }, [svg]);

  return (
    <div
      ref={hostRef}
      className="pointer-events-none relative w-full [&_svg]:w-full [&_svg]:h-auto [&_path]:fill-muted [&_path]:stroke-background [&_path]:[stroke-width:0.4]"
    >
      {svg ? (
        <div dangerouslySetInnerHTML={{ __html: svg }} />
      ) : (
        <div className="h-64 w-full animate-pulse rounded-lg bg-muted" />
      )}

      {svg &&
        markers.map((m) => (
          <div
            key={m.code}
            className="absolute z-10 -translate-x-1/2 -translate-y-1/2"
            style={{ left: `${m.x}%`, top: `${m.y}%` }}
          >
            <span className="absolute left-1/2 top-1/2 h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 animate-ping rounded-full bg-foreground/40" />
            <span className="relative block h-2 w-2 rounded-full bg-foreground ring-2 ring-background" />
            <span className="absolute left-1/2 top-0 flex -translate-x-1/2 -translate-y-[140%] items-center gap-1 whitespace-nowrap rounded-md bg-foreground px-1.5 py-0.5 text-[10px] font-semibold text-background shadow-md">
              <img
                src={`https://flagcdn.com/w40/${m.code}.png`}
                alt={`${m.country} flag`}
                loading="lazy"
                className="h-2.5 w-4 rounded-[1px] object-cover"
              />
              {m.ip}
            </span>
          </div>
        ))}
    </div>
  );
}

export default WorldMap;
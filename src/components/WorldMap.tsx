import { useEffect, useRef, useState } from "react";
import worldAsset from "@/assets/world.svg.asset.json";

// Positions derived from the map's geoViewBox (equirectangular projection),
// one dot per IP in the recent users table.
const markers = [
  { code: "in", country: "India", ip: "103.216.82.15", x: 68.97, y: 44.33 },
  { code: "us", country: "United States", ip: "185.199.108.25", x: 19.61, y: 30.82 },
  { code: "de", country: "Germany", ip: "51.68.23.156", x: 49.92, y: 22.8 },
  { code: "br", country: "Brazil", ip: "187.124.45.67", x: 32.29, y: 66.08 },
  { code: "fr", country: "France", ip: "152.88.196.13", x: 47.7, y: 26.04 },
  { code: "jp", country: "Japan", ip: "202.14.88.201", x: 85.49, y: 33.36 },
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
      className="pointer-events-none relative w-full [&_svg]:w-full [&_svg]:h-auto [&_path]:fill-neutral-400 [&_path]:stroke-background [&_path]:[stroke-width:0.4]"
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
            <span className="absolute left-1/2 top-1/2 h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 animate-ping rounded-full bg-orange-500/50" />
            <span className="relative block h-2 w-2 rounded-full bg-orange-500 ring-2 ring-background" />
          </div>
        ))}
    </div>
  );
}

export default WorldMap;
import { useEffect, useRef, useState } from "react";
import worldAsset from "@/assets/world.svg.asset.json";

// One dot per IP in the recent users table. Positions are resolved from the
// map's own country shapes (ISO-2 path ids), so each dot lands on its country.
type Marker = { code: string; iso: string; ip: string; ax?: number; ay?: number };

const markers: Marker[] = [
  { code: "in", iso: "IN", ip: "103.216.82.15" },
  { code: "us", iso: "US", ip: "185.199.108.25", ax: 0.62, ay: 0.72 },
  { code: "de", iso: "DE", ip: "51.68.23.156" },
  { code: "br", iso: "BR", ip: "187.124.45.67" },
  { code: "fr", iso: "FR", ip: "152.88.196.13", ax: 0.55, ay: 0.35 },
  { code: "jp", iso: "JP", ip: "202.14.88.201" },
];

export function WorldMap() {
  const hostRef = useRef<HTMLDivElement>(null);
  const [svg, setSvg] = useState<string>("");
  const [points, setPoints] = useState<Record<string, { x: number; y: number }>>({});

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
      el.removeAttribute("height");
      if (!el.getAttribute("viewBox")) el.setAttribute("viewBox", "0 0 1009.6727 665.96301");
      el.setAttribute("preserveAspectRatio", "xMidYMid meet");
      el.classList.add("w-full", "h-auto");
    }

    const measure = () => {
      const hostRect = host.getBoundingClientRect();
      if (!hostRect.width || !hostRect.height) return;
      const next: Record<string, { x: number; y: number }> = {};
      for (const m of markers) {
        const shape = host.querySelector(`#${m.iso}`);
        if (!shape) continue;
        const r = (shape as SVGGraphicsElement).getBoundingClientRect();
        if (!r.width || !r.height) continue;
        const ax = m.ax ?? 0.5;
        const ay = m.ay ?? 0.5;
        next[m.code] = {
          x: ((r.left - hostRect.left + r.width * ax) / hostRect.width) * 100,
          y: ((r.top - hostRect.top + r.height * ay) / hostRect.height) * 100,
        };
      }
      setPoints(next);
    };

    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(host);
    return () => ro.disconnect();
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
        markers.map((m) => {
          const p = points[m.code];
          if (!p) return null;
          return (
          <div
            key={m.code}
            className="absolute z-10 -translate-x-1/2 -translate-y-1/2"
            style={{ left: `${p.x}%`, top: `${p.y}%` }}
            title={m.ip}
          >
            <span className="absolute left-1/2 top-1/2 h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 animate-ping rounded-full bg-orange-500/50" />
            <span className="relative block h-2 w-2 rounded-full bg-orange-500 ring-2 ring-background" />
          </div>
          );
        })}
    </div>
  );
}

export default WorldMap;
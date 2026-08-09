import { useEffect, useRef, useState } from "react";
import worldAsset from "@/assets/world.svg.asset.json";

export function WorldMap() {
  const hostRef = useRef<HTMLDivElement>(null);
  const [svg, setSvg] = useState<string>("");
  const [hover, setHover] = useState<{ name: string; x: number; y: number } | null>(null);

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

    const onMove = (e: MouseEvent) => {
      const target = e.target as SVGElement;
      const name = target?.getAttribute?.("title");
      const rect = host.getBoundingClientRect();
      if (name) {
        setHover({ name, x: e.clientX - rect.left, y: e.clientY - rect.top });
      } else {
        setHover(null);
      }
    };
    const onLeave = () => setHover(null);

    host.addEventListener("mousemove", onMove);
    host.addEventListener("mouseleave", onLeave);
    return () => {
      host.removeEventListener("mousemove", onMove);
      host.removeEventListener("mouseleave", onLeave);
    };
  }, [svg]);

  return (
    <div
      ref={hostRef}
      className="relative w-full [&_svg]:w-full [&_svg]:h-auto [&_path]:fill-muted [&_path]:stroke-background [&_path]:[stroke-width:0.4] [&_path]:transition-colors [&_path:hover]:fill-primary"
    >
      {svg ? (
        <div dangerouslySetInnerHTML={{ __html: svg }} />
      ) : (
        <div className="h-64 w-full animate-pulse rounded-lg bg-muted" />
      )}

      {hover && (
        <div
          className="pointer-events-none absolute z-10 -translate-x-1/2 -translate-y-[140%] whitespace-nowrap rounded-md bg-foreground px-2 py-1 text-[11px] font-semibold text-background shadow-md"
          style={{ left: hover.x, top: hover.y }}
        >
          {hover.name}
        </div>
      )}
    </div>
  );
}

export default WorldMap;
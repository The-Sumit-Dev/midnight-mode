import React from "react";
import { cn } from "@/lib/utils";

/**
 * Ripple Pulse Loader — five stacked translucent discs pulsing outward behind a
 * centered app icon. Used while a workspace section is being opened.
 */
export function RippleLoader({
  icon: Icon,
  label,
  className,
  size = 220,
}: {
  icon: React.ElementType;
  label?: string;
  className?: string;
  size?: number;
}) {
  return (
    <div className={cn("flex flex-col items-center justify-center gap-8", className)}>
      <div className="ripple-loader" style={{ ["--size" as string]: `${size}px` }}>
        <div className="box">
          <div className="logo">
            <Icon />
          </div>
        </div>
        <div className="box" />
        <div className="box" />
        <div className="box" />
        <div className="box" />
      </div>

      {label && (
        <div className="flex flex-col items-center gap-1">
          <span className="text-[15px] font-semibold text-foreground">Opening {label}</span>
          <span className="text-[13px] font-medium text-muted-foreground">
            Getting things ready…
          </span>
        </div>
      )}
    </div>
  );
}

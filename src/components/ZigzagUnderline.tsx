"use client";

import { motion } from "framer-motion";

/**
 * Hand-drawn zig-zag underline that draws itself in once the heading has
 * settled — a marker-style scribble rather than a straight rule.
 */
export function ZigzagUnderline({
  className = "",
  delay = 0.6,
}: {
  className?: string;
  delay?: number;
}) {
  return (
    <motion.svg
      viewBox="0 0 220 10"
      preserveAspectRatio="none"
      className={className}
      fill="none"
      aria-hidden="true"
    >
      <motion.path
        d="M2 6 Q9 3 16 6 T30 6 T44 6 T58 6 T72 6 T86 6 T100 6 T114 6 T128 6 T142 6 T156 6 T170 6 T184 6 T198 6 T212 6 T218 6"
        stroke="currentColor"
        strokeWidth={2.5}
        strokeLinecap="round"
        strokeLinejoin="round"
        initial={{ pathLength: 0, opacity: 0 }}
        animate={{ pathLength: 1, opacity: 1 }}
        transition={{ delay, duration: 0.9, ease: "easeInOut" }}
      />
    </motion.svg>
  );
}

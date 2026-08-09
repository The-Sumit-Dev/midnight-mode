"use client";

import * as React from "react";
import { RotateCcw, ArrowUpRight } from "lucide-react";
import { motion, type Transition, type Variants } from "framer-motion";

const notifications = [
  {
    id: 1,
    title: "NPM Install Complete",
    subtitle: "1,227 packages added!",
    time: "just now",
    count: 2,
  },
  {
    id: 2,
    title: "Build Succeeded",
    subtitle: "Build finished in 12.34s",
    time: "1m 11s",
  },
  {
    id: 3,
    title: "Lint Passed",
    subtitle: "No problems found",
    time: "5m",
  },
];

const transition: Transition = {
  type: "spring",
  stiffness: 300,
  damping: 26,
};

const getCardVariants = (i: number): Variants => ({
  collapsed: {
    marginTop: i === 0 ? 0 : -44,
    scaleX: 1 - i * 0.05,
  },
  expanded: {
    marginTop: i === 0 ? 0 : 4,
    scaleX: 1,
  },
});

const textSwitchTransition: Transition = {
  duration: 0.22,
  ease: "easeInOut",
};

const notificationTextVariants: Variants = {
  collapsed: { opacity: 1, y: 0, pointerEvents: "auto" },
  expanded: { opacity: 0, y: -16, pointerEvents: "none" },
};

const viewAllTextVariants: Variants = {
  collapsed: { opacity: 0, y: 16, pointerEvents: "none" },
  expanded: { opacity: 1, y: 0, pointerEvents: "auto" },
};

function NotificationList({ className = "" }: { className?: string }) {
  return (
    <motion.div
      className={`bg-black/[0.04] dark:bg-white/[0.04] p-2.5 rounded-2xl w-full space-y-2.5 ${className}`}
      initial="collapsed"
      whileHover="expanded"
    >
      <div>
        {notifications.map((notification, i) => (
          <motion.div
            key={notification.id}
            className="bg-card rounded-xl px-3 py-2 shadow-sm hover:shadow-md transition-shadow duration-200 relative border border-border/50"
            variants={getCardVariants(i)}
            transition={transition}
            style={{
              zIndex: notifications.length - i,
            }}
          >
            <div className="flex justify-between items-center gap-2">
              <h3 className="text-[12px] font-semibold text-foreground truncate">
                {notification.title}
              </h3>
              {notification.count && (
                <div className="flex items-center text-[11px] gap-0.5 font-semibold text-muted-foreground shrink-0">
                  <RotateCcw className="size-3" />
                  <span>{notification.count}</span>
                </div>
              )}
            </div>
            <div className="text-[11px] text-muted-foreground font-medium truncate">
              <span>{notification.time}</span>
              &nbsp;•&nbsp;
              <span>{notification.subtitle}</span>
            </div>
          </motion.div>
        ))}
      </div>

      <div className="flex items-center gap-2">
        <div className="size-5 rounded-full bg-primary text-primary-foreground text-[11px] flex items-center justify-center font-semibold shrink-0">
          {notifications.length}
        </div>
        <span className="grid">
          <motion.span
            className="text-[12px] font-semibold text-foreground/70 row-start-1 col-start-1"
            variants={notificationTextVariants}
            transition={textSwitchTransition}
          >
            Notifications
          </motion.span>
          <motion.span
            className="text-[12px] font-semibold text-foreground/70 flex items-center gap-1 cursor-pointer select-none row-start-1 col-start-1"
            variants={viewAllTextVariants}
            transition={textSwitchTransition}
          >
            View all <ArrowUpRight className="size-4" />
          </motion.span>
        </span>
      </div>
    </motion.div>
  );
}

export { NotificationList };
export default NotificationList;

import { EventManager, type Event } from "@/components/EventManager";

function at(dayOffset: number, hour: number, minutes = 0) {
  const d = new Date();
  d.setDate(d.getDate() + dayOffset);
  d.setHours(hour, minutes, 0, 0);
  return d;
}

const seedEvents: Event[] = [
  {
    id: "1",
    title: "Product & design sync",
    description: "Weekly alignment on the Q3 roadmap.",
    startTime: at(0, 10),
    endTime: at(0, 11),
    color: "blue",
    category: "Meeting",
    tags: ["Work", "Team"],
  },
  {
    id: "2",
    title: "Review Q3 Roadmap.pdf",
    startTime: at(1, 14),
    endTime: at(1, 15, 30),
    color: "purple",
    category: "Task",
    tags: ["Important"],
  },
  {
    id: "3",
    title: "Call with Design Studio",
    startTime: at(2, 16),
    endTime: at(2, 17),
    color: "orange",
    category: "Meeting",
    tags: ["Client"],
  },
  {
    id: "4",
    title: "Flight to Berlin",
    startTime: at(5, 7, 45),
    endTime: at(5, 11),
    color: "green",
    category: "Personal",
    tags: ["Personal"],
  },
];

export function CalendarPanel() {
  return <EventManager events={seedEvents} defaultView="month" />;
}

export default CalendarPanel;

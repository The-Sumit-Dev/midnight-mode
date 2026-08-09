import { useState } from "react";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";

type Note = { id: number; title: string; body: string };

const notes: Note[] = [
  {
    id: 1,
    title: "Groceries for the weekend",
    body: "Oat milk, sourdough, cherry tomatoes, basil, parmesan, olive oil, coffee beans, dark chocolate.",
  },
  {
    id: 2,
    title: "Standup talking points",
    body: "Shipped ripple loader, calendar view is in review, contacts table pagination done. Blocked on Drive quota API.",
  },
  {
    id: 3,
    title: "Book flight to Berlin",
    body: "Depart 12 Sep morning, return 18 Sep evening. Check refundable fares and add seat + carry-on.",
  },
  {
    id: 4,
    title: "Reading list",
    body: "Shape Up, The Making of Prince of Persia, Designing Data-Intensive Applications (ch. 5 onward).",
  },
  {
    id: 5,
    title: "Q3 roadmap notes",
    body: "Unified search first, then shared workspaces. Push analytics to Q4 unless design lands early.",
  },
  {
    id: 6,
    title: "Home ideas",
    body: "Warm lamp for the desk corner, floating shelf above the plants, replace the kitchen mat.",
  },
  {
    id: 7,
    title: "Gift ideas",
    body: "Sarah — ceramic mug set. David — mechanical keyboard keycaps. Alex — running socks.",
  },
  {
    id: 8,
    title: "Workout split",
    body: "Mon push, Tue pull, Wed rest, Thu legs, Fri upper, Sat long run, Sun mobility.",
  },
];

export function KeepNotes() {
  const [open, setOpen] = useState<Note | null>(null);

  return (
    <>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {notes.map((n) => (
          <button
            key={n.id}
            onClick={() => setOpen(n)}
            className="flex flex-col rounded-xl border border-border/50 bg-card p-4 text-left shadow-sm transition-shadow hover:shadow-md"
          >
            <p className="text-[14px] font-bold text-foreground">{n.title}</p>
            <p className="mt-2 line-clamp-4 text-[12px] font-normal leading-relaxed text-foreground/65">
              {n.body}
            </p>
          </button>
        ))}
      </div>

      <Dialog open={!!open} onOpenChange={(o) => !o && setOpen(null)}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle className="text-left text-[18px] font-bold">{open?.title}</DialogTitle>
          </DialogHeader>
          <p className="text-[14px] font-normal leading-relaxed text-foreground/75">{open?.body}</p>
        </DialogContent>
      </Dialog>
    </>
  );
}

export default KeepNotes;

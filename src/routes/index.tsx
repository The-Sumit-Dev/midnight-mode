import { createFileRoute } from "@tanstack/react-router";
import { WorkspaceShell } from "@/components/WorkspaceShell";
import { DashboardHome } from "@/components/DashboardHome";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "CUBIX — Google Workspace Command Center" },
      {
        name: "description",
        content:
          "CUBIX brings Drive, Gmail, Contacts, Keep and Calendar into one fast sidebar with command search and shortcuts.",
      },
      { property: "og:title", content: "CUBIX — Google Workspace Command Center" },
      {
        property: "og:description",
        content:
          "CUBIX brings Drive, Gmail, Contacts, Keep and Calendar into one fast sidebar with command search and shortcuts.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Index,
});

function Index() {
  return (
    <WorkspaceShell activeId="home">
      <h1 className="sr-only">CUBIX — Google Workspace Command Center</h1>
      <DashboardHome />
    </WorkspaceShell>
  );
}

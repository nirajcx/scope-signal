import Link from "next/link";
import { CaseIndex } from "@/components/explorer/case-index";
import { CaseFile } from "@/components/explorer/case-file";
import { WorkspaceShell } from "@/components/explorer/workspace-shell";
import { read, type Summary, type Detail } from "@/lib/cases";

export const dynamic = "force-dynamic";

function Unavailable() {
  return (
    <section className="panel" role="alert">
      <h2>Fixture API unavailable</h2>
      <p>
        Check the API process and its configured address, then reload this page.
      </p>
    </section>
  );
}

async function Explorer({
  searchParams,
}: {
  searchParams: Promise<{ case?: string | string[] }>;
}) {
  const selected = (await searchParams).case;
  const cases = await read<Summary[]>("/api/cases");
  if (!cases) return <Unavailable />;
  if (!cases.length)
    return <p className="panel">No fixture cases are available.</p>;
  const id =
    selected ??
    cases.find((c) => c.case_id === "whatsapp-before")?.case_id ??
    cases[0].case_id;
  if (typeof id !== "string" || !cases.some((c) => c.case_id === id))
    return (
      <p className="panel">
        Unknown fixture case. <Link href="/">Open the case index</Link>
      </p>
    );
  const current = await read<Detail>(`/api/cases/${encodeURIComponent(id)}`);
  if (!current) return <Unavailable />;
  return (
    <>
      <div className="workspace">
        <CaseIndex cases={cases} active={id} />
        <CaseFile detail={current} />
      </div>
    </>
  );
}

export default function Page(props: Parameters<typeof Explorer>[0]) {
  return <WorkspaceShell explorer={<Explorer {...props} />} />;
}

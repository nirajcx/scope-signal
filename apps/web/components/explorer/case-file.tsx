import { FileText, FilePlus2, NotebookText, TicketCheck, Layers3, Quote, FolderClosed, GitBranch } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import type { Detail } from "@/lib/cases";

const sourceIcons = { proposal: FileText, addendum: FilePlus2, meeting_notes: NotebookText, delivery_ticket: TicketCheck };

export function CaseFile({ detail }: { detail: Detail }) {
  return <article className="casefile">
    <Card className="brief">
      <CardContent>
        <div className="eyebrow"><Quote size={15} />Client request</div>
        <h2>{detail.title}</h2>
        <blockquote>“{detail.request}”</blockquote>
        <div className="facts"><span><FolderClosed size={14} />{detail.project_name}</span><span><GitBranch size={14} />{detail.snapshot_id}</span></div>
      </CardContent>
    </Card>
    <div className="evidence-heading"><Layers3 size={21} /><h2>Source evidence</h2><span>{detail.evidence.length}</span></div>
    {!detail.evidence.length && <p className="panel">No records in this snapshot.</p>}
    {detail.evidence.map(source => {
      const Icon = sourceIcons[source.source_type as keyof typeof sourceIcons] ?? FileText;
      return <Card key={source.source_id} className="record">
        <CardContent>
          <div className="record-title"><div className={'file-icon ' + source.source_type}><Icon size={20}/></div>
            <div><p className="type">{source.source_type.replaceAll("_", " ")} · v{source.version}</p>
              <h3>{source.title}</h3></div><span className="status">{source.status}</span></div>
          <blockquote>{source.excerpt}</blockquote>
          <div className="citation"><span>{source.reference}</span><code>{source.source_id}</code></div>
          <p className="applies">{source.applicability}</p>
        </CardContent>
      </Card>;
    })}
  </article>;
}

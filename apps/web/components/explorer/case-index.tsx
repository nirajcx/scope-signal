"use client";

import { useState } from "react";
import Link from "next/link";
import { ChevronRight, FolderClosed, Search, LibraryBig } from "lucide-react";
import type { Summary } from "@/lib/cases";

export function CaseIndex({ cases, active }: { cases: Summary[]; active: string }) {
  const [query, setQuery] = useState("");
  const term = query.trim().toLowerCase();
  const matches = cases.filter(c =>
    [c.title, c.project_name, c.snapshot_id].some(value => value.toLowerCase().includes(term))
  );
  const groups = [...new Set(matches.map(c => c.project_name))].sort((a, b) => b.localeCompare(a));
  return <nav className="index" aria-label="Case library">
    <h2><LibraryBig size={19} />Case library</h2>
    <label className="search"><Search size={16} /><input type="search" placeholder="Find a case…" aria-label="Find a case" value={query} onChange={e => setQuery(e.target.value)} /></label>
    {groups.map(name => <section key={name}>
      <h3><FolderClosed size={14} />{name}</h3>
      {matches.filter(c => c.project_name === name)
        .sort((a,b) => a.request_id === b.request_id ? a.snapshot_id.localeCompare(b.snapshot_id) : b.request_id.localeCompare(a.request_id))
        .map(c => <Link key={c.case_id} href={{ query: {case: c.case_id} }} aria-current={c.case_id === active ? "page" : undefined}>
          <span>{c.title}<small>{c.snapshot_id}</small></span><ChevronRight size={15} />
        </Link>)}
    </section>)}
    {!matches.length && <p role="status">No matching cases.</p>}
  </nav>;
}

import type { Metadata } from "next";
import type { ReactNode } from "react";
import { AudioLines, BookOpen, ChevronRight } from "lucide-react";
import "./globals.css";

export const metadata: Metadata = { title: "Fixture explorer · ScopeSignal" };

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>
    <header><div className="bar"><div className="brand"><span><AudioLines size={22}/></span>ScopeSignal</div>
      <div className="crumb"><ChevronRight size={15}/>Workspace</div>
      <div className="mode"><BookOpen size={15}/>Fixture explorer</div></div></header>
    <main><div className="page-title"><h1>Fixture explorer</h1>
      <p>Review client requests against the evidence available at each revision.</p></div>{children}</main>
  </body></html>;
}

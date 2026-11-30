"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  BriefcaseBusiness,
  FileText,
  GitPullRequest,
  ListChecks,
  MessageSquare,
  Plus,
  Users,
} from "lucide-react";
import { apiRequest } from "@/lib/api-client";
import type { Source } from "@/lib/cases";
import { EvidenceFiles } from "./evidence-files";
import { ProjectChat } from "./project-chat";
import { Card, CardContent } from "@/components/ui/card";

type Project = { id: string; name: string; owner_id: string };
type Revision = {
  revision: number;
  rationale: string;
  decision: string;
  evidence_ids: string[];
  outcome: string | null;
  created_at: string;
};
type Review = {
  id: string;
  title: string;
  request: string;
  state: string;
  revision: number;
  history: Revision[];
};
type Board = {
  reviews: Review[];
  sources: Source[];
  tasks: { review_id: string; kind: string; delivery: string }[];
};
type Tab = "Reviews" | "Evidence" | "Chat" | "Tasks";
type Editor = "project" | "source" | "review" | "member" | null;
const decisions = {
  included: "Included",
  needs_estimate: "Needs estimate",
  bug: "Bug",
  clarify: "Clarify",
};
const icons = {
  Reviews: GitPullRequest,
  Evidence: FileText,
  Chat: MessageSquare,
  Tasks: ListChecks,
};

export function ProjectDesk({ userId }: { userId: string }) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selected, select] = useState("");
  const [board, setBoard] = useState<Board | null>(null);
  const [tab, setTab] = useState<Tab>("Evidence");
  const [editor, setEditor] = useState<Editor>(null);
  const [edit, setEdit] = useState<Review | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [excerpt, setExcerpt] = useState("");
  const project = projects.find((p) => p.id === selected);
  const base = "/api/projects/" + selected;
  const report = useCallback(
    (err: unknown) =>
      setError(
        err instanceof Error ? err.message : "Unable to load workspace.",
      ),
    [],
  );
  useEffect(() => {
    let active = true;
    apiRequest<Project[]>("/api/projects")
      .then((items) => {
        if (active) {
          setProjects(items);
          select(items[0]?.id ?? "");
        }
      })
      .catch(report);
    return () => {
      active = false;
    };
  }, [report]);
  useEffect(() => {
    let active = true;
    if (selected)
      apiRequest<Board>(base)
        .then((data) => {
          if (active) setBoard(data);
        })
        .catch(report);
    return () => {
      active = false;
    };
  }, [selected, base, report]);

  function open(next: Editor, review: Review | null = null) {
    setEdit(review);
    setEditor(next);
    setError("");
    setNotice("");
    setExcerpt("");
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = new FormData(event.currentTarget);
    const data = Object.fromEntries(form.entries());
    setBusy(true);
    setError("");
    try {
      if (editor === "project") {
        const created = await apiRequest<Project>("/api/projects", {
          method: "POST",
          body: JSON.stringify({ name: data.name }),
        });
        setProjects((items) => [...items, created]);
        setBoard(null);
        select(created.id);
        setTab("Evidence");
      } else {
        let url = base + "/members";
        let payload: object = { email: data.email };
        if (editor === "source") {
          url = base + "/sources";
          payload = data;
        }
        if (editor === "review") {
          url = base + "/reviews" + (edit ? "/" + edit.id : "");
          payload = {
            ...(edit
              ? { revision: edit.revision }
              : { title: data.title, request: data.request }),
            decision: data.decision,
            rationale: data.rationale,
            evidence_ids: form.getAll("evidence_ids"),
          };
        }
        await apiRequest(url, {
          method: edit ? "PUT" : "POST",
          body: JSON.stringify(payload),
        });
        setBoard(await apiRequest<Board>(base));
      }
      setNotice(editor === "member" ? "Reviewer added." : "Saved.");
      setEditor(null);
      setEdit(null);
    } catch (err) {
      report(err);
    } finally {
      setBusy(false);
    }
  }

  async function resolve(review: Review, action: "approve" | "reject") {
    setBusy(true);
    setError("");
    try {
      await apiRequest(base + "/reviews/" + review.id + "/resolve", {
        method: "POST",
        body: JSON.stringify({ action, revision: review.revision }),
      });
      setNotice(
        action === "approve"
          ? "Approved. The follow-up is in Tasks."
          : "Review rejected.",
      );
    } catch (err) {
      report(err);
    } finally {
      try {
        setBoard(await apiRequest<Board>(base));
      } catch (err) {
        report(err);
      }
      setBusy(false);
    }
  }

  const prior = edit?.history.at(-1);
  return (
    <section aria-label="Project reviews" className="desk">
      <header className="desk-head">
        <div className="desk-icon">
          <BriefcaseBusiness size={24} />
        </div>
        <div>
          <h1>Projects</h1>
          <p>
            Choose a project to upload evidence and review client requests.
          </p>
        </div>
      </header>
      <div className="desk-tools">
        <label>
          Project
          <select
            disabled={busy}
            value={selected}
            onChange={(e) => {
              setBoard(null);
              select(e.target.value);
              open(null);
            }}
          >
            {!projects.length && <option value="">No projects yet</option>}
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </label>
        <button disabled={busy} onClick={() => open("project")}>
          <Plus size={15} /> New project
        </button>
        {project?.owner_id === userId && (
          <button disabled={busy} onClick={() => open("member")}>
            <Users size={15} /> Add reviewer
          </button>
        )}
      </div>
      {project && (
        <div className="desk-tabs" aria-label="Project sections">
          {(["Evidence", "Reviews", "Chat", "Tasks"] as const).map((t) => {
            const Icon = icons[t];
            return (
              <button
                key={t}
                aria-pressed={tab === t}
                disabled={busy}
                onClick={() => {
                  setTab(t);
                  open(null);
                }}
              >
                <Icon size={16} />
                {t}
              </button>
            );
          })}
        </div>
      )}
      {error && (
        <p className="feedback bad" role="alert">
          {error}
        </p>
      )}
      {notice && (
        <p className="feedback" role="status">
          {notice}
        </p>
      )}
      {editor ? (
        <Card className="desk-card">
          <CardContent>
            <form onSubmit={submit} key={editor + (edit?.id ?? "")}>
              <h2>
                {
                  {
                    project: "Create project",
                    member: "Add a project reviewer",
                    source: "Add source evidence",
                    review: edit ? "Revise recommendation" : "Submit a request",
                  }[editor]
                }
              </h2>
              {editor === "project" && (
                <label>
                  Project name
                  <input
                    autoFocus
                    name="name"
                    required
                    maxLength={160}
                    placeholder="Kite & Loom checkout"
                  />
                </label>
              )}
              {editor === "member" && (
                <label>
                  Existing account email
                  <input autoFocus name="email" type="email" required />
                </label>
              )}
              {editor === "source" && (
                <>
                  <label>
                    Document title
                    <input
                      name="title"
                      required
                      placeholder="Checkout implementation proposal"
                    />
                  </label>
                  <div className="desk-grid">
                    <label>
                      Document ID
                      <input
                        name="document_id"
                        required
                        pattern="[a-z0-9][a-z0-9-]*"
                        placeholder="checkout-proposal"
                      />
                    </label>
                    <label>
                      Version
                      <input name="version" required defaultValue="1.0" />
                    </label>
                    <label>
                      Source type
                      <select name="source_type">
                        <option value="proposal">Proposal</option>
                        <option value="addendum">Addendum</option>
                        <option value="meeting_notes">Meeting notes</option>
                        <option value="delivery_ticket">Delivery ticket</option>
                      </select>
                    </label>
                    <label>
                      Record status
                      <select name="status">
                        <option>signed</option>
                        <option>unsigned</option>
                        <option>recorded</option>
                        <option>verified</option>
                      </select>
                    </label>
                  </div>
                  <label>
                    Section or ticket reference
                    <input name="reference" required placeholder="§ 3.2" />
                  </label>
                  <label>
                    Applicability
                    <input
                      name="applicability"
                      required
                      placeholder="Phase one checkout"
                    />
                  </label>
                  <label>
                    Import plain text (optional)
                    <input
                      type="file"
                      accept=".txt,text/plain"
                      onChange={async (e) => {
                        const file = e.target.files?.[0];
                        if (!file) return;
                        if (file.size > 65536)
                          return setError(
                            "Choose a text excerpt under 64 KiB.",
                          );
                        try {
                          setExcerpt(await file.text());
                          setError("");
                        } catch (err) {
                          report(err);
                        }
                      }}
                    />
                  </label>
                  <label>
                    Exact source excerpt
                    <textarea
                      name="excerpt"
                      required
                      value={excerpt}
                      onChange={(e) => setExcerpt(e.target.value)}
                      maxLength={65536}
                    />
                  </label>
                </>
              )}
              {editor === "review" && (
                <>
                  {!edit && (
                    <>
                      <label>
                        Request title
                        <input
                          name="title"
                          required
                          placeholder="Add WhatsApp confirmation"
                        />
                      </label>
                      <label>
                        Client message
                        <textarea name="request" required />
                      </label>
                    </>
                  )}
                  <label>
                    Proposed decision
                    <select
                      name="decision"
                      defaultValue={prior?.decision ?? "clarify"}
                    >
                      {Object.entries(decisions).map(([k, v]) => (
                        <option key={k} value={k}>
                          {v}
                        </option>
                      ))}
                    </select>
                  </label>
                  <fieldset>
                    <legend>Supporting evidence</legend>
                    {board?.sources.length ? (
                      board.sources.map((s) => (
                        <label className="check" key={s.source_id}>
                          <input
                            type="checkbox"
                            name="evidence_ids"
                            value={s.source_id}
                            defaultChecked={prior?.evidence_ids.includes(
                              s.source_id,
                            )}
                          />
                          {s.title} · v{s.version} · {s.reference}
                        </label>
                      ))
                    ) : (
                      <p>
                        Add evidence first for an included, bug or estimate
                        decision.
                      </p>
                    )}
                  </fieldset>
                  <label>
                    Reason or clarification question
                    <textarea
                      name="rationale"
                      required
                      defaultValue={prior?.rationale}
                    />
                  </label>
                </>
              )}
              <div className="actions">
                <button className="primary" disabled={busy}>
                  Save {editor === "review" ? "revision" : ""}
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => open(null)}
                >
                  Cancel
                </button>
              </div>
            </form>
          </CardContent>
        </Card>
      ) : !project ? (
        <div className="desk-empty">
          <BriefcaseBusiness />
          <h2>Create your first project</h2>
          <p>
            Keep requests, evidence and reviewer access together for one client.
          </p>
        </div>
      ) : !board ? (
        <p role="status">Loading project…</p>
      ) : (
        <>
          {tab === "Evidence" && <EvidenceFiles key={selected} projectId={selected} />}
          {tab !== "Chat" && (
            <div className="desk-section">
              <h2>
                {tab === "Reviews"
                  ? "Request queue"
                  : tab === "Evidence"
                    ? "Source excerpts"
                    : "Approved follow-ups"}
              </h2>
              {tab !== "Tasks" && (
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => open(tab === "Reviews" ? "review" : "source")}
                >
                  <Plus size={15} />
                  {tab === "Reviews" ? "New request" : "Add source"}
                </button>
              )}
            </div>
          )}
          {tab === "Reviews" &&
            (board.reviews.length ? (
              board.reviews.map((r) => {
                const latest = r.history[r.history.length - 1];
                return (
                  <Card key={r.id} className="desk-card">
                    <CardContent>
                      <div className="desk-section">
                        <h3>{r.title}</h3>
                        <span className="pill">{r.state}</span>
                      </div>
                      <blockquote>{r.request}</blockquote>
                      <p>
                        <b>
                          {decisions[latest.decision as keyof typeof decisions]}
                        </b>{" "}
                        · Revision {r.revision}
                      </p>
                      <p>{latest.rationale}</p>
                      <details>
                        <summary>Revision history and cited evidence</summary>
                        {r.history.map((h) => (
                          <section className="revision" key={h.revision}>
                            <b>
                              Revision {h.revision} · {h.outcome ?? "pending"}
                            </b>
                            <p>
                              {h.decision} · {h.rationale}
                            </p>
                            {h.evidence_ids.map((id) => {
                              const s = board.sources.find(
                                (item) => item.source_id === id,
                              );
                              return (
                                s && (
                                  <blockquote key={id}>
                                    {s.title} · v{s.version} · {s.reference}
                                    <br />
                                    {s.excerpt}
                                  </blockquote>
                                )
                              );
                            })}
                          </section>
                        ))}
                      </details>
                      {r.state === "pending" && (
                        <div className="actions">
                          <button
                            disabled={busy}
                            className="primary"
                            onClick={() => resolve(r, "approve")}
                          >
                            Approve revision
                          </button>
                          <button
                            disabled={busy}
                            onClick={() => open("review", r)}
                          >
                            Edit revision
                          </button>
                          <button
                            disabled={busy}
                            onClick={() => resolve(r, "reject")}
                          >
                            Reject
                          </button>
                        </div>
                      )}
                    </CardContent>
                  </Card>
                );
              })
            ) : (
              <div className="desk-empty">
                <GitPullRequest />
                <h3>No requests yet</h3>
                <p>Submit a client message to start a review.</p>
              </div>
            ))}
          {tab === "Evidence" &&
            (board.sources.length ? (
              board.sources.map((s) => (
                <Card className="desk-card" key={s.source_id}>
                  <CardContent>
                    <div className="desk-section">
                      <h3>{s.title}</h3>
                      <span className="pill">{s.status}</span>
                    </div>
                    <p>
                      {s.source_type.replaceAll("_", " ")} · v{s.version} ·{" "}
                      {s.reference}
                    </p>
                    <blockquote>{s.excerpt}</blockquote>
                    <small>{s.applicability}</small>
                  </CardContent>
                </Card>
              ))
            ) : (
              <div className="desk-empty">
                <FileText />
                <h3>No excerpts yet</h3>
                <p>
                  Add a signed clause, meeting note or verified delivery record.
                </p>
              </div>
            ))}
          {tab === "Chat" && project && (
            <ProjectChat key={project.id} projectId={project.id} />
          )}
          {tab === "Tasks" &&
            (board.tasks.length ? (
              board.tasks.map((t) => (
                <Card className="desk-card" key={t.review_id}>
                  <CardContent>
                    <h3>
                      {board.reviews.find((r) => r.id === t.review_id)?.title}
                    </h3>
                    <p>
                      {t.kind} task ·{" "}
                      {t.delivery === "sent"
                        ? "Integration delivered"
                        : "Available locally"}
                    </p>
                  </CardContent>
                </Card>
              ))
            ) : (
              <div className="desk-empty">
                <ListChecks />
                <h3>No approved tasks</h3>
                <p>
                  Approving a revision creates its corresponding follow-up here.
                </p>
              </div>
            ))}
        </>
      )}
    </section>
  );
}

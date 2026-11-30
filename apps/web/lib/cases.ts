export type Summary = {
  case_id: string; request_id: string; snapshot_id: string; title: string;
  project_id: string; project_name: string;
};
export type Source = {
  source_id: string; document_id: string; title: string; source_type: string;
  version: string; status: string; reference: string; applicability: string; excerpt: string;
};
export type Detail = Summary & { request: string; evidence: Source[] };

export async function read<T>(path: string): Promise<T | null> {
  const base = process.env.SCOPESIGNAL_API_URL || "http://127.0.0.1:8000";
  try {
    const response = await fetch(new URL(path, base), {
      cache: "no-store", signal: AbortSignal.timeout(5000),
    });
    if (!response.ok) return null;
    return await response.json() as T;
  } catch (error) {
    if (error instanceof TypeError || error instanceof DOMException || error instanceof SyntaxError)
      return null;
    throw error;
  }
}


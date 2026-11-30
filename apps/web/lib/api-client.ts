export type Gender = "male" | "female" | "non-binary" | "prefer_not_to_say";

export interface UserProfile {
  user_id: string;
  tenant_id: string;
  email: string;
  first_name: string;
  last_name: string;
  gender: Gender;
  age: number;
}

export interface ChatSummary {
  chat_id: string;
  title: string;
  created_at: string;
}

export interface Citation {
  index: number;
  file_id: string | null;
  filename: string;
  chunk_id: string;
  chunk_index: number;
  excerpt: string;
  score: number;
}

export interface ChatMessage {
  message_id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  project_id?: string | null;
  created_at: string;
}

export interface ChatDetail extends ChatSummary {
  messages: ChatMessage[];
}

let renewal: Promise<boolean> | undefined;

async function authorizedResponse(
  path: string,
  options: RequestInit = {},
): Promise<Response> {
  const init = {
    ...options,
    headers: { "Content-Type": "application/json", ...options.headers },
  };
  let response = await fetch(path, init);
  if (
    response.status === 401 &&
    !["/api/auth/login", "/api/auth/signup", "/api/auth/logout"].includes(path)
  ) {
    renewal ??= fetch("/api/auth/refresh", { method: "POST" })
      .then((r) => r.ok)
      .finally(() => {
        renewal = undefined;
      });
    if (await renewal) response = await fetch(path, init);
    else window.dispatchEvent(new Event("scope:logout"));
  }
  if (!response.ok) {
    const data = await response.json();
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Check the fields and try again.",
    );
  }
  return response;
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  return (await authorizedResponse(path, options)).json();
}

export async function downloadFile(path: string): Promise<Blob> {
  return (await authorizedResponse(path)).blob();
}

export async function streamRequest(
  path: string,
  options: RequestInit = {},
): Promise<Response> {
  return authorizedResponse(path, options);
}

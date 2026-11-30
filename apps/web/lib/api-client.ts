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

export interface ChatMessage {
  message_id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
}

export interface ChatDetail extends ChatSummary {
  messages: ChatMessage[];
}

let renewal: Promise<boolean> | undefined;

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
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
  const data = await response.json();
  if (!response.ok)
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Check the fields and try again.",
    );
  return data as T;
}

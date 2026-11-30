import { NextRequest, NextResponse } from "next/server";

type Context = { params: Promise<{ path: string[] }> };
const access = "scope_access";
const refresh = "scope_refresh";

async function proxy(req: NextRequest, context: Context) {
  const { path } = await context.params;
  if (!path.every((segment) => /^[a-zA-Z0-9_-]+$/.test(segment))) {
    return NextResponse.json({ detail: "Invalid API path" }, { status: 400 });
  }
  const origin = req.headers.get("origin");
  if (
    req.method !== "GET" &&
    origin &&
    new URL(origin).host !== req.headers.get("host")
  ) {
    return NextResponse.json({ detail: "Origin mismatch" }, { status: 403 });
  }
  const endpoint = path.join("/");
  const headers = new Headers({ "Content-Type": "application/json" });
  const token = req.cookies.get(access)?.value;
  if (token) headers.set("Authorization", "Bearer " + token);
  const fileUpload = req.method === "POST" && /^projects\/[a-zA-Z0-9_-]+\/files$/.test(endpoint);
  const target = new URL("/api/" + endpoint, process.env.SCOPESIGNAL_API_URL || "http://127.0.0.1:8000");
  if (fileUpload) {
    headers.set("Content-Type", "application/octet-stream");
    target.searchParams.set("filename", req.nextUrl.searchParams.get("filename") || "");
  }
  let body = fileUpload ? req.body : req.method === "GET" ? undefined : await req.text();
  if (endpoint === "auth/refresh" || endpoint === "auth/logout")
    body = JSON.stringify({
      refresh_token: req.cookies.get(refresh)?.value || null,
    });
  const isStream = endpoint.endsWith("/stream");
  try {
    const upstream = await fetch(
      target,
      {
        ...(fileUpload ? { duplex: "half" } : {}),
        method: req.method,
        body: body || undefined,
        headers,
        cache: "no-store",
        redirect: "error",
        signal: AbortSignal.timeout(isStream ? 120000 : 35000),
      },
    );
    const disposition = upstream.headers.get("content-disposition");
    if (upstream.ok && disposition) {
      return new Response(upstream.body, { headers: {
        "Content-Disposition": disposition,
        "Content-Type": "application/octet-stream",
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "private, no-store",
      } });
    }
    const contentType = upstream.headers.get("content-type") || "";
    if (upstream.ok && contentType.includes("text/event-stream")) {
      return new Response(upstream.body, {
        status: upstream.status,
        headers: {
          "Content-Type": "text/event-stream",
          "Cache-Control": "no-cache, no-transform",
          Connection: "keep-alive",
        },
      });
    }
    const data = await upstream.json();
    const session =
      upstream.ok &&
      ["auth/login", "auth/signup", "auth/refresh"].includes(endpoint);
    const response = NextResponse.json(session ? { user: data.user } : data, {
      status: upstream.status,
      headers: { "Cache-Control": "private, no-store" },
    });
    const options = {
      httpOnly: true,
      sameSite: "lax" as const,
      path: "/api",
      secure: req.nextUrl.protocol === "https:",
    };
    if (session) {
      response.cookies.set(access, data.access_token, options);
      response.cookies.set(refresh, data.refresh_token, options);
    }
    if (
      endpoint === "auth/logout" ||
      (endpoint === "auth/change-password" && upstream.ok)
    ) {
      for (const name of [access, refresh])
        response.cookies.set(name, "", { ...options, maxAge: 0 });
    }
    return response;
  } catch {
    return NextResponse.json(
      { detail: "Workspace API unavailable. Please retry." },
      { status: 502 },
    );
  }
}
export {
  proxy as GET,
  proxy as POST,
  proxy as PATCH,
  proxy as PUT,
  proxy as DELETE,
};

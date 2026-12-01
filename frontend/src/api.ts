export interface FieldError {
  field: string;
  message: string;
}

export class ApiError extends Error {
  status: number;
  errors?: FieldError[];
  constructor(status: number, message: string, errors?: FieldError[]) {
    super(message);
    this.status = status;
    this.errors = errors;
  }
}

export interface Perms {
  owner: boolean;
  can_read: boolean;
  can_update: boolean;
  can_delete: boolean;
}
export interface ResourceMeta {
  id: number;
  title: string;
  owner: string;
  permissions: Perms;
}
export interface ResourceFull extends ResourceMeta {
  content: string;
}
export interface PermissionRow {
  login: string;
  can_read: boolean;
  can_update: boolean;
  can_delete: boolean;
}
export type GrantInput = Omit<PermissionRow, never>;

async function request<T>(method: string, path: string, body?: unknown, token?: string): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Нет связи с сервером");
  }

  let data: unknown = null;
  try {
    data = await res.json();
  } catch {
    /* пустое тело ответа */
  }
  if (!res.ok) {
    const d = (data ?? {}) as { message?: string; errors?: FieldError[] };
    throw new ApiError(res.status, d.message ?? `Ошибка ${res.status}`, d.errors);
  }
  return data as T;
}

export const register = (login: string, password: string) =>
  request<{ message: string }>("POST", "/register", { login, password });
export const login = (login: string, password: string) =>
  request<{ access_token: string }>("POST", "/login", { login, password });

export const listResources = (t: string) => request<ResourceMeta[]>("GET", "/resources", undefined, t);
export const createResource = (t: string, title: string, content: string) =>
  request<ResourceFull>("POST", "/resources", { title, content }, t);
export const getResource = (t: string, id: number) => request<ResourceFull>("GET", `/resources/${id}`, undefined, t);
export const updateResource = (t: string, id: number, content: string) =>
  request<ResourceFull>("PUT", `/resources/${id}`, { content }, t);
export const deleteResource = (t: string, id: number) =>
  request<{ message: string }>("DELETE", `/resources/${id}`, undefined, t);

export const grant = (t: string, id: number, p: GrantInput) =>
  request<{ message: string }>("POST", `/resources/${id}/permissions`, p, t);
export const listGrants = (t: string, id: number) =>
  request<PermissionRow[]>("GET", `/resources/${id}/permissions`, undefined, t);
export const revoke = (t: string, id: number, login: string) =>
  request<{ message: string }>("DELETE", `/resources/${id}/permissions/${encodeURIComponent(login)}`, undefined, t);

import { Auth } from "./api";

export async function login(email: string, password: string) {
  const res = await Auth.login(email, password);
  localStorage.setItem("token", res.data.access_token);
  localStorage.setItem("role", res.data.role);
  localStorage.setItem("email", email);
  return res.data.role;
}

export function logout() {
  localStorage.removeItem("token");
  localStorage.removeItem("role");
  localStorage.removeItem("email");
}

export const role = () => localStorage.getItem("role");
export const email = () => localStorage.getItem("email");
export const isAuthed = () => !!localStorage.getItem("token");

import { LogIn, UserPlus } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { Input } from "../components/ui/Input";
import { api } from "../lib/api";
import { useState } from "react";
import { PublicLayout } from "./Public";

export function AuthPage({ mode, setSession }) {
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const isLogin = mode === "login";
  async function submit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      if (!isLogin) await api("/auth/register", { method: "POST", body: JSON.stringify(form) });
      const tokens = await api("/auth/login", { method: "POST", body: JSON.stringify({ email: form.email, password: form.password }) });
      const user = await api("/auth/me", { token: tokens.access_token });
      setSession({ token: tokens.access_token, refreshToken: tokens.refresh_token, user });
      navigate("/catalog");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }
  return (
    <PublicLayout>
      <main className="mx-auto grid min-h-[calc(100vh-160px)] max-w-6xl gap-8 px-4 py-10 md:grid-cols-[0.95fr_1.05fr] md:items-center md:py-16">
        <section>
          <p className="catalog-mono mb-3 text-xs uppercase tracking-wide text-[#9c7c46]">{isLogin ? "Secure reader access" : "Create your reader profile"}</p>
          <h1 className="catalog-title text-4xl font-black leading-tight text-[#293241] md:text-5xl">
            {isLogin ? "Welcome back to your catalog desk." : "Start building your personal reading ledger."}
          </h1>
          <p className="mt-5 max-w-xl text-lg text-[#5c6670]">
            {isLogin
              ? "Sign in to browse recommendations, borrow books, track returns, and manage your profile."
              : "Register to rate books, receive personalized recommendations, and keep a clean borrowing history."}
          </p>
          <div className="mt-8 grid gap-3 sm:grid-cols-2">
            <Card><h2 className="catalog-title text-lg font-black">Personalized</h2><p className="mt-2 text-sm text-[#5c6670]">Recommendations improve as your ratings and borrowing history grow.</p></Card>
            <Card><h2 className="catalog-title text-lg font-black">Managed</h2><p className="mt-2 text-sm text-[#5c6670]">Admins keep catalog records and borrowing status up to date.</p></Card>
          </div>
        </section>
        <Card className="w-full">
          <h2 className="mb-1 text-2xl font-black text-[#293241]">{isLogin ? "Log in" : "Register"}</h2>
          <p className="mb-6 text-sm text-[#5c6670]">{isLogin ? "Use your reader or admin account." : "Use at least 8 characters for your password."}</p>
          <form className="space-y-3" onSubmit={submit}>
            {!isLogin && (
              <label className="block text-sm font-semibold text-[#293241]">
                Name
                <Input className="mt-1" placeholder="Jane Reader" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
              </label>
            )}
            <label className="block text-sm font-semibold text-[#293241]">
              Email
              <Input className="mt-1" placeholder="you@example.com" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required />
            </label>
            <label className="block text-sm font-semibold text-[#293241]">
              Password
              <Input className="mt-1" placeholder="Minimum 8 characters" type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required minLength={8} />
            </label>
            {error && <p className="rounded-md bg-[#f8d7da] p-3 text-sm text-[#842029]">{error}</p>}
            <Button className="w-full" loading={loading} disabled={loading}>
              {isLogin ? <LogIn size={16} /> : <UserPlus size={16} />}
              {isLogin ? "Log in" : "Create account"}
            </Button>
          </form>
          <p className="mt-5 text-center text-sm text-[#5c6670]">
            {isLogin ? "Need a reader card?" : "Already registered?"}{" "}
            <Link className="font-semibold text-[#355c4a]" to={isLogin ? "/register" : "/login"}>
              {isLogin ? "Create an account" : "Log in"}
            </Link>
          </p>
        </Card>
      </main>
    </PublicLayout>
  );
}

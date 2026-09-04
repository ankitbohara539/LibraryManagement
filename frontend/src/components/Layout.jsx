import { BookOpen, Home, Library, LogOut, Settings, Star, User } from "lucide-react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { Button } from "./ui/Button";

export function Layout({ session, setSession }) {
  const navigate = useNavigate();
  const logout = () => {
    setSession(null);
    navigate("/login");
  };
  const nav = [
    ["Dashboard", "/dashboard", Home],
    ["Catalog", "/catalog", Library],
    ["Recommendations", "/recommendations", Star],
    ["Popular", "/popular", BookOpen],
    ["Profile", "/profile", User],
  ];
  if (session?.user?.role === "ADMIN") nav.push(["Admin", "/admin", Settings]);
  return (
    <div className="min-h-screen bg-[#f7f1e3]">
      <header className="border-b border-[#d7c9aa] bg-[#fffaf0]">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <Link className="text-xl font-black tracking-normal text-[#293241]" to="/catalog">The Card Catalog</Link>
          <nav className="flex flex-wrap gap-1">
            {nav.map(([label, href, Icon]) => (
              <NavLink key={href} to={href} className={({ isActive }) => `inline-flex items-center gap-2 rounded-md px-3 py-2 text-sm ${isActive ? "bg-[#355c4a] text-white" : "text-[#293241] hover:bg-[#e6dcc3]"}`}>
                <Icon size={16} />{label}
              </NavLink>
            ))}
          </nav>
          <Button variant="secondary" onClick={logout}><LogOut size={16} />Log out</Button>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6"><Outlet /></main>
    </div>
  );
}

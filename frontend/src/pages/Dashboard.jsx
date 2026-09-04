import { BookOpen, RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { CatalogBookCard } from "../components/CatalogBookCard";
import { api } from "../lib/api";

export function Dashboard({ session }) {
  const [data, setData] = useState(null);
  const [toast, setToast] = useState("");
  const [busy, setBusy] = useState(null);
  const load = () => api("/recommendations/me?limit=6", { token: session.token }).then(setData);
  useEffect(() => { load(); }, [session.token]);
  async function borrow(bookId) {
    setBusy(bookId);
    try {
      await api(`/books/${bookId}/borrow`, { method: "POST", token: session.token });
      setToast("Book borrowed.");
    } catch (err) {
      setToast(err.message);
    } finally {
      setBusy(null);
    }
  }
  return (
    <section className="catalog-surface space-y-5">
      {toast && <Card className="border-[#33513f] text-sm font-semibold text-[#33513f]">{toast}</Card>}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="catalog-title text-3xl font-black">Welcome, {session.user.name}</h1>
          <p className="text-[#5c6670]">Your recommendation drawer is ready.</p>
        </div>
        <Button variant="secondary" onClick={load}><RefreshCw size={16} />Refresh</Button>
      </div>
      {!data ? <Card>Loading recommendations...</Card> : (
        <div className="card-grid">
          {data.items.map((item) => (
            <CatalogBookCard
              key={item.book.id}
              book={item.book}
              recommendation={item}
              action={<Button loading={busy === item.book.id} disabled={busy === item.book.id} onClick={() => borrow(item.book.id)}><BookOpen size={16} />Borrow</Button>}
            />
          ))}
        </div>
      )}
    </section>
  );
}

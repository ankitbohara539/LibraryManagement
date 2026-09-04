import { BookOpen, RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { CatalogBookCard } from "../components/CatalogBookCard";
import { api } from "../lib/api";

export function Recommendations({ session, kind }) {
  const [data, setData] = useState(null);
  const [tick, setTick] = useState(0);
  const [toast, setToast] = useState("");
  const [busy, setBusy] = useState(null);
  useEffect(() => {
    api(kind === "popular" ? "/recommendations/popular" : "/recommendations/me", { token: session.token }).then(setData);
  }, [kind, session.token, tick]);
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
    <section className="catalog-surface">
      {toast && <Card className="mb-4 border-[#33513f] text-sm font-semibold text-[#33513f]">{toast}</Card>}
      <div className="mb-4 flex items-center justify-between gap-3">
        <h1 className="catalog-title text-2xl font-black text-[#293241]">{kind === "popular" ? "Popular Books" : "Recommended For You"}</h1>
        <Button variant="secondary" onClick={() => setTick(tick + 1)}><RefreshCw size={16} />Refresh</Button>
      </div>
      {!data ? <p>Loading recommendations...</p> : data.items.length === 0 ? <Card>No recommendations yet.</Card> : (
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

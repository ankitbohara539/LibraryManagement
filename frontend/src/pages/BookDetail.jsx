import { BookOpen, Star } from "lucide-react";
import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { api } from "../lib/api";

export function BookDetail({ session }) {
  const { id } = useParams();
  const [book, setBook] = useState(null);
  const [rating, setRating] = useState(8);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { api(`/books/${id}`, { token: session.token }).then(setBook); }, [id, session.token]);
  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    try {
      await api(`/books/${id}/ratings`, { method: "POST", token: session.token, body: JSON.stringify({ rating: Number(rating) }) });
      setMessage("Rating saved.");
    } catch (err) {
      setMessage(err.message);
    } finally {
      setBusy(false);
    }
  }
  async function borrow() {
    setBusy(true);
    try {
      await api(`/books/${id}/borrow`, { method: "POST", token: session.token });
      setMessage("Book borrowed.");
    } catch (err) {
      setMessage(err.message);
    } finally {
      setBusy(false);
    }
  }
  if (!book) return <p>Loading book...</p>;
  return (
    <Card className="max-w-3xl">
      <div className="flex flex-wrap gap-5">
        <div className="grid h-56 w-40 place-items-center rounded-md bg-[#e6dcc3] text-center text-sm font-bold text-[#5c4732]">
          {book.image_url ? <img className="h-full w-full rounded-md object-cover" src={book.image_url} alt="" /> : "NO COVER"}
        </div>
        <div className="min-w-0 flex-1">
          <h1 className="text-3xl font-black text-[#293241]">{book.title}</h1>
          <p className="text-[#5c6670]">{book.author}</p>
          <p className="mt-3 text-sm">{book.publisher} {book.publication_year ? `, ${book.publication_year}` : ""} · {book.genre}</p>
          {book.description && <p className="mt-3 text-sm text-[#5c6670]">{book.description}</p>}
          <form className="mt-6 flex flex-wrap items-end gap-3" onSubmit={submit}>
            <label className="text-sm font-semibold">Your rating
              <select className="ml-2 rounded-md border border-[#cbbd9f] bg-white px-3 py-2" value={rating} onChange={(e) => setRating(e.target.value)}>
                {[1,2,3,4,5,6,7,8,9,10].map((n) => <option key={n}>{n}</option>)}
              </select>
            </label>
            <Button loading={busy} disabled={busy}><Star size={16} />Save rating</Button>
            <Button type="button" variant="secondary" loading={busy} disabled={busy} onClick={borrow}><BookOpen size={16} />Borrow</Button>
          </form>
          {message && <p className="mt-3 rounded-md bg-[#d8f3dc] p-3 text-sm text-[#1b4332]">{message}</p>}
        </div>
      </div>
    </Card>
  );
}

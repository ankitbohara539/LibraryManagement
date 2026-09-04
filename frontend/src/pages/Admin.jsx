import { Check, Database, Edit3, RefreshCw, Save, Trash2, Upload, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { Input } from "../components/ui/Input";
import { api, API_URL } from "../lib/api";

const emptyBook = { isbn: "", title: "", author: "", publisher: "", publication_year: "", genre: "General", description: "", image_url: "" };

export function Admin({ session }) {
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [books, setBooks] = useState([]);
  const [borrows, setBorrows] = useState([]);
  const [book, setBook] = useState(emptyBook);
  const [editing, setEditing] = useState(null);
  const [toast, setToast] = useState("");
  const [busy, setBusy] = useState("");
  const [borrowFilter, setBorrowFilter] = useState({ q: "", status: "" });
  const headers = { Authorization: `Bearer ${session.token}` };

  const load = async () => {
    setBusy("load");
    try {
      const [statsData, usersData, booksData, borrowsData] = await Promise.all([
        api("/admin/stats", { token: session.token }),
        api("/admin/users?page_size=12", { token: session.token }),
        api("/books?page_size=12&sort=date", { token: session.token }),
        api(`/admin/borrows?page_size=12&q=${encodeURIComponent(borrowFilter.q)}${borrowFilter.status ? `&status=${borrowFilter.status}` : ""}`, { token: session.token }),
      ]);
      setStats(statsData);
      setUsers(usersData.items);
      setBooks(booksData.items);
      setBorrows(borrowsData.items);
    } catch (err) {
      setToast(err.message);
    } finally {
      setBusy("");
    }
  };

  useEffect(() => { load(); }, [session.token]);

  function validateBook(payload) {
    if (!payload.isbn.trim()) return "ISBN is required.";
    if (!payload.title.trim()) return "Title is required.";
    return "";
  }

  function bookPayload(source) {
    return { ...source, publication_year: source.publication_year ? Number(source.publication_year) : null };
  }

  async function saveBook(event) {
    event.preventDefault();
    const error = validateBook(book);
    if (error) return setToast(error);
    setBusy("save-book");
    try {
      await api("/admin/books", { method: "POST", token: session.token, body: JSON.stringify(bookPayload(book)) });
      setBook(emptyBook);
      setToast("Book created.");
      load();
    } catch (err) {
      setToast(err.message);
    } finally {
      setBusy("");
    }
  }

  async function updateBook(bookId) {
    const error = validateBook(editing);
    if (error) return setToast(error);
    setBusy(`update-${bookId}`);
    try {
      await api(`/admin/books/${bookId}`, { method: "PATCH", token: session.token, body: JSON.stringify(bookPayload(editing)) });
      setEditing(null);
      setToast("Book updated.");
      load();
    } catch (err) {
      setToast(err.message);
    } finally {
      setBusy("");
    }
  }

  async function deleteBook(bookId) {
    if (!confirm("Delete this book from the catalog?")) return;
    setBusy(`delete-${bookId}`);
    try {
      await api(`/admin/books/${bookId}`, { method: "DELETE", token: session.token });
      setToast("Book deleted.");
      load();
    } catch (err) {
      setToast(err.message);
    } finally {
      setBusy("");
    }
  }

  async function upload(event) {
    const file = event.target.files[0];
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    setBusy("upload");
    try {
      const response = await fetch(`${API_URL}/admin/import`, { method: "POST", headers, body: form });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Import failed");
      setToast(`Import complete: ${body.created} created, ${body.updated} updated.`);
      load();
    } catch (err) {
      setToast(err.message);
    } finally {
      setBusy("");
    }
  }

  async function returnBorrow(recordId) {
    setBusy(`return-${recordId}`);
    try {
      await api(`/admin/borrows/${recordId}/return`, { method: "PATCH", token: session.token });
      setToast("Borrow record returned.");
      load();
    } catch (err) {
      setToast(err.message);
    } finally {
      setBusy("");
    }
  }

  return (
    <div className="space-y-4">
      {toast && <Card className="border-[#33513f] text-sm font-semibold text-[#33513f]">{toast}</Card>}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-black">Admin Desk</h1>
        <Button variant="secondary" loading={busy === "load"} onClick={load}><Database size={16} />Reload</Button>
      </div>
      <div className="grid gap-3 sm:grid-cols-4">
        {["users", "books", "ratings", "loans"].map((key) => <Card key={key}><p className="text-sm uppercase text-[#7c6f57]">{key}</p><b className="text-2xl">{stats?.[key] ?? "..."}</b></Card>)}
      </div>
      <Card>
        <h2 className="mb-3 text-xl font-black">Book Management</h2>
        <BookForm book={book} setBook={setBook} onSubmit={saveBook} busy={busy === "save-book"} submitLabel="Create book" />
        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[760px] text-left text-sm">
            <thead><tr className="border-b border-[#d7c9aa]"><th>Title</th><th>Author</th><th>Genre</th><th>Year</th><th>Actions</th></tr></thead>
            <tbody>
              {books.map((item) => (
                <tr key={item.id} className="border-b border-[#e6dcc3] align-top">
                  {editing?.id === item.id ? (
                    <td colSpan="5" className="py-3">
                      <BookForm book={editing} setBook={setEditing} onSubmit={(e) => { e.preventDefault(); updateBook(item.id); }} busy={busy === `update-${item.id}`} submitLabel="Save" compact />
                    </td>
                  ) : (
                    <>
                      <td className="py-3 font-semibold">{item.title}</td>
                      <td>{item.author}</td>
                      <td>{item.genre}</td>
                      <td>{item.publication_year || ""}</td>
                      <td className="flex gap-2 py-2">
                        <Button variant="secondary" onClick={() => setEditing({ ...item, publication_year: item.publication_year || "" })}><Edit3 size={16} /></Button>
                        <Button variant="danger" loading={busy === `delete-${item.id}`} onClick={() => deleteBook(item.id)}><Trash2 size={16} /></Button>
                      </td>
                    </>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
      <Card>
        <h2 className="mb-3 text-xl font-black">Borrow Tracking</h2>
        <div className="mb-3 flex flex-wrap gap-2">
          <Input placeholder="Search user or book" value={borrowFilter.q} onChange={(e) => setBorrowFilter({ ...borrowFilter, q: e.target.value })} />
          <select className="rounded-md border border-[#cbbd9f] bg-white px-3 py-2" value={borrowFilter.status} onChange={(e) => setBorrowFilter({ ...borrowFilter, status: e.target.value })}>
            <option value="">All</option>
            <option value="active">Active</option>
            <option value="returned">Returned</option>
          </select>
          <Button variant="secondary" onClick={load}><RefreshCw size={16} />Filter</Button>
        </div>
        {borrows.length === 0 ? <p className="text-sm text-[#5c6670]">No borrow records yet.</p> : borrows.map((record) => (
          <p key={record.id} className="flex flex-wrap items-center justify-between gap-3 border-t border-[#e6dcc3] py-2 text-sm">
            <span>{record.user.email} borrowed <b>{record.book.title}</b> · {new Date(record.borrowed_at).toLocaleString()} · {record.status}</span>
            {record.status === "active" && <Button variant="secondary" loading={busy === `return-${record.id}`} onClick={() => returnBorrow(record.id)}><Check size={16} />Return</Button>}
          </p>
        ))}
      </Card>
      <Card>
        <h2 className="mb-3 text-xl font-black">Users</h2>
        {users.map((u) => <p key={u.id} className="flex items-center justify-between border-t border-[#e6dcc3] py-2 text-sm"><span>{u.email} · {u.status}</span><Button variant="secondary" onClick={() => api(`/admin/users/${u.id}/status`, { method: "PATCH", token: session.token, body: JSON.stringify({ status: u.status === "ACTIVE" ? "SUSPENDED" : "ACTIVE" }) }).then(load)}>{u.status === "ACTIVE" ? "Suspend" : "Activate"}</Button></p>)}
      </Card>
      <Card className="flex flex-wrap gap-3">
        <label className="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-md bg-[#e6dcc3] px-4 py-2 text-sm font-semibold"><Upload size={16} />Import CSV<input className="hidden" type="file" accept=".csv" onChange={upload} /></label>
        <Button variant="secondary" onClick={() => api("/admin/recommendations/rebuild", { method: "POST", token: session.token }).then(() => setToast("Recommendation model rebuilt."))}><RefreshCw size={16} />Rebuild model</Button>
      </Card>
    </div>
  );
}

function BookForm({ book, setBook, onSubmit, busy, submitLabel, compact }) {
  const fields = ["isbn", "title", "author", "publisher", "genre", "publication_year", "image_url"];
  return (
    <form className={`grid gap-2 ${compact ? "md:grid-cols-4" : "md:grid-cols-8"}`} onSubmit={onSubmit}>
      {fields.map((field) => <Input key={field} placeholder={field} value={book[field] || ""} onChange={(e) => setBook({ ...book, [field]: e.target.value })} required={field === "isbn" || field === "title"} />)}
      <textarea className="min-h-10 rounded-md border border-[#cbbd9f] bg-white px-3 py-2 md:col-span-2" placeholder="description" value={book.description || ""} onChange={(e) => setBook({ ...book, description: e.target.value })} />
      <Button loading={busy} disabled={busy}><Save size={16} />{submitLabel}</Button>
      {compact && <Button type="button" variant="secondary" onClick={() => setBook(null)}><X size={16} />Cancel</Button>}
    </form>
  );
}

import { Filter, Search } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { CatalogBookCard } from "../components/CatalogBookCard";
import { Input } from "../components/ui/Input";
import { api } from "../lib/api";

export function Catalog({ session }) {
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const [sort, setSort] = useState("title");
  const [genres, setGenres] = useState([]);
  const [selectedGenres, setSelectedGenres] = useState([]);
  const [data, setData] = useState({ total: 0, items: [] });
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams({ q, page, page_size: 12, sort });
    selectedGenres.forEach((item) => params.append("genre", item));
    api(`/books?${params.toString()}`, { token: session.token })
      .then(setData)
      .finally(() => setLoading(false));
  }, [q, page, selectedGenres, session.token, sort]);
  useEffect(() => {
    api("/books/genres", { token: session.token }).then((data) => setGenres(data.items.slice(0, 12)));
  }, [session.token]);
  function toggleGenre(genre) {
    setPage(1);
    setSelectedGenres((current) => current.includes(genre) ? current.filter((item) => item !== genre) : [...current, genre]);
  }
  const pages = Math.max(1, Math.ceil(data.total / 12));
  return (
    <section className="catalog-surface">
      <div className="catalog-rail -mx-4 mb-5" aria-hidden="true" />
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h1 className="catalog-title text-2xl font-black text-[#293241]">Catalog Drawers</h1>
        <form className="flex w-full max-w-md gap-2" onSubmit={(e) => e.preventDefault()}>
          <Input placeholder="Search title, author, genre, ISBN" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
          <Button type="submit"><Search size={16} /></Button>
        </form>
      </div>
      <Card className="mb-4">
        <div className="flex flex-wrap items-center gap-3">
          <label className="text-sm font-semibold">Sort
            <select className="ml-2 rounded-md border border-[#cbbd9f] bg-white px-3 py-2" value={sort} onChange={(e) => { setSort(e.target.value); setPage(1); }}>
              <option value="title">Title</option>
              <option value="date">Newest added</option>
              <option value="rating">Highest rated</option>
            </select>
          </label>
          <span className="inline-flex items-center gap-2 text-sm font-semibold"><Filter size={16} />Genres</span>
          {genres.length === 0 ? <span className="text-sm text-[#5c6670]">No genres yet</span> : genres.map((genre) => (
            <label key={genre} className="inline-flex items-center gap-2 rounded-md border border-[#d7c9aa] px-3 py-2 text-sm">
              <input type="checkbox" checked={selectedGenres.includes(genre)} onChange={() => toggleGenre(genre)} />
              {genre}
            </label>
          ))}
        </div>
      </Card>
      {loading ? <div className="card-grid">{Array.from({ length: 6 }).map((_, i) => <Card key={i} className="h-36 animate-pulse" />)}</div> : data.items.length === 0 ? <Card>No matching books found.</Card> : (
        <div className="card-grid">
          {data.items.map((book) => <CatalogBookCard key={book.id} book={book} />)}
        </div>
      )}
      <div className="mt-5 flex items-center justify-between">
        <Button variant="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</Button>
        <span className="text-sm font-semibold">Page {page} of {pages}</span>
        <Button variant="secondary" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</Button>
      </div>
    </section>
  );
}

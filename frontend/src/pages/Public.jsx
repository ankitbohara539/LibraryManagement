import { BookOpen, Mail, MapPin, ShieldCheck, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";

const featured = [
  ["Dune", "Frank Herbert", "Desert politics, myth, ecology"],
  ["Beloved", "Toni Morrison", "Memory, family, haunting prose"],
  ["Neuromancer", "William Gibson", "Cyberpunk with a pulse"],
];

export function PublicLayout({ children }) {
  return (
    <div className="min-h-screen bg-[#f7f1e3] text-[#293241]">
      <PublicNav />
      {children}
      <PublicFooter />
    </div>
  );
}

function PublicNav() {
  return (
    <header className="sticky top-0 z-20 border-b border-[#e6dcc3] bg-[#fffaf0]/95 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-4">
        <Link className="catalog-title inline-flex items-center gap-2 text-xl font-black text-[#293241]" to="/">
          <BookOpen size={22} className="text-[#355c4a]" />
          The Card Catalog
        </Link>
        <nav className="flex items-center gap-4 text-sm font-semibold text-[#355c4a]">
          <Link to="/about">About</Link>
          <Link to="/contact">Contact</Link>
          <Link to="/login">Login</Link>
          <Link to="/register"><Button className="min-h-9 px-3 py-1.5">Register</Button></Link>
        </nav>
      </div>
    </header>
  );
}

function PublicFooter() {
  return (
    <footer className="border-t border-[#e6dcc3] bg-[#fffaf0]">
      <div className="mx-auto grid max-w-6xl gap-4 px-4 py-8 text-sm text-[#5c6670] md:grid-cols-[1fr_auto] md:items-center">
        <div>
          <p className="catalog-title text-lg font-black text-[#293241]">The Card Catalog</p>
          <p className="mt-1 max-w-2xl">A focused library management system for discovery, borrowing, ratings, and recommendation workflows.</p>
        </div>
        <div className="flex flex-wrap gap-4 font-semibold text-[#355c4a]">
          <Link to="/">Home</Link>
          <Link to="/about">About</Link>
          <Link to="/contact">Contact</Link>
        </div>
      </div>
    </footer>
  );
}

export function Home() {
  return (
    <PublicLayout>
      <main className="mx-auto max-w-6xl px-4 py-10 md:py-16">
        <section className="grid gap-8 md:grid-cols-[1.1fr_0.9fr] md:items-center">
          <div>
            <p className="catalog-mono mb-3 text-xs uppercase tracking-wide text-[#9c7c46]">Book-Crossing hybrid recommender</p>
            <h1 className="catalog-title text-4xl font-black leading-tight text-[#293241] md:text-6xl">Find the next book that feels like it found you.</h1>
            <p className="mt-5 max-w-2xl text-lg text-[#5c6670]">Browse the catalog, rate titles, borrow recommendations, and let content, reader behavior, and popularity signals shape your shelf.</p>
            <div className="mt-7 flex flex-wrap gap-3">
              <Link to="/register"><Button>Get started</Button></Link>
              <Link to="/login"><Button variant="secondary">Sign in</Button></Link>
            </div>
          </div>
          <div className="grid gap-3">
            {featured.map(([title, author, note], index) => (
              <Card key={title} className={index === 1 ? "md:ml-10" : ""}>
                <p className="catalog-mono text-xs uppercase text-[#9c7c46]">Featured card</p>
                <h2 className="catalog-title mt-2 text-2xl font-black">{title}</h2>
                <p className="text-[#5c6670]">{author}</p>
                <p className="mt-3 text-sm">{note}</p>
              </Card>
            ))}
          </div>
        </section>
        <section className="mt-14 grid gap-4 md:grid-cols-3">
          {[
            ["Smart discovery", "Hybrid recommendations blend metadata, ratings, borrowing history, and popularity."],
            ["Clean operations", "Admins manage books, users, imports, returns, and model rebuilds from one focused dashboard."],
            ["Reader profiles", "Users maintain profile details, upload a picture, track borrowing, and rate books."]
          ].map(([title, text]) => (
            <Card key={title}>
              <ShieldCheck className="mb-3 text-[#355c4a]" />
              <h2 className="catalog-title text-xl font-black">{title}</h2>
              <p className="mt-2 text-sm text-[#5c6670]">{text}</p>
            </Card>
          ))}
        </section>
      </main>
    </PublicLayout>
  );
}

export function About() {
  return (
    <PublicLayout>
      <main className="mx-auto max-w-4xl px-4 py-12 md:py-16">
        <Sparkles className="mb-4 text-[#355c4a]" />
        <h1 className="catalog-title text-4xl font-black">About The Card Catalog</h1>
        <p className="mt-5 text-lg text-[#5c6670]">A minimal library management app with recommendations built from title metadata, reader ratings, and borrowing history. It keeps the classic catalog-card feeling while giving admins practical tools for books, users, and loans.</p>
        <div className="mt-8 grid gap-4 md:grid-cols-2">
          <Card><h2 className="catalog-title text-xl font-black">For readers</h2><p className="mt-2 text-sm text-[#5c6670]">Search, filter, rate, borrow, return, and review personalized suggestions.</p></Card>
          <Card><h2 className="catalog-title text-xl font-black">For admins</h2><p className="mt-2 text-sm text-[#5c6670]">Maintain catalog records, track borrowing activity, manage users, and rebuild recommendations.</p></Card>
        </div>
      </main>
    </PublicLayout>
  );
}

export function Contact() {
  return (
    <PublicLayout>
      <main className="mx-auto max-w-4xl px-4 py-12 md:py-16">
        <h1 className="catalog-title text-4xl font-black">Contact</h1>
        <p className="mt-4 max-w-2xl text-lg text-[#5c6670]">Reach the library desk for catalog support, account access, or dataset import help.</p>
        <div className="mt-6 grid gap-3">
          <Card className="flex items-center gap-3"><Mail className="text-[#355c4a]" /> library@example.com</Card>
          <Card className="flex items-center gap-3"><MapPin className="text-[#355c4a]" /> Community Reading Desk</Card>
        </div>
      </main>
    </PublicLayout>
  );
}

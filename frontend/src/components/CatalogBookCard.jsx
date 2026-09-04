import { Link } from "react-router-dom";
import { mediaUrl } from "../lib/api";

function callNumber(bookId) {
  return `BX ${String(bookId).padStart(6, "0")}`;
}

function ScoreRow({ label, value }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

export function CatalogBookCard({ book, recommendation, action }) {
  const score = recommendation?.hybrid_score ?? recommendation?.popularity_score;
  const showScores = recommendation && typeof score === "number";
  const stamp = recommendation?.popularity_score && !recommendation?.hybrid_score
    ? "POPULAR"
    : `${Math.round(Math.min(score || 0, 1) * 100)}% MATCH`;
  const meta = [book.publisher, book.publication_year].filter(Boolean).join(" · ");

  return (
    <article className="index-card">
      <div className="punch-hole punch-hole--top" aria-hidden="true" />
      <div className="punch-hole punch-hole--bottom" aria-hidden="true" />
      {showScores && <div className={`stamp ${recommendation?.popularity_score ? "stamp--popular" : ""}`}>{stamp}</div>}
      <div className="card-body">
        <div className="cover-wrap">
          {book.image_url ? (
            <img className="cover" src={mediaUrl(book.image_url)} alt={`Cover of ${book.title}`} loading="lazy" />
          ) : (
            <div className="cover-fallback">{(book.title || "?").trim().charAt(0).toUpperCase()}</div>
          )}
        </div>
        <div className="card-text">
          <p className="call-number">{callNumber(book.id)}</p>
          <h3 className="card-title">
            <Link to={`/books/${book.id}`}>{book.title || "Untitled"}</Link>
          </h3>
          <p className="card-author">{book.author ? `by ${book.author}` : "Unknown author"}</p>
          <p className="card-meta">{meta || `ISBN ${book.isbn}`}</p>
          {showScores && (
            <dl className="score-list">
              <ScoreRow label="content" value={(recommendation.content_score || 0).toFixed(2)} />
              <ScoreRow label="collab" value={(recommendation.collaborative_score || 0).toFixed(2)} />
              <ScoreRow label="history" value={(recommendation.history_score || 0).toFixed(2)} />
            </dl>
          )}
          {action && <div className="mt-3">{action}</div>}
        </div>
      </div>
    </article>
  );
}

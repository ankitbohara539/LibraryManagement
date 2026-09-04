from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.domain.models import Book, BorrowHistory, Rating


@dataclass
class RecommendationItem:
    book: Book
    hybrid_score: float
    content_score: float = 0
    collaborative_score: float = 0
    history_score: float = 0
    popularity_score: float = 0
    reason: str = "Hybrid match"


class DatabaseRecommender:
    def __init__(self, session_factory: sessionmaker):
        self.session_factory = session_factory
        self.available = False
        self.rebuild()

    def rebuild(self):
        with self.session_factory() as db:
            books = db.scalars(select(Book).where(Book.is_deleted.is_(False))).all()
            ratings = db.scalars(select(Rating)).all()
            history = db.scalars(select(BorrowHistory)).all()
        self.books_df = pd.DataFrame(
            [
                {
                    "Book_ID": b.id,
                    "title": b.title,
                    "author": b.author,
                    "publisher": b.publisher,
                    "year": b.publication_year or "",
                }
                for b in books
            ]
        )
        self.ratings_df = pd.DataFrame([{"User_ID": r.user_id, "Book_ID": r.book_id, "Rating": r.rating} for r in ratings])
        self.history_df = pd.DataFrame([{"User_ID": h.user_id, "Book_ID": h.book_id} for h in history])
        self.available = len(self.books_df) > 0
        if not self.available:
            self.popularity = pd.DataFrame(columns=["Book_ID", "popularity_score"])
            self.user_item = pd.DataFrame()
            self.user_similarity_df = pd.DataFrame()
            return
        self.books_df["content"] = (
            self.books_df["title"].fillna("")
            + " "
            + self.books_df["author"].fillna("")
            + " "
            + self.books_df["publisher"].fillna("")
            + " "
            + self.books_df["year"].astype(str)
        )
        self.tfidf = TfidfVectorizer(stop_words="english", lowercase=True, max_features=50000)
        self.tfidf_matrix = self.tfidf.fit_transform(self.books_df["content"])
        self.book_index = pd.Series(self.books_df.index, index=self.books_df["Book_ID"]).drop_duplicates()
        self._build_collaborative()
        self._build_popularity()

    def _build_collaborative(self):
        if self.ratings_df.empty:
            self.user_item = pd.DataFrame()
            self.user_similarity_df = pd.DataFrame()
            return
        self.user_item = self.ratings_df.pivot_table(index="User_ID", columns="Book_ID", values="Rating", fill_value=0)
        sim = cosine_similarity(csr_matrix(self.user_item.values))
        self.user_similarity_df = pd.DataFrame(sim, index=self.user_item.index, columns=self.user_item.index)

    def _build_popularity(self):
        if self.ratings_df.empty:
            self.popularity = pd.DataFrame({"Book_ID": self.books_df["Book_ID"], "popularity_score": 0.1})
            return
        stats = self.ratings_df.groupby("Book_ID")["Rating"].agg(rating_count="count", avg_rating="mean").reset_index()
        access = self.history_df.groupby("Book_ID").size().rename("access_count").reset_index() if not self.history_df.empty else pd.DataFrame(columns=["Book_ID", "access_count"])
        stats = stats.merge(access, on="Book_ID", how="outer").fillna({"rating_count": 0, "avg_rating": 0, "access_count": 0})
        global_mean = self.ratings_df["Rating"].mean()
        min_votes = stats["rating_count"].quantile(0.60) or 1
        stats["bayesian_score"] = (stats["rating_count"] / (stats["rating_count"] + min_votes)) * stats["avg_rating"] + (
            min_votes / (stats["rating_count"] + min_votes)
        ) * global_mean
        max_access = stats["access_count"].max() or 1
        stats["popularity_score"] = 0.85 * (stats["bayesian_score"] / 10) + 0.15 * (stats["access_count"] / max_access)
        self.popularity = stats.sort_values("popularity_score", ascending=False)

    def popular(self, db: Session, limit: int = 10, exclude: set[int] | None = None) -> list[RecommendationItem]:
        exclude = exclude or set()
        if self.popularity.empty:
            return []
        ids = [int(x) for x in self.popularity[~self.popularity["Book_ID"].isin(exclude)].head(limit)["Book_ID"].tolist()]
        books = {b.id: b for b in db.scalars(select(Book).where(Book.id.in_(ids))).all()} if ids else {}
        return [
            RecommendationItem(book=books[i], hybrid_score=0, popularity_score=1, reason="Popular with readers")
            for i in ids
            if i in books
        ]

    def recommend(self, db: Session, user_id: int, limit: int = 10):
        if not self.available or self.ratings_df.empty:
            return True, "popular", self.popular(db, limit)
        rated = set(self.ratings_df[self.ratings_df["User_ID"] == user_id]["Book_ID"])
        borrowed = set(self.history_df[self.history_df["User_ID"] == user_id]["Book_ID"]) if not self.history_df.empty else set()
        seen = rated | borrowed
        if not seen:
            return True, "popular", self.popular(db, limit)
        content = self._content_scores(user_id, seen)
        collab = self._collab_scores(user_id, seen)
        candidates = pd.merge(content, collab, on="Book_ID", how="outer").fillna(0)
        if candidates.empty:
            return False, "popular", self.popular(db, limit, seen)
        for col in ["Content_Score", "Collaborative_Score"]:
            max_value = candidates[col].max()
            if max_value > 0:
                candidates[col] = candidates[col] / max_value
        candidates["Hybrid_Score"] = 0.55 * candidates["Content_Score"] + 0.45 * candidates["Collaborative_Score"]
        candidates = candidates.sort_values("Hybrid_Score", ascending=False).head(limit)
        ids = [int(x) for x in candidates["Book_ID"].tolist()]
        books = {b.id: b for b in db.scalars(select(Book).where(Book.id.in_(ids))).all()}
        items = []
        for _, row in candidates.iterrows():
            book = books.get(int(row["Book_ID"]))
            if book:
                items.append(
                    RecommendationItem(
                        book=book,
                        hybrid_score=round(float(row["Hybrid_Score"]), 4),
                        content_score=round(float(row["Content_Score"]), 4),
                        collaborative_score=round(float(row["Collaborative_Score"]), 4),
                    )
                )
        if len(items) < limit:
            items.extend(self.popular(db, limit - len(items), seen | {item.book.id for item in items}))
        return False, "hybrid", items

    def _content_scores(self, user_id: int, seen: set[int]):
        liked = self.ratings_df[(self.ratings_df["User_ID"] == user_id) & (self.ratings_df["Rating"] >= 7)]["Book_ID"].tolist()
        preference = [book_id for book_id in dict.fromkeys(liked + list(seen)) if book_id in self.book_index]
        if not preference:
            return pd.DataFrame(columns=["Book_ID", "Content_Score"])
        indices = [self.book_index[book_id] for book_id in preference]
        profile = np.asarray(self.tfidf_matrix[indices].mean(axis=0)).reshape(1, -1)
        scores = cosine_similarity(profile, self.tfidf_matrix).flatten()
        result = pd.DataFrame({"Book_ID": self.books_df["Book_ID"].values, "Content_Score": scores})
        return result[~result["Book_ID"].isin(seen)].sort_values("Content_Score", ascending=False).head(100)

    def _collab_scores(self, user_id: int, seen: set[int]):
        if self.user_similarity_df.empty or user_id not in self.user_item.index:
            return pd.DataFrame(columns=["Book_ID", "Collaborative_Score"])
        sims = self.user_similarity_df[user_id].drop(user_id).sort_values(ascending=False)
        sims = sims[sims > 0].head(20)
        if sims.empty:
            return pd.DataFrame(columns=["Book_ID", "Collaborative_Score"])
        rows = self.ratings_df[self.ratings_df["User_ID"].isin(sims.index)].copy()
        rows = rows[(rows["Rating"] >= 6) & (~rows["Book_ID"].isin(seen))]
        if rows.empty:
            return pd.DataFrame(columns=["Book_ID", "Collaborative_Score"])
        rows["similarity"] = rows["User_ID"].map(sims)
        rows["weighted"] = rows["similarity"] * rows["Rating"]
        return rows.groupby("Book_ID")["weighted"].sum().reset_index().rename(columns={"weighted": "Collaborative_Score"}).head(100)

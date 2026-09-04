"""
recommender.py
==============
Core recommendation engine for the Book-Crossing hybrid recommender.
"""

import random
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class BookRecommender:
    """
    Loads the Book-Crossing CSVs, builds the content-based, collaborative
    and popularity models, and exposes methods to fetch recommendations,
    user profiles and book/catalog data for a web frontend.
    """

    def __init__(
        self,
        data_dir="book_crossing",
        content_weight=0.5,
        collaborative_weight=0.5,
        history_weight=0.2,
        min_similar_users=20,
        min_positive_rating=6,
    ):
        self.data_dir = Path(data_dir)

        self.content_weight = content_weight
        self.collaborative_weight = collaborative_weight
        self.history_weight = history_weight
        self.min_similar_users = min_similar_users
        self.min_positive_rating = min_positive_rating

        self._load_data()
        self._clean_data()
        self._build_content_model()
        self._build_collaborative_model()
        self._build_popularity_model()
        self._build_lookups()

    # ------------------------------------------------------------------
    # 1. LOAD DATA
    # ------------------------------------------------------------------

    def _load_data(self):
        self.books = pd.read_csv(
            self.data_dir / "books.csv", sep="|", encoding="utf-8", dtype=str
        )
        self.users = pd.read_csv(
            self.data_dir / "users.csv", sep="|", encoding="utf-8", dtype=str
        )
        self.history = pd.read_csv(
            self.data_dir / "history.csv", sep="|", encoding="utf-8", dtype=str
        )
        self.ratings = pd.read_csv(
            self.data_dir / "ratings.csv", sep="|", encoding="utf-8", dtype=str
        )

    # ------------------------------------------------------------------
    # 2. CLEAN / STANDARDIZE DATA
    # ------------------------------------------------------------------

    def _clean_data(self):
        books, users, history, ratings = (
            self.books,
            self.users,
            self.history,
            self.ratings,
        )

        books["Book_ID"] = pd.to_numeric(books["Book_ID"], errors="coerce")
        users["User_ID"] = pd.to_numeric(users["User_ID"], errors="coerce")
        history["User_ID"] = pd.to_numeric(history["User_ID"], errors="coerce")
        history["Book_ID"] = pd.to_numeric(history["Book_ID"], errors="coerce")
        history["Accessed"] = pd.to_numeric(history["Accessed"], errors="coerce")
        ratings["User_ID"] = pd.to_numeric(ratings["User_ID"], errors="coerce")
        ratings["Book_ID"] = pd.to_numeric(ratings["Book_ID"], errors="coerce")
        ratings["Rating"] = pd.to_numeric(ratings["Rating"], errors="coerce")

        books.dropna(subset=["Book_ID"], inplace=True)
        users.dropna(subset=["User_ID"], inplace=True)
        history.dropna(subset=["User_ID", "Book_ID"], inplace=True)
        ratings.dropna(subset=["User_ID", "Book_ID", "Rating"], inplace=True)

        books["Book_ID"] = books["Book_ID"].astype(int)
        users["User_ID"] = users["User_ID"].astype(int)
        history["User_ID"] = history["User_ID"].astype(int)
        history["Book_ID"] = history["Book_ID"].astype(int)
        ratings["User_ID"] = ratings["User_ID"].astype(int)
        ratings["Book_ID"] = ratings["Book_ID"].astype(int)

        for column in ["Book_Title", "Book_Author", "Publisher"]:
            books[column] = books[column].fillna("").astype(str).str.strip()

        books["Year_Of_Publication"] = (
            books["Year_Of_Publication"].fillna("").astype(str).str.strip()
        )

        for column in ["Image_URL_S", "Image_URL_M", "Image_URL_L"]:
            if column in books.columns:
                books[column] = books[column].fillna("").astype(str).str.strip()

        users["Location"] = users["Location"].fillna("").astype(str).str.strip()
        users["Age"] = users["Age"].fillna("").astype(str).str.strip()

        ratings.drop_duplicates(subset=["User_ID", "Book_ID"], keep="last", inplace=True)
        books.drop_duplicates(subset=["Book_ID"], keep="first", inplace=True)

        valid_book_ids = set(books["Book_ID"])
        self.history = history[history["Book_ID"].isin(valid_book_ids)].reset_index(drop=True)
        self.ratings = ratings[ratings["Book_ID"].isin(valid_book_ids)].reset_index(drop=True)
        self.books = books.reset_index(drop=True)
        self.users = users.reset_index(drop=True)

    # ------------------------------------------------------------------
    # 3. CONTENT-BASED MODEL (TF-IDF)
    # ------------------------------------------------------------------

    def _build_content_model(self):
        books = self.books

        books["content"] = (
            books["Book_Title"] + " " + books["Book_Author"] + " " +
            books["Publisher"] + " " + books["Year_Of_Publication"]
        )

        self.tfidf = TfidfVectorizer(
            stop_words="english", lowercase=True, max_features=50000
        )
        self.tfidf_matrix = self.tfidf.fit_transform(books["content"])

        self.book_index = pd.Series(books.index, index=books["Book_ID"]).drop_duplicates()

    # ------------------------------------------------------------------
    # 4. COLLABORATIVE MODEL (user-user cosine similarity)
    # ------------------------------------------------------------------

    def _build_collaborative_model(self):
        ratings = self.ratings

        self.user_item = ratings.pivot_table(
            index="User_ID", columns="Book_ID", values="Rating", fill_value=0
        )

        user_item_sparse = csr_matrix(self.user_item.values)
        user_similarity = cosine_similarity(user_item_sparse)

        self.user_similarity_df = pd.DataFrame(
            user_similarity, index=self.user_item.index, columns=self.user_item.index
        )

    # ------------------------------------------------------------------
    # 5. POPULARITY / COLD-START MODEL
    # ------------------------------------------------------------------

    def _build_popularity_model(self):
        ratings = self.ratings

        stats = (
            ratings.groupby("Book_ID")["Rating"]
            .agg(rating_count="count", avg_rating="mean")
            .reset_index()
        )

        access_counts = (
            self.history.groupby("Book_ID").size().rename("access_count").reset_index()
        )

        stats = stats.merge(access_counts, on="Book_ID", how="outer").fillna(
            {"rating_count": 0, "avg_rating": 0, "access_count": 0}
        )

        global_mean = ratings["Rating"].mean() if len(ratings) else 0
        min_votes = stats["rating_count"].quantile(0.60) or 1

        v = stats["rating_count"]
        r = stats["avg_rating"]

        stats["bayesian_score"] = (
            (v / (v + min_votes)) * r + (min_votes / (v + min_votes)) * global_mean
        )

        max_access = stats["access_count"].max() or 1
        stats["popularity_score"] = (
            0.85 * (stats["bayesian_score"] / 10.0)
            + 0.15 * (stats["access_count"] / max_access)
        )

        self.popularity = stats.sort_values(
            "popularity_score", ascending=False
        ).reset_index(drop=True)

    # ------------------------------------------------------------------
    # 6. LOOKUPS
    # ------------------------------------------------------------------

    def _build_lookups(self):
        self.books_by_id = self.books.set_index("Book_ID", drop=False)

        self.rated_user_ids = set(self.ratings["User_ID"].unique())
        self.history_user_ids = set(self.history["User_ID"].unique())
        self.valid_user_ids = sorted(self.rated_user_ids | self.history_user_ids)

    # ------------------------------------------------------------------
    # BOOK HELPERS
    # ------------------------------------------------------------------

    def _book_row_to_dict(self, row):
        return {
            "book_id": int(row["Book_ID"]),
            "title": row["Book_Title"],
            "author": row["Book_Author"],
            "publisher": row["Publisher"],
            "year": row["Year_Of_Publication"],
            "cover": row.get("Image_URL_M") or row.get("Image_URL_L") or row.get("Image_URL_S") or "",
        }

    def get_book(self, book_id):
        if book_id not in self.books_by_id.index:
            return None
        return self._book_row_to_dict(self.books_by_id.loc[book_id])

    def search_books(self, query="", limit=24, offset=0):
        books = self.books
        if query:
            q = query.strip().lower()
            mask = (
                books["Book_Title"].str.lower().str.contains(q, na=False)
                | books["Book_Author"].str.lower().str.contains(q, na=False)
            )
            results = books[mask]
        else:
            results = books

        total = len(results)
        page = results.iloc[offset: offset + limit]
        return {
            "total": int(total),
            "items": [self._book_row_to_dict(r) for _, r in page.iterrows()],
        }

    # ------------------------------------------------------------------
    # USER HELPERS
    # ------------------------------------------------------------------

    def list_users(self, query="", limit=24, offset=0):
        users = self.users
        if query:
            q = query.strip().lower()
            if q.isdigit():
                mask = users["User_ID"].astype(str).str.contains(q)
            else:
                mask = users["Location"].str.lower().str.contains(q, na=False)
            results = users[mask]
        else:
            results = users[users["User_ID"].isin(self.valid_user_ids)]

        total = len(results)
        page = results.iloc[offset: offset + limit]

        items = []
        for _, row in page.iterrows():
            uid = int(row["User_ID"])
            items.append(
                {
                    "user_id": uid,
                    "location": row["Location"],
                    "age": row["Age"],
                    "num_ratings": int((self.ratings["User_ID"] == uid).sum()),
                    "num_history": int((self.history["User_ID"] == uid).sum()),
                }
            )
        return {"total": int(total), "items": items}

    def random_user(self):
        return int(random.choice(self.valid_user_ids))

    def get_user(self, user_id):
        user_id = int(user_id)
        user_row = self.users[self.users["User_ID"] == user_id]
        if user_row.empty:
            return None
        row = user_row.iloc[0]

        user_ratings = self.ratings[self.ratings["User_ID"] == user_id].merge(
            self.books[["Book_ID", "Book_Title", "Book_Author"]], on="Book_ID", how="left"
        ).sort_values("Rating", ascending=False)

        top_rated = [
            {
                "book_id": int(r["Book_ID"]),
                "title": r["Book_Title"],
                "author": r["Book_Author"],
                "rating": float(r["Rating"]),
            }
            for _, r in user_ratings.head(10).iterrows()
        ]

        return {
            "user_id": user_id,
            "location": row["Location"],
            "age": row["Age"],
            "num_ratings": int(len(user_ratings)),
            "num_history": int((self.history["User_ID"] == user_id).sum()),
            "is_known": user_id in self.valid_user_ids,
            "top_rated": top_rated,
        }

    # ------------------------------------------------------------------
    # CONTENT-BASED RECOMMENDATIONS
    # ------------------------------------------------------------------

    def content_recommendations(self, user_id, candidate_count=100):
        user_ratings = self.ratings[self.ratings["User_ID"] == user_id]
        liked_books = user_ratings[user_ratings["Rating"] >= 7]["Book_ID"].tolist()
        accessed_books = self.history[self.history["User_ID"] == user_id]["Book_ID"].tolist()

        preference_books = list(dict.fromkeys(liked_books + accessed_books))
        preference_indices = [
            self.book_index[b] for b in preference_books if b in self.book_index
        ]

        if not preference_indices:
            return pd.DataFrame(columns=["Book_ID", "Content_Score"])

        user_profile = np.asarray(
            self.tfidf_matrix[preference_indices].mean(axis=0)
        ).reshape(1, -1)

        scores = cosine_similarity(user_profile, self.tfidf_matrix).flatten()

        result = pd.DataFrame({"Book_ID": self.books["Book_ID"].values, "Content_Score": scores})

        interacted_books = set(user_ratings["Book_ID"]).union(set(accessed_books))
        result = result[~result["Book_ID"].isin(interacted_books)]

        return result.sort_values("Content_Score", ascending=False).head(candidate_count)

    # ------------------------------------------------------------------
    # COLLABORATIVE RECOMMENDATIONS
    # ------------------------------------------------------------------

    def collaborative_recommendations(self, user_id, candidate_count=100):
        if user_id not in self.user_item.index:
            return pd.DataFrame(columns=["Book_ID", "Collaborative_Score"])

        similarities = (
            self.user_similarity_df[user_id].drop(user_id).sort_values(ascending=False)
        )
        similarities = similarities[similarities > 0].head(self.min_similar_users)

        if similarities.empty:
            return pd.DataFrame(columns=["Book_ID", "Collaborative_Score"])

        user_rated_books = set(self.ratings[self.ratings["User_ID"] == user_id]["Book_ID"])

        similar_ids = similarities.index.tolist()
        similar_ratings = self.ratings[self.ratings["User_ID"].isin(similar_ids)].copy()
        similar_ratings = similar_ratings[similar_ratings["Rating"] >= self.min_positive_rating]
        similar_ratings = similar_ratings[~similar_ratings["Book_ID"].isin(user_rated_books)]

        if similar_ratings.empty:
            return pd.DataFrame(columns=["Book_ID", "Collaborative_Score"])

        similar_ratings["similarity"] = similar_ratings["User_ID"].map(similarities)
        similar_ratings["weighted"] = similar_ratings["similarity"] * similar_ratings["Rating"]

        result = (
            similar_ratings.groupby("Book_ID")["weighted"]
            .sum()
            .reset_index()
            .rename(columns={"weighted": "Collaborative_Score"})
        )

        return result.sort_values("Collaborative_Score", ascending=False).head(candidate_count)

    # ------------------------------------------------------------------
    # HISTORY SIGNAL
    # ------------------------------------------------------------------

    def history_scores(self, user_id):
        user_history = self.history[self.history["User_ID"] == user_id]
        if user_history.empty:
            return pd.DataFrame(columns=["Book_ID", "History_Score"])

        counts = user_history.groupby("Book_ID").size().reset_index(name="Access_Count")
        max_count = counts["Access_Count"].max()
        
        if max_count > 0:
            counts["History_Score"] = counts["Access_Count"] / max_count
        else:
            counts["History_Score"] = 0
        
        accessed_books = set(user_history["Book_ID"])
        counts = counts[~counts["Book_ID"].isin(accessed_books)]
        
        return counts[["Book_ID", "History_Score"]]

    # ------------------------------------------------------------------
    # POPULARITY / COLD-START RECOMMENDATIONS
    # ------------------------------------------------------------------

    def popular_books(self, top_n=10, exclude_book_ids=None):
        exclude_book_ids = exclude_book_ids or set()
        pop = self.popularity[~self.popularity["Book_ID"].isin(exclude_book_ids)].head(top_n)

        merged = pop.merge(
            self.books[["Book_ID", "Book_Title", "Book_Author", "Publisher",
                        "Year_Of_Publication", "Image_URL_M"]],
            on="Book_ID", how="left",
        )

        results = []
        for _, row in merged.iterrows():
            results.append({
                "book_id": int(row["Book_ID"]),
                "title": row["Book_Title"],
                "author": row["Book_Author"],
                "publisher": row["Publisher"],
                "year": row["Year_Of_Publication"],
                "cover": row["Image_URL_M"],
                "content_score": 0.0,
                "collaborative_score": 0.0,
                "history_score": 0.0,
                "popularity_score": round(float(row["popularity_score"]), 4),
                "hybrid_score": round(float(row["popularity_score"]), 4),
                "avg_rating": round(float(row["avg_rating"]), 2),
                "rating_count": int(row["rating_count"]),
            })
        return results

    # ------------------------------------------------------------------
    # HYBRID RECOMMENDATION
    # ------------------------------------------------------------------

    def recommend(self, user_id, top_n=10, content_weight=None, collaborative_weight=None):
        user_id = int(user_id)
        content_weight = self.content_weight if content_weight is None else content_weight
        collaborative_weight = (
            self.collaborative_weight if collaborative_weight is None else collaborative_weight
        )

        is_known = user_id in self.valid_user_ids

        if not is_known:
            return {
                "user_id": user_id,
                "cold_start": True,
                "strategy": "popularity",
                "recommendations": self.popular_books(top_n=top_n),
            }

        content_df = self.content_recommendations(user_id, candidate_count=100)
        collaborative_df = self.collaborative_recommendations(user_id, candidate_count=100)
        history_df = self.history_scores(user_id)

        candidates = pd.merge(content_df, collaborative_df, on="Book_ID", how="outer")
        candidates = pd.merge(candidates, history_df, on="Book_ID", how="outer")

        for col in ["Content_Score", "Collaborative_Score", "History_Score"]:
            if col not in candidates.columns:
                candidates[col] = 0.0
            candidates[col] = candidates[col].fillna(0)

        content_max = candidates["Content_Score"].max()
        collab_max = candidates["Collaborative_Score"].max()
        history_max = candidates["History_Score"].max()
        
        if content_max > 0:
            candidates["Content_Score"] = candidates["Content_Score"] / content_max
        if collab_max > 0:
            candidates["Collaborative_Score"] = candidates["Collaborative_Score"] / collab_max
        if history_max > 0:
            candidates["History_Score"] = candidates["History_Score"] / history_max
        else:
            candidates["History_Score"] = 0.1

        candidates["Hybrid_Score"] = (
            content_weight * candidates["Content_Score"]
            + collaborative_weight * candidates["Collaborative_Score"]
            + self.history_weight * candidates["History_Score"]
        )

        rated_books = set(self.ratings[self.ratings["User_ID"] == user_id]["Book_ID"])
        accessed_books = set(self.history[self.history["User_ID"] == user_id]["Book_ID"])
        already_seen = rated_books | accessed_books

        candidates = candidates[~candidates["Book_ID"].isin(already_seen)]
        candidates = candidates.sort_values("Hybrid_Score", ascending=False)

        strategy = "hybrid"

        if candidates.empty or candidates["Hybrid_Score"].max() <= 0:
            return {
                "user_id": user_id,
                "cold_start": False,
                "strategy": "popularity",
                "recommendations": self.popular_books(top_n=top_n, exclude_book_ids=already_seen),
            }

        candidates = candidates.head(top_n)

        if len(candidates) < top_n:
            already_shown = already_seen | set(candidates["Book_ID"])
            filler = self.popular_books(top_n=top_n - len(candidates), exclude_book_ids=already_shown)
        else:
            filler = []

        merged = candidates.merge(
            self.books[["Book_ID", "Book_Title", "Book_Author", "Publisher",
                        "Year_Of_Publication", "Image_URL_M"]],
            on="Book_ID", how="left",
        )

        recommendations = []
        for _, row in merged.iterrows():
            recommendations.append({
                "book_id": int(row["Book_ID"]),
                "title": row["Book_Title"],
                "author": row["Book_Author"],
                "publisher": row["Publisher"],
                "year": row["Year_Of_Publication"],
                "cover": row["Image_URL_M"],
                "content_score": round(float(row["Content_Score"]), 4),
                "collaborative_score": round(float(row["Collaborative_Score"]), 4),
                "history_score": round(float(row["History_Score"]), 4),
                "hybrid_score": round(float(row["Hybrid_Score"]), 4),
            })

        recommendations.extend(filler)

        return {
            "user_id": user_id,
            "cold_start": False,
            "strategy": strategy,
            "recommendations": recommendations[:top_n],
        }

    # ------------------------------------------------------------------
    # STATS
    # ------------------------------------------------------------------

    def stats(self):
        return {
            "books": int(len(self.books)),
            "users": int(len(self.users)),
            "ratings": int(len(self.ratings)),
            "history": int(len(self.history)),
            "rating_users": int(self.ratings["User_ID"].nunique()),
            "history_users": int(self.history["User_ID"].nunique()),
        }
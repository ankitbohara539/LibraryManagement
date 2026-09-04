import { ImagePlus, RotateCcw, Save, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { Input } from "../components/ui/Input";
import { api, API_URL, mediaUrl } from "../lib/api";

export function Profile({ session, setSession }) {
  const [form, setForm] = useState({
    name: session.user.name,
    bio: session.user.bio || "",
    location: session.user.location || "",
  });
  const [ratings, setRatings] = useState([]);
  const [history, setHistory] = useState([]);
  const [toast, setToast] = useState("");
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [preview, setPreview] = useState(mediaUrl(session.user.profile_image_url));

  const loadHistory = () => api("/users/me/history", { token: session.token }).then(setHistory);

  useEffect(() => {
    api("/users/me/ratings", { token: session.token }).then(setRatings);
    loadHistory();
  }, [session.token]);

  async function save(event) {
    event.preventDefault();
    setSaving(true);
    try {
      const user = await api("/auth/me", { method: "PATCH", token: session.token, body: JSON.stringify(form) });
      setSession({ ...session, user });
      setToast("Profile saved.");
    } catch (err) {
      setToast(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function uploadImage(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      setToast("Use a JPEG, PNG, or WebP image.");
      return;
    }
    if (file.size > 2 * 1024 * 1024) {
      setToast("Profile picture must be 2MB or smaller.");
      return;
    }
    setPreview(URL.createObjectURL(file));
    setUploading(true);
    const body = new FormData();
    body.append("file", file);
    try {
      const response = await fetch(`${API_URL}/users/me/profile-picture`, {
        method: "POST",
        headers: { Authorization: `Bearer ${session.token}` },
        body,
      });
      const user = await response.json();
      if (!response.ok) throw new Error(user.detail || "Upload failed");
      setSession({ ...session, user });
      setPreview(mediaUrl(user.profile_image_url));
      setToast("Profile picture updated.");
    } catch (err) {
      setToast(err.message);
    } finally {
      setUploading(false);
    }
  }

  async function removeImage() {
    setUploading(true);
    try {
      const user = await api("/users/me/profile-picture", { method: "DELETE", token: session.token });
      setSession({ ...session, user });
      setPreview("");
      setToast("Profile picture removed.");
    } catch (err) {
      setToast(err.message);
    } finally {
      setUploading(false);
    }
  }

  async function returnBook(recordId) {
    await api(`/users/me/history/${recordId}/return`, { method: "PATCH", token: session.token });
    setToast("Book returned.");
    loadHistory();
  }

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {toast && <Card className="border-[#33513f] text-sm font-semibold text-[#33513f] lg:col-span-2">{toast}</Card>}
      <Card>
        <h1 className="mb-4 text-2xl font-black">Reader Profile</h1>
        <div className="mb-4 flex items-center gap-4">
          <div className="grid h-24 w-24 place-items-center overflow-hidden rounded-full bg-[#e6dcc3] text-xl font-black">
            {preview ? <img className="h-full w-full object-cover" src={preview} alt="Profile preview" /> : session.user.name.charAt(0)}
          </div>
          <div className="flex flex-wrap gap-2">
            <label className="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-md bg-[#e6dcc3] px-4 py-2 text-sm font-semibold">
              {uploading ? <span className="h-4 w-4 animate-spin rounded-full border-2 border-current border-r-transparent" /> : <ImagePlus size={16} />}
              Change
              <input className="hidden" type="file" accept="image/jpeg,image/png,image/webp" onChange={uploadImage} />
            </label>
            <Button type="button" variant="secondary" loading={uploading} disabled={uploading || !preview} onClick={removeImage}><Trash2 size={16} />Remove</Button>
          </div>
        </div>
        <form className="space-y-3" onSubmit={save}>
          <Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          <Input placeholder="Location" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
          <textarea className="min-h-28 w-full rounded-md border border-[#cbbd9f] bg-white px-3 py-2 outline-none focus:ring-2 focus:ring-[#355c4a]" placeholder="Bio" value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} />
          <p className="text-sm text-[#5c6670]">{session.user.email} · {session.user.role}</p>
          <Button loading={saving} disabled={saving}><Save size={16} />Save profile</Button>
        </form>
      </Card>
      <Card>
        <h2 className="mb-3 text-xl font-black">Rating History</h2>
        {ratings.length === 0 ? <p>No ratings yet.</p> : ratings.map((r) => <p key={r.id} className="border-t border-[#e6dcc3] py-2 text-sm">{r.book.title}: <b>{r.rating}/10</b></p>)}
      </Card>
      <Card className="lg:col-span-2">
        <h2 className="mb-3 text-xl font-black">Borrowing History</h2>
        {history.length === 0 ? <p>No loans recorded yet.</p> : history.map((h) => (
          <p key={h.id} className="flex flex-wrap items-center justify-between gap-3 border-t border-[#e6dcc3] py-2 text-sm">
            <span>{h.book.title} · {new Date(h.borrowed_at).toLocaleDateString()} · {h.status}</span>
            {h.status === "active" && <Button variant="secondary" onClick={() => returnBook(h.id)}><RotateCcw size={16} />Return</Button>}
          </p>
        ))}
      </Card>
    </div>
  );
}

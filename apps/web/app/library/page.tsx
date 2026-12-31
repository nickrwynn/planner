"use client";

import Link from "next/link";

export default function LibraryPage() {
  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div>
        <h1 style={{ margin: 0 }}>Library</h1>
        <p className="pageIntro">Resources, notebooks, notes, and search.</p>
      </div>
      <div className="card" data-testid="content-state" style={{ display: "grid", gap: 10 }}>
        <Link href="/resources">Resources</Link>
        <Link href="/notebooks">Notebooks</Link>
        <Link href="/notes">Notes</Link>
        <Link href="/search">Search</Link>
      </div>
    </div>
  );
}

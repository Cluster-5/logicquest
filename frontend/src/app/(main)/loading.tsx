export default function Loading() {
  return (
    <main className="mx-auto max-w-5xl space-y-6 p-4 md:p-8" aria-busy="true">
      <p className="sr-only">Loading…</p>

      {/* Grey placeholder shapes, roughly where the content will be */}
      <div className="h-10 w-48 animate-pulse rounded-lg bg-ink/10" />
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="h-32 animate-pulse rounded-card border-2 border-ink/10 bg-paper/60" />
        <div className="h-32 animate-pulse rounded-card border-2 border-ink/10 bg-paper/60" />
        <div className="h-32 animate-pulse rounded-card border-2 border-ink/10 bg-paper/60" />
      </div>
      <div className="h-64 animate-pulse rounded-card border-2 border-ink/10 bg-paper/60" />
    </main>
  );
}
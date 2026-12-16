import { Award, Lock } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { mockAchievements } from "@/data/mock-game";

// "2026-12-07" → "7 Dec 2026"
function formatDate(iso: string) {
  return new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export default  function BadgesPage() {
  // await new Promise((resolve) => setTimeout(resolve, 2000));
 // throw new Error("Test error"); // TEST ONLY
  const earned = mockAchievements.filter((a) => a.earnedOn);
  const locked = mockAchievements.filter((a) => !a.earnedOn);

  return (
    <main className="mx-auto max-w-5xl space-y-8 p-4 md:p-8">
      <div>
        <h1 className="text-3xl font-bold md:text-4xl">Badges</h1>
        <p className="mt-1">Earn badges by solving challenges and building good habits.</p>
      </div>

      {/* Summary */}
      <Card>
        <p className="font-bold">
          {earned.length} of {mockAchievements.length} earned
        </p>
        <ProgressBar value={earned.length} max={mockAchievements.length} className="mt-3" />
      </Card>

      {/* Earned */}
      <section>
        <h2 className="mb-3 text-xl font-bold">Earned</h2>
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {earned.map((a) => (
            <li key={a.id}>
              <Card tone="hot" className="flex h-full items-start gap-3">
                <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl border-2 border-ink bg-sun">
                  <Award className="h-7 w-7" aria-hidden="true" />
                </span>
                <div>
                  <p className="text-lg font-bold">{a.name}</p>
                  <p className="text-sm">{a.description}</p>
                  {a.earnedOn && (
                    <p className="mt-2 text-xs font-bold uppercase tracking-wide">
                      Earned {formatDate(a.earnedOn)}
                    </p>
                  )}
                </div>
              </Card>
            </li>
          ))}
        </ul>
      </section>

      {/* Locked */}
      <section>
        <h2 className="mb-3 text-xl font-bold">Locked</h2>
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {locked.map((a) => (
            <li key={a.id}>
              <Card className="flex h-full items-start gap-3 bg-cream">
                <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl border-2 border-ink bg-paper">
                  <Lock className="h-6 w-6" aria-hidden="true" />
                </span>
                <div>
                  <p className="text-lg font-bold">{a.name}</p>
                  <p className="text-sm">
                    <span className="font-bold">How to earn:</span> {a.description}
                  </p>
                </div>
              </Card>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
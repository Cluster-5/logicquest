import Link from "next/link";
import { Award, Flame, Star, Trophy } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { buttonClasses } from "@/components/ui/Button";
import { getLevelInfo, XP_PER_LEVEL } from "@/lib/levels";
import { mockAchievements, mockUser, mockWorlds } from "@/data/mock-game";

export default function MePage() {
  // await new Promise((resolve) => setTimeout(resolve, 2000));
  const user = mockUser;

  // Every question on every level, in one flat list
  const allNodes = mockWorlds.flatMap((w) => w.levels).flatMap((l) => l.nodes);
  const solved = allNodes.filter((n) => n.status === "done");
  const totalStars = solved.reduce((sum, n) => sum + n.stars, 0);
  const maxStars = solved.length * 3;

  const earned = mockAchievements.filter((a) => a.earnedOn);
  const recentBadges = [...earned]
    .sort((a, b) => (b.earnedOn ?? "").localeCompare(a.earnedOn ?? ""))
    .slice(0, 3);

  const { level, xpIntoLevel, xpToNext } = getLevelInfo(user.xp);

  const stats = [
    { label: "Solved", value: `${solved.length}`, icon: Trophy },
    { label: "Stars", value: `${totalStars} / ${maxStars}`, icon: Star },
    { label: "Streak", value: `${user.streakDays} days`, icon: Flame },
    { label: "Badges", value: `${earned.length}`, icon: Award },
  ];

  return (
    <main className="mx-auto max-w-5xl space-y-6 p-4 md:p-8">
      {/* Profile */}
      <Card className="flex flex-col gap-5 sm:flex-row sm:items-center">
        <span
          aria-hidden="true"
          className="flex h-20 w-20 shrink-0 items-center justify-center rounded-full border-2 border-ink bg-brand text-4xl font-bold text-paper shadow-hard"
        >
          {user.name.charAt(0).toUpperCase()}
        </span>
        <div className="flex-1">
          <h1 className="text-3xl font-bold">{user.name}</h1>
          <p className="font-medium">
            Level {level} · {user.xp.toLocaleString()} XP
          </p>
          <ProgressBar value={xpIntoLevel} max={XP_PER_LEVEL} className="mt-3" />
          <p className="mt-1 text-sm">
            {xpToNext} XP to Level {level + 1}
          </p>
        </div>
      </Card>

      {/* Stats */}
      <ul className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {stats.map((s) => {
          const Icon = s.icon;
          return (
            <li key={s.label}>
              <Card className="h-full p-4">
                <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide">
                  <Icon className="h-4 w-4" aria-hidden="true" />
                  {s.label}
                </p>
                <p className="mt-1 text-2xl font-bold">{s.value}</p>
              </Card>
            </li>
          );
        })}
      </ul>

      <div className="grid gap-6 lg:grid-cols-2 lg:items-start">
        {/* World progress */}
        <Card>
          <h2 className="text-xl font-bold">World progress</h2>
          <ul className="mt-4 space-y-4">
            {mockWorlds.flatMap((w) =>
              w.levels.map((l) => {
                const done = l.nodes.filter((n) => n.status === "done").length;
                return (
                  <li key={l.id}>
                    <div className="flex justify-between text-sm font-bold">
                      <span>
                        World {w.number} · {w.title} · Level {l.number}
                      </span>
                      <span>
                        {done} / {l.nodes.length}
                      </span>
                    </div>
                    <ProgressBar value={done} max={l.nodes.length} className="mt-2" />
                  </li>
                );
              })
            )}
          </ul>
        </Card>

        {/* Recent badges */}
        <Card>
          <h2 className="text-xl font-bold">Recent badges</h2>
          <ul className="mt-4 space-y-3">
            {recentBadges.map((a) => (
              <li key={a.id} className="flex items-center gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border-2 border-ink bg-hot">
                  <Award className="h-5 w-5" aria-hidden="true" />
                </span>
                <div>
                  <p className="font-bold">{a.name}</p>
                  <p className="text-sm">{a.description}</p>
                </div>
              </li>
            ))}
          </ul>
          <Link href="/badges" className={buttonClasses("white", "mt-5 w-full")}>
            See all badges →
          </Link>
        </Card>
      </div>
    </main>
  );
}
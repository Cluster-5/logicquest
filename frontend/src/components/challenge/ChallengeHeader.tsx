import Link from "next/link";
import { Badge } from "@/components/ui/Badge";
import { buttonClasses } from "@/components/ui/Button";
import type { User } from "@/types/game";

interface ChallengeHeaderProps {
  breadcrumb: string;
  user: User;
  back: { href: string; label: string };
}

export function ChallengeHeader({ breadcrumb, user, back }: ChallengeHeaderProps) {
  return (
    <header className="sticky top-0 z-20 h-16 border-b-2 border-ink bg-paper">
      <div className="flex h-full items-center justify-between gap-2 px-3 md:px-8">
        <div className="flex items-center gap-3">
          <Link href={back.href} className={buttonClasses("white", "px-3 py-1.5 text-sm")}>
            ← {back.label}
          </Link>
          <span className="hidden font-bold tracking-tight sm:inline">LOGICQUEST</span>
        </div>

        <p className="hidden text-sm font-medium md:block">{breadcrumb}</p>

        <div className="flex shrink-0 gap-1.5 md:gap-2">
          <Badge tone="sun" className="md:text-sm">
            ★ {user.xp.toLocaleString()}
          </Badge>
          <Badge className="md:text-sm">{user.streakDays} days</Badge>
        </div>
      </div>
    </header>
  );
}
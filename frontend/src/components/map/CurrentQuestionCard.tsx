import Link from "next/link";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { buttonClasses } from "@/components/ui/Button";
import type { MapNode } from "@/types/game";

interface CurrentQuestionCardProps {
  node: MapNode;
  total: number;
  from?: string;
}

export function CurrentQuestionCard({ node, total, from }: CurrentQuestionCardProps) {
  return (
    <Card>
      <div className="flex gap-2">
        <Badge tone="sun">+{node.xpReward} XP</Badge>
        <Badge tone="soft">
          Question {node.order} of {total}
        </Badge>
      </div>
      <p className="mt-4 text-xs font-bold uppercase tracking-wide">Up next</p>
      <h2 className="text-2xl font-bold">{node.title}</h2>
      <Link
        href={from ? `/challenge/${node.challengeId}?from=${from}` : `/challenge/${node.challengeId}`}
        className={buttonClasses("pink", "mt-4 w-full")}
      >
        Start challenge →
      </Link>
    </Card>
  );
}
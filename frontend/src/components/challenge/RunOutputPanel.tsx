import { Badge } from "@/components/ui/Badge";
import type { RunResult } from "@/types/challenge";

interface RunOutputPanelProps {
  result: RunResult | null;
  isRunning: boolean;
}

export function RunOutputPanel({ result, isRunning }: RunOutputPanelProps) {
  return (
    <div className="rounded-card border-2 border-ink bg-paper p-4 shadow-hard" aria-live="polite">
      <div className="flex items-center justify-between gap-2">
        <p className="text-xs font-bold uppercase tracking-wide">Output</p>
        {result?.isSample && <Badge tone="soft">Sample output</Badge>}
      </div>

      {isRunning ? (
        <p className="mt-2 font-mono text-sm">Running…</p>
      ) : !result ? (
        <p className="mt-2 text-sm">Press Run to try your code with the input above.</p>
      ) : (
        <div className="mt-2 space-y-2">
          {result.stdout && (
            <pre className="whitespace-pre-wrap rounded-lg bg-editor p-3 font-mono text-sm text-paper">
              {result.stdout}
            </pre>
          )}
          {result.stderr && (
            <pre className="whitespace-pre-wrap rounded-lg bg-danger/15 p-3 font-mono text-sm text-danger">
              {result.stderr}
            </pre>
          )}
          {!result.stdout && !result.stderr && (
            <p className="text-sm">Your code ran but printed nothing.</p>
          )}
        </div>
      )}
    </div>
  );
}
"use client";

import { useState } from "react";
import { EditorPanel } from "./EditorPanel";
import { RunOutputPanel } from "./RunOutputPanel";
import { TestResultsPanel } from "./TestResultsPanel";
import { HintPanel } from "./HintPanel";
import { mockPassingResult, mockRun, mockSubmissionResult } from "@/data/mock-challenges";
import type { Challenge, RunResult, SubmissionResult } from "@/types/challenge";

interface ChallengeWorkspaceProps {
  challenge: Challenge;
}

// Pretend network delay, until real API calls replace the mocks
const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

export function ChallengeWorkspace({ challenge }: ChallengeWorkspaceProps) {
  const [result, setResult] = useState<SubmissionResult | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [runResult, setRunResult] = useState<RunResult | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [hintsUsed, setHintsUsed] = useState(0);

  function handleNextHint() {
    setHintsUsed((n) => Math.min(n + 1, challenge.hints.length));
  }

  async function handleRun(code: string, input: string) {
    setIsRunning(true);
    await wait(500);
    // TEMPORARY: stands in for the Python Execution Engine
    setRunResult(mockRun(code, input));
    setIsRunning(false);
  }

  async function handleSubmit(code: string) {
    setIsSubmitting(true);
    setResult(null);
    await wait(800);
    // TEMPORARY: stands in for the Python Execution Engine
    const looksFixed = code.includes("original");
    setResult(looksFixed ? mockPassingResult : mockSubmissionResult);
    setIsSubmitting(false);
  }

  return (
    <div className="space-y-6">
      <EditorPanel
        starterCode={challenge.starterCode}
        defaultInput={challenge.examples[0]?.input ?? ""}
        onRun={handleRun}
        onSubmit={handleSubmit}
        isRunning={isRunning}
        isSubmitting={isSubmitting}
      />
      <RunOutputPanel result={runResult} isRunning={isRunning} />
      <div className="grid gap-6 md:grid-cols-2">
        <TestResultsPanel result={result} hintsUsed={hintsUsed} />
        <HintPanel
          hints={challenge.hints}
          hintsUsed={hintsUsed}
          costPercent={challenge.hintCostPercent}
          onNextHint={handleNextHint}
        />
      </div>
    </div>
  );
}
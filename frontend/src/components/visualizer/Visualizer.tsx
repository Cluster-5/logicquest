"use client";

import { useState } from "react";
import { CodePanel } from "./CodePanel";
import { StepExplanation } from "./StepExplanation";
import { VariablesPanel } from "./VariablesPanel";
import { CheckAndOutput } from "./CheckAndOutput";
import { StepControls } from "./StepControls";
import type { ExecutionTrace } from "@/types/trace";

interface VisualizerProps {
  trace: ExecutionTrace;
}

export function Visualizer({ trace }: VisualizerProps) {
  const [stepIndex, setStepIndex] = useState(0);
  const lastIndex = trace.steps.length - 1;
  const step = trace.steps[stepIndex];
  const previous = stepIndex > 0 ? trace.steps[stepIndex - 1].variables : undefined;
  
  function goTo(index: number) {
    setStepIndex(Math.min(lastIndex, Math.max(0, index)));
  }

      return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2 lg:items-start">
        <CodePanel code={trace.code} currentLine={step.line} />

        <div className="space-y-6">
          <StepExplanation
            stepNumber={stepIndex + 1}
            total={trace.steps.length}
            message={step.message}
          />
          <VariablesPanel
            variables={step.variables}
            previous={previous}
            changed={step.changed}
          />
          <CheckAndOutput
            check={step.check}
            output={step.output}
            expectedOutput={trace.expectedOutput}
            isFinished={stepIndex === lastIndex}
          />
        </div>
      </div>

      <StepControls current={stepIndex} total={trace.steps.length} onChange={goTo} />
    </div>
  );
}
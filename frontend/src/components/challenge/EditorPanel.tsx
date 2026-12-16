"use client";

import { useState } from "react";
import { Play } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { CodeEditor } from "./CodeEditor";

interface EditorPanelProps {
  starterCode: string;
  defaultInput?: string;
  onRun: (code: string, input: string) => void;
  onSubmit: (code: string) => void;
  isRunning?: boolean;
  isSubmitting?: boolean;
}

export function EditorPanel({
  starterCode,
  defaultInput = "",
  onRun,
  onSubmit,
  isRunning = false,
  isSubmitting = false,
}: EditorPanelProps) {
  const [code, setCode] = useState(starterCode);
  const [input, setInput] = useState(defaultInput);
  const isBusy = isRunning || isSubmitting;

  return (
    <div className="overflow-hidden rounded-card border-2 border-ink bg-paper shadow-hard">
      {/* Top bar */}
      <div className="flex items-center justify-between gap-2 border-b-2 border-ink px-4 py-2">
        <span className="font-mono text-sm font-bold">solution.py</span>
        <div className="flex gap-2">
          <Button
            variant="white"
            className="px-4 py-2 text-sm"
            onClick={() => onRun(code, input)}
            disabled={isBusy}
          >
            <Play className="h-4 w-4 fill-ink" aria-hidden="true" />
            {isRunning ? "Running…" : "Run"}
          </Button>
          <Button
            variant="pink"
            className="px-4 py-2 text-sm"
            onClick={() => onSubmit(code)}
            disabled={isBusy}
          >
            {isSubmitting ? "Checking…" : "Submit"}
          </Button>
        </div>
      </div>

      {/* Editor */}
      <div className="bg-editor">
        <CodeEditor value={code} onChange={setCode} />
      </div>

      {/* Input box */}
      <label className="flex items-center gap-3 border-t-2 border-ink px-4 py-3">
        <span className="text-xs font-bold uppercase tracking-wide">Input</span>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          className="w-full rounded-lg border-2 border-ink bg-cream px-3 py-2 font-mono text-sm outline-none focus:ring-2 focus:ring-brand"
        />
      </label>
    </div>
  );
}
"use client";

import Link from "next/link";
import { useEffect } from "react";
import { Card } from "@/components/ui/Card";
import { Button, buttonClasses } from "@/components/ui/Button";
import { RobotIcon } from "@/components/ui/RobotIcon";

interface ErrorPageProps {
  error: Error & { digest?: string };
  reset: () => void;
}

export default function ErrorPage({ error, reset }: ErrorPageProps) {
  useEffect(() => {
    // Later: send this to an error-tracking service
    console.error(error);
  }, [error]);

  return (
    <main className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-md text-center">
        <span className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl border-2 border-ink bg-hot">
          <RobotIcon className="h-10 w-10" />
        </span>
        <h1 className="mt-4 text-2xl font-bold">Something went wrong</h1>
        <p className="mt-2 text-sm">
          Py tripped over a bug. Try again, and if it keeps happening, come back later.
        </p>
        <div className="mt-6 grid gap-3 sm:grid-cols-2">
          <Button onClick={() => reset()}>Try again</Button>
          <Link href="/" className={buttonClasses("white")}>
            Dashboard
          </Link>
        </div>
      </Card>
    </main>
  );
}
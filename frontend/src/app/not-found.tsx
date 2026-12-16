import Link from "next/link";
import { Card } from "@/components/ui/Card";
import { RobotIcon } from "@/components/ui/RobotIcon";
import { buttonClasses } from "@/components/ui/Button";
import { BackButton } from "@/components/ui/BackButton";

export default function NotFound() {
  return (
    <main className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-md text-center">
        <span className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl border-2 border-ink bg-brand text-paper">
          <RobotIcon className="h-10 w-10" />
        </span>
        <p className="mt-4 text-6xl font-bold">404</p>
        <h1 className="mt-2 text-2xl font-bold">Py couldn&apos;t find that page</h1>
        <p className="mt-2 text-sm">
          It may not exist yet, or the link is wrong. Only some challenges have content so far.
        </p>
        <div className="mt-6 grid gap-3 sm:grid-cols-2">
          <Link href="/" className={buttonClasses("primary")}>
            Dashboard
          </Link>
          <BackButton fallbackHref="/map" />
        </div>
      </Card>
    </main>
  );
}
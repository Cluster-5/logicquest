"use client";

import type { ReactNode } from "react";
import { useRouter } from "next/navigation";
import { Button } from "./Button";

interface BackButtonProps {
  fallbackHref?: string;   // where to go if there is no previous page
  className?: string;
  children?: ReactNode;
}

export function BackButton({
  fallbackHref = "/",
  className,
  children = "← Go back",
}: BackButtonProps) {
  const router = useRouter();

  function handleClick() {
    // More than 1 entry = this tab has a previous page to return to
    if (window.history.length > 1) {
      router.back();
    } else {
      router.push(fallbackHref);
    }
  }

  return (
    <Button variant="white" className={className} onClick={handleClick}>
      {children}
    </Button>
  );
}
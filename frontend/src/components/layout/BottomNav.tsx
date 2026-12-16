"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { House, Map as MapIcon, Code, Award, User } from "lucide-react";
import { cn } from "@/lib/cn";

const navItems = [
  { href: "/", label: "Home", icon: House },
  { href: "/map", label: "Map", icon: MapIcon },
  { href: "/practice", label: "Practice", icon: Code },
  { href: "/badges", label: "Badges", icon: Award },
  { href: "/me", label: "Me", icon: User },
];

export function BottomNav() {
  const pathname = usePathname(); // the current URL, e.g. "/map"

  return (
    <nav
      className={cn(
        // phone: bar fixed to the bottom
        "fixed inset-x-0 bottom-0 z-10 border-t-2 border-ink bg-paper",
        // desktop: sidebar on the left, below the TopBar
        "md:inset-x-auto md:left-0 md:top-16 md:w-56 md:border-r-2 md:border-t-0"
      )}
    >
      <ul className="grid grid-cols-5 divide-x-2 divide-ink md:grid-cols-1 md:gap-2 md:divide-x-0 md:p-3">
        {navItems.map((item) => {
          const isActive =
            pathname === item.href || pathname.startsWith(item.href + "/");
          const Icon = item.icon;

          return (
            <li key={item.href}>
              <Link
                href={item.href}
                aria-current={isActive ? "page" : undefined}
                className={cn(
                  // phone: icon above label
                  "flex flex-col items-center gap-1 py-3 text-xs font-bold uppercase tracking-wide transition",
                  // desktop: icon beside label, rounded button
                  "md:flex-row md:gap-3 md:rounded-xl md:border-2 md:border-transparent md:px-4 md:text-sm",
                  isActive ? "bg-sun md:border-ink md:shadow-hard-sm" : "hover:bg-cream"
                )}
              >
                <Icon className="h-5 w-5" aria-hidden="true" />
                {item.label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
import { Skeleton, SkeletonPage, SkeletonText } from "@/components/ui/Skeleton";

export default function MeLoading() {
  return (
    <SkeletonPage>
      <div className="flex flex-col gap-5 rounded-card border-2 border-ink/10 bg-paper/60 p-5 sm:flex-row sm:items-center">
        <Skeleton className="h-20 w-20 shrink-0 rounded-full" />
        <div className="flex-1 space-y-3">
          <SkeletonText className="h-8 w-40" />
          <SkeletonText className="h-4 w-32" />
          <SkeletonText className="h-4 w-full" />
        </div>
      </div>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {Array.from({ length: 4 }, (_, i) => (
          <Skeleton key={i} className="h-24 rounded-card" />
        ))}
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Skeleton className="h-40 rounded-card" />
        <Skeleton className="h-64 rounded-card" />
      </div>
    </SkeletonPage>
  );
}
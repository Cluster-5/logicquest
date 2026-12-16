import { Skeleton, SkeletonPage, SkeletonText } from "@/components/ui/Skeleton";

export default function PracticeLoading() {
  return (
    <SkeletonPage>
      <div className="space-y-2">
        <SkeletonText className="h-10 w-48" />
        <SkeletonText className="h-4 w-72" />
      </div>
      <div className="flex flex-wrap gap-2">
        <Skeleton className="h-9 w-16 rounded-full" />
        <Skeleton className="h-9 w-24 rounded-full" />
        <Skeleton className="h-9 w-32 rounded-full" />
        <Skeleton className="h-9 w-24 rounded-full" />
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 6 }, (_, i) => (
          <Skeleton key={i} className="h-36 rounded-card" />
        ))}
      </div>
    </SkeletonPage>
  );
}
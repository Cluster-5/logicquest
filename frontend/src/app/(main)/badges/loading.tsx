import { Skeleton, SkeletonPage, SkeletonText } from "@/components/ui/Skeleton";

export default function BadgesLoading() {
  return (
    <SkeletonPage className="space-y-8">
      <div className="space-y-2">
        <SkeletonText className="h-10 w-40" />
        <SkeletonText className="h-4 w-80" />
      </div>
      <Skeleton className="h-24 rounded-card" />
      <div className="space-y-3">
        <SkeletonText className="h-6 w-24" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 3 }, (_, i) => (
            <Skeleton key={i} className="h-32 rounded-card" />
          ))}
        </div>
      </div>
      <div className="space-y-3">
        <SkeletonText className="h-6 w-24" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 3 }, (_, i) => (
            <Skeleton key={i} className="h-32 rounded-card" />
          ))}
        </div>
      </div>
    </SkeletonPage>
  );
}
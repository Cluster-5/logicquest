import { Skeleton, SkeletonPage, SkeletonText } from "@/components/ui/Skeleton";

export default function DashboardLoading() {
  return (
    <SkeletonPage>
      <div className="space-y-2">
        <SkeletonText className="h-4 w-32" />
        <SkeletonText className="h-10 w-56" />
      </div>
      <div className="grid gap-4 sm:grid-cols-3">
        <Skeleton className="h-36 rounded-card" />
        <Skeleton className="h-36 rounded-card" />
        <Skeleton className="h-36 rounded-card" />
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Skeleton className="h-52 rounded-card" />
        <div className="space-y-4">
          <Skeleton className="h-32 rounded-card" />
          <Skeleton className="h-12 rounded-xl" />
        </div>
      </div>
    </SkeletonPage>
  );
}
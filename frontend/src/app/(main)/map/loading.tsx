import { Skeleton, SkeletonPage } from "@/components/ui/Skeleton";

// Sideways shifts that imitate the zig-zag path
const shifts = ["translate-x-0", "translate-x-16", "translate-x-20", "translate-x-6", "-translate-x-12", "-translate-x-16"];

export default function MapLoading() {
  return (
    <SkeletonPage className="grid gap-8 space-y-0 lg:grid-cols-[360px_1fr] lg:items-start">
      <div className="space-y-6">
        <Skeleton className="h-32 rounded-card" />
        <Skeleton className="hidden h-52 rounded-card lg:block" />
      </div>
      <div className="flex flex-col items-center gap-10 py-6">
        {shifts.map((shift, i) => (
          <Skeleton key={i} className={`h-16 w-16 rounded-full ${shift}`} />
        ))}
      </div>
    </SkeletonPage>
  );
}
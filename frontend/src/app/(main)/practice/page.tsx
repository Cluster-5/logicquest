import { PracticeList } from "@/components/practice/PracticeList";
import { mockPracticeList } from "@/data/mock-challenges";

export default function PracticePage() {
  //await new Promise((resolve) => setTimeout(resolve, 2000));
  return (
    <main className="mx-auto max-w-5xl space-y-6 p-4 md:p-8">
      <div>
        <h1 className="text-3xl font-bold md:text-4xl">Practice</h1>
        <p className="mt-1">Pick any challenge to practise, in any order.</p>
      </div>
      <PracticeList challenges={mockPracticeList} />
    </main>
  );
}
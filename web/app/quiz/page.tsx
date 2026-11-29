import type { Metadata } from "next";
import { getQuizData } from "@/lib/data";
import { QuizClient } from "@/components/QuizClient";

export const metadata: Metadata = {
  title: "Empirical Beliefs Stress-Test Quiz",
  description:
    "Take a stand on 14 contested economic claims, get an empirical score (0-100), discover your economic archetype and aesthetic, and inspect the live econometric receipts.",
};

export default function QuizPage() {
  const data = getQuizData();

  return (
    <div className="space-y-4">
      <QuizClient data={data} />
    </div>
  );
}

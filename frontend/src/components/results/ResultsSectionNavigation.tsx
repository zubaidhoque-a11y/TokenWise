"use client";

import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";

interface ResultsSectionNavigationProps {
  activeSection: string;
  onSectionChange: (section: string) => void;
}

export function ResultsSectionNavigation({
  activeSection,
  onSectionChange,
}: ResultsSectionNavigationProps) {
  const sections = [
    { id: "overview", label: "Overview" },
    { id: "comparison", label: "Workload Comparison" },
    { id: "alternatives", label: "Model Alternatives" },
    { id: "breakdown", label: "Optimization Breakdown" },
    { id: "explanations", label: "Explanations" },
  ];

  const descriptions: Record<string, string> = {
    overview: "Current vs optimized cost, monthly and annual savings.",
    comparison: "Per-workload cost comparison with expandable row details.",
    alternatives: "Quality-compatible alternative models per workload.",
    breakdown: "How each optimization strategy contributes to your savings.",
    explanations: "Plain-English explanations of your optimization results.",
  };

  return (
    <Tabs value={activeSection} onValueChange={onSectionChange} className="w-full">
      <TabsList className="grid w-full grid-cols-5">
        {sections.map((section) => (
          <TabsTrigger
            key={section.id}
            value={section.id}
            className="flex flex-col items-center gap-1 px-2 py-3 text-sm"
          >
            {section.label}
          </TabsTrigger>
        ))}
      </TabsList>
      {sections.map((section) => (
        <TabsContent key={section.id} value={section.id} className="mt-6">
          <div className="text-muted-foreground text-sm">
            {descriptions[section.id]}
          </div>
        </TabsContent>
      ))}
    </Tabs>
  );
}

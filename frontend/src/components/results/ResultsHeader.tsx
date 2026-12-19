"use client";

import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";

export function ResultsHeader() {
  return (
    <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6 mb-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Optimization Results</h1>
        <p className="mt-2 text-muted-foreground">
          Your workload has been analyzed. Review the cost breakdown and optimization
          recommendations below.
        </p>
      </div>
      <Button asChild variant="outline">
        <Link to="/analyze">
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back to Workload Configuration
        </Link>
      </Button>
    </div>
  );
}

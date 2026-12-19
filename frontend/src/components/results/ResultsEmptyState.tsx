"use client";

import { Link } from "react-router-dom";
import { AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
} from "@/components/ui/card";
import { Alert, AlertDescription } from "@/components/ui/alert";

export function ResultsEmptyState() {
  return (
    <Card className="max-w-2xl mx-auto py-12">
      <CardContent className="text-center py-12">
        <Alert variant="destructive" className="flex flex-col items-center justify-center text-center">
          <AlertTriangle className="mx-auto mb-4 h-6 w-6" />
          <AlertDescription>
            <h3 className="font-semibold mb-2">No Results Available</h3>
            <p className="mb-4">
              No optimization results have been generated yet. Submit your workload details
              to view optimization results.
            </p>
          </AlertDescription>
        </Alert>
        <Button asChild className="mt-4">
          <Link to="/analyze">Return to Workload Configuration</Link>
        </Button>
      </CardContent>
    </Card>
  );
}

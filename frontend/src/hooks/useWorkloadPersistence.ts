// Form persistence hook
import { useState, useEffect, useCallback } from "react";
import type { WorkloadItem, StoredWorkloadData } from "@/types/workload";
import { defaultWorkloadItem } from "@/schemas/workload";

const STORAGE_KEY = "tokenwise_workload";
const STORAGE_VERSION = 1;

const initialWorkloads: WorkloadItem[] = [
  { ...defaultWorkloadItem, model_id: "gpt-4o" },
];

export function useWorkloadPersistence() {
  const [workloads, setWorkloads] = useState<WorkloadItem[]>(initialWorkloads);
  const [isLoaded, setIsLoaded] = useState(false);

  // Load from localStorage on mount
  useEffect(() => {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        const parsed: StoredWorkloadData = JSON.parse(stored);
        if (parsed.version === STORAGE_VERSION && Array.isArray(parsed.workloads)) {
          // Validate loaded data has required fields
          const validWorkloads = parsed.workloads.filter(
            (w) =>
              w.provider_id &&
              w.model_id &&
              typeof w.monthly_requests === "number" &&
              typeof w.average_input_tokens === "number" &&
              typeof w.average_output_tokens === "number" &&
              w.task_type &&
              w.quality_requirement &&
              typeof w.repeated_prefix_share === "number" &&
              typeof w.batch_eligible_share === "number"
          );
          if (validWorkloads.length > 0) {
            setWorkloads(validWorkloads);
          }
        }
      }
    } catch (error) {
      console.warn("Failed to load workload from localStorage:", error);
    } finally {
      setIsLoaded(true);
    }
  }, []);

  // Save to localStorage whenever workloads change
  useEffect(() => {
    if (isLoaded) {
      try {
        const data: StoredWorkloadData = {
          version: STORAGE_VERSION,
          workloads,
          updated_at: new Date().toISOString(),
        };
        localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
      } catch (error) {
        console.warn("Failed to save workload to localStorage:", error);
      }
    }
  }, [workloads, isLoaded]);

  const addWorkload = useCallback(() => {
    setWorkloads((prev) => [...prev, { ...defaultWorkloadItem }]);
  }, []);

  const removeWorkload = useCallback((index: number) => {
    setWorkloads((prev) => prev.filter((_, i) => i !== index));
  }, []);

  const duplicateWorkload = useCallback((index: number) => {
    setWorkloads((prev) => {
      const duplicated = { ...prev[index] };
      const newWorkloads = [...prev];
      newWorkloads.splice(index + 1, 0, duplicated);
      return newWorkloads;
    });
  }, []);

  const updateWorkload = useCallback((index: number, updates: Partial<WorkloadItem>) => {
    setWorkloads((prev) => {
      const newWorkloads = [...prev];
      newWorkloads[index] = { ...newWorkloads[index], ...updates };
      return newWorkloads;
    });
  }, []);

  const clearAllWorkloads = useCallback(() => {
    setWorkloads([]);
  }, []);

  const clearStorage = useCallback(() => {
    localStorage.removeItem(STORAGE_KEY);
    setWorkloads(initialWorkloads);
  }, []);

  return {
    workloads,
    setWorkloads,
    isLoaded,
    addWorkload,
    removeWorkload,
    duplicateWorkload,
    updateWorkload,
    clearAllWorkloads,
    clearStorage,
  };
}

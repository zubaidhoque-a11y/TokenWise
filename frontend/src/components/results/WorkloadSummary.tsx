"use client";

import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import type { WorkloadItem } from "@/types/workload";

const providerLabels: Record<string, string> = {
  openai: "OpenAI",
  anthropic: "Anthropic",
  google: "Google Gemini",
  mistral: "Mistral AI",
  deepseek: "DeepSeek",
  groq: "Groq (Llama)",
};

const taskTypeLabels: Record<string, string> = {
  chat: "Chat",
  classification: "Classification / Extraction",
  summarization: "Summarisation",
  code_generation: "Code Generation",
  rag_qa: "RAG / Q&A",
  agentic: "Agentic / Multi-step",
};

interface WorkloadSummaryProps {
  workloads: WorkloadItem[];
}

export function WorkloadSummary({ workloads }: WorkloadSummaryProps) {
  return (
    <div className="space-y-2">
      <div className="overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Provider</TableHead>
              <TableHead>Model</TableHead>
              <TableHead className="text-center">Task Type</TableHead>
              <TableHead className="text-right">Monthly Requests</TableHead>
              <TableHead className="text-right">Avg Input Tokens</TableHead>
              <TableHead className="text-right">Avg Output Tokens</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {workloads.map((wl, index) => (
              <TableRow key={index}>
                <TableCell className="font-medium">{providerLabels[wl.provider_id] || wl.provider_id}</TableCell>
                <TableCell className="font-mono text-sm">{wl.model_id}</TableCell>
                <TableCell className="text-center text-sm text-muted-foreground">
                  {taskTypeLabels[wl.task_type] || wl.task_type}
                </TableCell>
                <TableCell className="text-right text-sm">{wl.monthly_requests.toLocaleString()}</TableCell>
                <TableCell className="text-right text-sm">{wl.average_input_tokens.toLocaleString()}</TableCell>
                <TableCell className="text-right text-sm">{wl.average_output_tokens.toLocaleString()}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}

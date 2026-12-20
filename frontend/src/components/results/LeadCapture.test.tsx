import { describe, it, expect, vi, beforeEach, afterEach } from "vitest"
import { render, screen, fireEvent, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { LeadCapture } from "./LeadCapture"

// Mock the API service
vi.mock("@/services/api", () => ({
  saveReport: vi.fn(),
  submitLead: vi.fn(),
  formatCurrency: (amount: number) => `$${amount.toFixed(2)}`,
}))

import { saveReport, submitLead } from "@/services/api"

const mockWorkloads = [
  {
    provider_id: "openai" as const,
    model_id: "gpt-4o",
    monthly_requests: 10000,
    average_input_tokens: 1000,
    average_output_tokens: 500,
    task_type: "chat" as const,
    quality_requirement: "good_enough" as const,
    repeated_prefix_share: 50,
    batch_eligible_share: 30,
  },
]

const mockResults = {
  current_monthly_total: 100.0,
  recommended_monthly_total: 80.0,
  monthly_savings: 20.0,
  annual_savings: 240.0,
  workload_results: [],
  assumptions: [],
  pricing_sources: [],
}

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(saveReport).mockResolvedValue({ id: "report-123" } as any)
  vi.mocked(submitLead).mockResolvedValue({ id: "lead-456" } as any)
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe("LeadCapture", () => {
  it("renders the initial idle state with savings info", () => {
    render(<LeadCapture results={mockResults} workloads={mockWorkloads} />)

    expect(screen.getByRole("button", { name: /save report/i })).toBeInTheDocument()
    expect(screen.getByText(/\$20.00\/month/)).toBeInTheDocument()
    expect(screen.queryByText(/report saved successfully/i)).not.toBeInTheDocument()
  })

  it("calls saveReport and shows success state when Save Report is clicked", async () => {
    render(<LeadCapture results={mockResults} workloads={mockWorkloads} />)

    await userEvent.click(screen.getByRole("button", { name: /save report/i }))

    await waitFor(() => {
      expect(saveReport).toHaveBeenCalledTimes(1)
    })

    await waitFor(() => {
      expect(screen.getByText(/report saved successfully/i)).toBeInTheDocument()
    })
  })

  it("shows email validation error for invalid email", async () => {
    render(<LeadCapture results={mockResults} workloads={mockWorkloads} />)

    // Save report first to reach the saved state
    await userEvent.click(screen.getByRole("button", { name: /save report/i }))
    await waitFor(() => {
      expect(screen.getByText(/report saved successfully/i)).toBeInTheDocument()
    })

    // Enter invalid email and trigger validation
    const emailInput = screen.getByLabelText(/email address/i)
    await userEvent.clear(emailInput)
    await userEvent.type(emailInput, "not-an-email")
    fireEvent.blur(emailInput)

    await waitFor(() => {
      expect(screen.getByText(/please enter a valid email address/i)).toBeInTheDocument()
    })

    // Submit button should be disabled; clicking must not call submitLead
    const submitButton = screen.getByRole("button", { name: /email me my report/i })
    expect(submitButton).toBeDisabled()
    await userEvent.click(submitButton)
    expect(submitLead).not.toHaveBeenCalled()
  })

  it("calls submitLead with valid email", async () => {
    render(<LeadCapture results={mockResults} workloads={mockWorkloads} />)

    // Save report first
    await userEvent.click(screen.getByRole("button", { name: /save report/i }))
    await waitFor(() => {
      expect(screen.getByText(/report saved successfully/i)).toBeInTheDocument()
    })

    // Enter valid email and trigger validation
    const emailInput = screen.getByLabelText(/email address/i)
    await userEvent.clear(emailInput)
    await userEvent.type(emailInput, "user@example.com")
    fireEvent.blur(emailInput)

    const submitButton = screen.getByRole("button", { name: /email me my report/i })
    await waitFor(() => {
      expect(submitButton).not.toBeDisabled()
    })

    await userEvent.click(submitButton)

    await waitFor(() => {
      expect(submitLead).toHaveBeenCalledWith({
        email: "user@example.com",
        report_id: "report-123",
      })
    })
  })
})

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest"
import { render, screen, fireEvent, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { PriceDropAlertSignup } from "./PriceDropAlertSignup"

vi.mock("@/services/api", () => ({
  submitPriceDropAlert: vi.fn(),
  formatCurrency: (amount: number) => `$${amount.toFixed(2)}`,
}))

import { submitPriceDropAlert } from "@/services/api"

const mockResultsLowSavings = {
  current_monthly_total: 100.0,
  recommended_monthly_total: 60.0,
  monthly_savings: 40.0,
  annual_savings: 480.0,
  workload_results: [],
  assumptions: [],
  pricing_sources: [],
}

const mockResultsCostEfficient = {
  current_monthly_total: 100.0,
  recommended_monthly_total: 100.0,
  monthly_savings: 0.0,
  annual_savings: 0.0,
  workload_results: [],
  assumptions: [],
  pricing_sources: [],
}

const mockResultsHighSavings = {
  current_monthly_total: 2000.0,
  recommended_monthly_total: 500.0,
  monthly_savings: 1500.0,
  annual_savings: 18000.0,
  workload_results: [],
  assumptions: [],
  pricing_sources: [],
}

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(submitPriceDropAlert).mockResolvedValue({ id: "alert-123" } as any)
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe("PriceDropAlertSignup", () => {
  it("renders the alert signup when monthly savings are under $50", () => {
    render(<PriceDropAlertSignup results={mockResultsLowSavings} />)

    expect(screen.getByText(/price-drop alerts/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/email address/i)).toBeInTheDocument()
    expect(screen.getByRole("button", { name: /notify me of price drops/i })).toBeInTheDocument()
  })

  it("renders the alert signup when already cost-efficient", () => {
    render(<PriceDropAlertSignup results={mockResultsCostEfficient} />)

    expect(screen.getByText(/already cost-efficient/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/email address/i)).toBeInTheDocument()
  })

  it("does not render when monthly savings are $50 or more", () => {
    const { container } = render(<PriceDropAlertSignup results={mockResultsHighSavings} />)

    expect(container.querySelector("h2, h3, h4")).not.toBeInTheDocument()
    expect(screen.queryByText(/price-drop alerts/i)).not.toBeInTheDocument()
  })

  it("shows email validation error for invalid email", async () => {
    render(<PriceDropAlertSignup results={mockResultsLowSavings} />)

    const emailInput = screen.getByLabelText(/email address/i)
    await userEvent.clear(emailInput)
    await userEvent.type(emailInput, "not-an-email")
    fireEvent.blur(emailInput)

    await waitFor(() => {
      expect(screen.getByText(/please enter a valid email address/i)).toBeInTheDocument()
    })

    const submitButton = screen.getByRole("button", { name: /notify me of price drops/i })
    expect(submitButton).toBeDisabled()
    await userEvent.click(submitButton)
    expect(submitPriceDropAlert).not.toHaveBeenCalled()
  })

  it("calls submitPriceDropAlert with valid email", async () => {
    render(<PriceDropAlertSignup results={mockResultsLowSavings} />)

    const emailInput = screen.getByLabelText(/email address/i)
    await userEvent.clear(emailInput)
    await userEvent.type(emailInput, "user@example.com")
    fireEvent.blur(emailInput)

    const submitButton = screen.getByRole("button", { name: /notify me of price drops/i })
    await waitFor(() => {
      expect(submitButton).not.toBeDisabled()
    })

    await userEvent.click(submitButton)

    await waitFor(() => {
      expect(submitPriceDropAlert).toHaveBeenCalledWith({
        email: "user@example.com",
        report_id: null,
        monthly_savings: 40.0,
      })
    })

    await waitFor(() => {
      expect(screen.getByText(/alert signup saved/i)).toBeInTheDocument()
    })
  })

  it("shows readable error from backend validation failure (array detail)", async () => {
    // Simulate handleResponse extracting "msg" from FastAPI validation error array
    vi.mocked(submitPriceDropAlert).mockRejectedValueOnce(
      new Error("Input should be a valid UUID")
    )

    render(<PriceDropAlertSignup results={mockResultsLowSavings} />)

    const emailInput = screen.getByLabelText(/email address/i)
    await userEvent.clear(emailInput)
    await userEvent.type(emailInput, "user@example.com")
    fireEvent.blur(emailInput)

    const submitButton = screen.getByRole("button", { name: /notify me of price drops/i })
    await waitFor(() => {
      expect(submitButton).not.toBeDisabled()
    })

    await userEvent.click(submitButton)

    await waitFor(() => {
      expect(screen.getByText(/input should be a valid uuid/i)).toBeInTheDocument()
    })

    // Confirm [object Object] never appears
    expect(screen.queryByText(/\[object Object\]/i)).not.toBeInTheDocument()
  })

  it("shows readable error from network failure", async () => {
    vi.mocked(submitPriceDropAlert).mockRejectedValueOnce(new TypeError("Failed to fetch"))

    render(<PriceDropAlertSignup results={mockResultsLowSavings} />)

    const emailInput = screen.getByLabelText(/email address/i)
    await userEvent.clear(emailInput)
    await userEvent.type(emailInput, "user@example.com")
    fireEvent.blur(emailInput)

    const submitButton = screen.getByRole("button", { name: /notify me of price drops/i })
    await waitFor(() => {
      expect(submitButton).not.toBeDisabled()
    })

    await userEvent.click(submitButton)

    await waitFor(() => {
      expect(screen.getByText(/failed to fetch/i)).toBeInTheDocument()
    })

    // Confirm [object Object] never appears
    expect(screen.queryByText(/\[object Object\]/i)).not.toBeInTheDocument()
  })
})

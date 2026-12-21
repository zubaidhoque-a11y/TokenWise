import { describe, it, expect, vi, beforeEach, afterEach } from "vitest"
import { render, screen } from "@testing-library/react"
import { MeterlineConsultationOffer } from "./MeterlineConsultationOffer"

vi.mock("@/services/api", () => ({
  formatCurrency: (amount: number) => `$${amount.toFixed(2)}`,
}))

const mockResultsHighSavings = {
  current_monthly_total: 2000.0,
  recommended_monthly_total: 500.0,
  monthly_savings: 1500.0,
  annual_savings: 18000.0,
  workload_results: [],
  assumptions: [],
  pricing_sources: [],
}

const mockResultsLowSavings = {
  current_monthly_total: 100.0,
  recommended_monthly_total: 90.0,
  monthly_savings: 10.0,
  annual_savings: 120.0,
  workload_results: [],
  assumptions: [],
  pricing_sources: [],
}

beforeEach(() => {
  vi.clearAllMocks()
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe("MeterlineConsultationOffer", () => {
  it("renders the consultation offer when monthly savings exceed $1,000", () => {
    render(<MeterlineConsultationOffer results={mockResultsHighSavings} />)

    expect(screen.getByText(/high-savings consultation offer/i)).toBeInTheDocument()
    expect(screen.getByText(/\$1500.00\/month/)).toBeInTheDocument()
    expect(screen.getByText(/\$18000.00\/year/)).toBeInTheDocument()
    expect(screen.getByRole("link", { name: /request meterline consultation/i })).toBeInTheDocument()
  })

  it("shows the consultation URL with environment variable fallback", () => {
    render(<MeterlineConsultationOffer results={mockResultsHighSavings} />)

    const link = screen.getByRole("link", { name: /request meterline consultation/i })
    expect(link).toHaveAttribute("href", expect.stringContaining("tokenwise.example"))
  })

  it("does not render when monthly savings are $1,000 or less", () => {
    const { container } = render(<MeterlineConsultationOffer results={mockResultsLowSavings} />)

    expect(container.querySelector('[class*="border-amber-200"]')).not.toBeInTheDocument()
    expect(
      screen.queryByText(/high-savings consultation offer/i)
    ).not.toBeInTheDocument()
  })
})

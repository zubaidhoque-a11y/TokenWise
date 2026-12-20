import { describe, it, expect, vi, beforeEach, afterEach } from "vitest"
import { render, screen, waitFor } from "@testing-library/react"
import { MemoryRouter, Route, Routes } from "react-router-dom"
import { PublicReportPage } from "./PublicReportPage"
import type { PublicReportResponse } from "@/types/workload"

// Mock the API service
vi.mock("@/services/api", () => ({
  getPublicReport: vi.fn(),
  formatCurrency: (amount: number) =>
    new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
    }).format(amount),
}))

import { getPublicReport } from "@/services/api"

const mockReport = {
  title: "Monthly AI Cost Optimization",
  current_monthly_cost: 500.0,
  optimized_monthly_cost: 400.0,
  monthly_savings: 100.0,
  annual_savings: 1200.0,
  savings_percentage: 20.0,
  optimization_results: {},
  created_at: "2026-01-15T10:30:00Z",
}

beforeEach(() => {
  vi.clearAllMocks()
})

afterEach(() => {
  vi.restoreAllMocks()
})

function renderWithRouter(token: string) {
  return render(
    <MemoryRouter initialEntries={[`/shared/${token}`]}>
      <Routes>
        <Route path="/shared/:token" element={<PublicReportPage />} />
      </Routes>
    </MemoryRouter>
  )
}

describe("PublicReportPage", () => {
  it("renders loading state initially", async () => {
    let resolveReport!: (val: unknown) => void;
    vi.mocked(getPublicReport).mockImplementation(
      () =>
        new Promise<PublicReportResponse>((resolve) => {
          resolveReport = resolve as (val: unknown) => void;
        }),
    );

    renderWithRouter("test-token-123");

    expect(screen.getByText(/loading report/i)).toBeInTheDocument();

    resolveReport(mockReport);
    await waitFor(() => {
      expect(screen.queryByText(/loading report/i)).not.toBeInTheDocument();
    });
  })

  it("renders report data successfully", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    renderWithRouter("test-token-123")

    await waitFor(() => {
      expect(screen.getByText("Monthly AI Cost Optimization")).toBeInTheDocument()
    })

    await waitFor(() => {
      expect(screen.getByText("$500.00")).toBeInTheDocument()
    })

    await waitFor(() => {
      expect(screen.getByText("$400.00")).toBeInTheDocument()
    })

    await waitFor(() => {
      expect(screen.getByText("$100.00")).toBeInTheDocument()
    })

    await waitFor(() => {
      expect(screen.getByText("$1,200.00")).toBeInTheDocument()
    })

    await waitFor(() => {
      expect(screen.getByText(/20%/)).toBeInTheDocument()
    })

    await waitFor(() => {
      expect(screen.getByRole("link", { name: /start new analysis/i })).toHaveAttribute("href", "/analyze")
    })
  })

  it("handles 404 not found state", async () => {
    const error = new Error("404 Not Found")
    vi.mocked(getPublicReport).mockRejectedValue(error)

    renderWithRouter("invalid-token")

    await waitFor(() => {
      expect(screen.getByText(/report not found/i)).toBeInTheDocument()
    })

    await waitFor(() => {
      expect(screen.getByText(/the shared report link is invalid or has been removed/i)).toBeInTheDocument()
    })
  })

  it("handles 500 error state", async () => {
    const error = new Error("500 Internal Server Error")
    vi.mocked(getPublicReport).mockRejectedValue(error)

    renderWithRouter("error-token")

    await waitFor(() => {
      expect(screen.getByText(/unable to load report/i)).toBeInTheDocument()
    })

    await waitFor(() => {
      expect(screen.getByText(/500 internal server error/i)).toBeInTheDocument()
    })
  })

  it("renders Start New Analysis link to /analyze", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    renderWithRouter("test-token-123")

    await waitFor(() => {
      expect(screen.getByText("Monthly AI Cost Optimization")).toBeInTheDocument()
    })

    const link = screen.getByRole("link", { name: /start new analysis/i })
    expect(link).toHaveAttribute("href", "/analyze")
  })

  it("fetches the report using the token from the URL", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    renderWithRouter("url-token-abc")

    await waitFor(() => {
      expect(getPublicReport).toHaveBeenCalledWith("url-token-abc")
    })
  })

  it("does not leak internal data fields", async () => {
    vi.mocked(getPublicReport).mockResolvedValue({
      ...mockReport,
      id: "internal-id",
      workload_input: { secret: "data" },
    } as any)

    renderWithRouter("test-token-123")

    await waitFor(() => {
      expect(screen.getByText("Monthly AI Cost Optimization")).toBeInTheDocument()
    })

    expect(screen.queryByText("internal-id")).not.toBeInTheDocument()
    expect(screen.queryByText(/secret/)).not.toBeInTheDocument()
  })
})

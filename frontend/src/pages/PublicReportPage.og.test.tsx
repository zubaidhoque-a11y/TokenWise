import { describe, it, expect, vi, beforeEach, afterEach } from "vitest"
import { render, waitFor } from "@testing-library/react"
import { MemoryRouter } from "react-router-dom"
import { PublicReportPage } from "./PublicReportPage"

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
  // Clear any meta tags set by previous tests
  document.querySelectorAll("meta[property^='og:'], meta[name^='twitter:'], meta[name='description']").forEach(
    (el) => el.remove()
  )
  document.title = ""
})

afterEach(() => {
  vi.restoreAllMocks()
  document.querySelectorAll("meta[property^='og:'], meta[name^='twitter:'], meta[name='description']").forEach(
    (el) => el.remove()
  )
  document.title = ""
})

function renderWithRouter(token: string) {
  return render(
    <MemoryRouter initialEntries={[`/shared/${token}`]}>
      <PublicReportPage token={token} />
    </MemoryRouter>
  )
}

describe("PublicReportPage OG metadata", () => {
  it("sets document.title when report loads", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    renderWithRouter("test-token-123")

    await waitFor(() => {
      expect(document.title).toBe("Monthly AI Cost Optimization | TokenWise")
    })
  })

  it("sets og:title meta tag", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    renderWithRouter("test-token-123")

    await waitFor(() => {
      const ogTitle = document.querySelector('meta[property="og:title"]')
      expect(ogTitle).not.toBeNull()
      expect(ogTitle?.getAttribute("content")).toBe("Monthly AI Cost Optimization")
    })
  })

  it("sets og:type meta tag", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    renderWithRouter("test-token-123")

    await waitFor(() => {
      const ogType = document.querySelector('meta[property="og:type"]')
      expect(ogType).not.toBeNull()
      expect(ogType?.getAttribute("content")).toBe("website")
    })
  })

  it("sets og:url meta tag to canonical shared route", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    renderWithRouter("test-token-123")

    await waitFor(() => {
      const ogUrl = document.querySelector('meta[property="og:url"]')
      expect(ogUrl).not.toBeNull()
      expect(ogUrl?.getAttribute("content")).toContain("/shared/test-token-123")
    })
  })

  it("sets og:description meta tag", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    renderWithRouter("test-token-123")

    await waitFor(() => {
      const ogDesc = document.querySelector('meta[property="og:description"]')
      expect(ogDesc).not.toBeNull()
      expect(ogDesc?.getAttribute("content")).toContain("$100.00")
    })
  })

  it("sets og:image meta tag to image endpoint", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    renderWithRouter("test-token-123")

    await waitFor(() => {
      const ogImage = document.querySelector('meta[property="og:image"]')
      expect(ogImage).not.toBeNull()
      expect(ogImage?.getAttribute("content")).toContain("/share/test-token-123/image")
    })
  })

  it("sets twitter:card meta tag", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    renderWithRouter("test-token-123")

    await waitFor(() => {
      const twitterCard = document.querySelector('meta[name="twitter:card"]')
      expect(twitterCard).not.toBeNull()
      expect(twitterCard?.getAttribute("content")).toBe("summary_large_image")
    })
  })

  it("sets twitter:title meta tag", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    renderWithRouter("test-token-123")

    await waitFor(() => {
      const twitterTitle = document.querySelector('meta[name="twitter:title"]')
      expect(twitterTitle).not.toBeNull()
      expect(twitterTitle?.getAttribute("content")).toBe("Monthly AI Cost Optimization")
    })
  })

  it("sets twitter:description meta tag", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    renderWithRouter("test-token-123")

    await waitFor(() => {
      const twitterDesc = document.querySelector('meta[name="twitter:description"]')
      expect(twitterDesc).not.toBeNull()
      expect(twitterDesc?.getAttribute("content")).toContain("$100.00")
    })
  })

  it("sets twitter:image meta tag", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    renderWithRouter("test-token-123")

    await waitFor(() => {
      const twitterImage = document.querySelector('meta[name="twitter:image"]')
      expect(twitterImage).not.toBeNull()
      expect(twitterImage?.getAttribute("content")).toContain("/share/test-token-123/image")
    })
  })

  it("cleans up meta tags on unmount", async () => {
    vi.mocked(getPublicReport).mockResolvedValue(mockReport as any)

    const { unmount } = renderWithRouter("test-token-123")

    await waitFor(() => {
      expect(document.querySelector('meta[property="og:title"]')).not.toBeNull()
    })

    unmount()

    expect(document.querySelector('meta[property="og:title"]')).toBeNull()
    expect(document.querySelector('meta[property="og:url"]')).toBeNull()
    expect(document.querySelector('meta[name="twitter:card"]')).toBeNull()
    expect(document.querySelector('meta[name="description"]')).toBeNull()
  })
})

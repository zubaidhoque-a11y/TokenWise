import { describe, expect, it } from "vitest"
import { cn } from "./utils"

describe("cn", () => {
  it("combines conditional classes and resolves conflicting Tailwind classes", () => {
    expect(cn("px-2 py-1", { hidden: false, block: true }, "px-4")).toBe(
      "py-1 block px-4",
    )
  })
})

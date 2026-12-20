'use client'

import { useState, useCallback, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { Sparkles, Menu, X } from 'lucide-react'
import { Button } from '@/components/ui/button'

const navLinks = [
  { href: '/#features', label: 'Features' },
  { href: '/#how-it-works', label: 'How It Works' },
]

const NAVBAR_HEIGHT = 80

export function Navbar() {
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false)

  // Handle smooth scroll with offset when landing on page with hash (cross-page navigation)
  useEffect(() => {
    if (window.location.hash) {
      const id = window.location.hash.slice(1)
      const element = document.getElementById(id)
      if (element) {
        const elementTop = element.getBoundingClientRect().top + window.pageYOffset
        window.scrollTo({ top: elementTop - NAVBAR_HEIGHT, behavior: 'smooth' })
      }
    }
  }, [])

  const scrollToSection = useCallback(
    (href: string, e?: React.MouseEvent) => {
      if (e) e.preventDefault()
      setIsMobileMenuOpen(false)
      const id = href.split('#')[1]
      if (!id) return
      const element = document.getElementById(id)
      if (!element) return
      const elementTop = element.getBoundingClientRect().top + window.pageYOffset
      window.scrollTo({
        top: elementTop - NAVBAR_HEIGHT,
        behavior: 'smooth',
      })
    },
    []
  )

  return (
    <nav className="fixed top-0 w-full z-50 border-b border-border/60 bg-background/80 backdrop-blur-md">
      <div className="flex items-center justify-between px-6 py-4">
        <Link to="/" className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
            <Sparkles className="h-5 w-5" />
          </div>
          <span className="text-xl font-bold tracking-tight">TokenWise</span>
        </Link>
        <div className="hidden md:flex items-center gap-8 text-sm font-medium text-muted-foreground">
          {navLinks.map((link) => (
            <a
              key={link.href}
              href={link.href}
              onClick={(e) => scrollToSection(link.href, e)}
              className="transition-colors hover:text-primary cursor-pointer"
            >
              {link.label}
            </a>
          ))}
        </div>
        <div className="flex items-center gap-4">
          <Button asChild>
            <Link to="/analyze">Get Started</Link>
          </Button>
          <Button
            className="md:hidden"
            onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
            variant="outline"
            size="sm"
          >
            {isMobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </Button>
        </div>
      </div>

      {isMobileMenuOpen && (
        <div className="md:hidden bg-background border-b border-border/60">
          <div className="px-6 py-4 space-y-4">
            {navLinks.map((link) => (
              <a
                key={link.href}
                href={link.href}
                onClick={(e) => scrollToSection(link.href, e)}
                className="block text-sm font-medium text-muted-foreground hover:text-primary transition-colors py-2 cursor-pointer"
              >
                {link.label}
              </a>
            ))}
            <Button asChild className="w-full">
              <Link to="/analyze">Get Started</Link>
            </Button>
          </div>
        </div>
      )}
    </nav>
  )
}

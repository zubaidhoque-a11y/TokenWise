'use client'

import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Sparkles, Menu, X } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'

const navLinks = [
  { href: '#how-it-works', label: 'How it works' },
  { href: '#features', label: 'Features' },
  { href: '#faq', label: 'FAQ' },
]

export function Navbar() {
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false)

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
              className={cn(
                'transition-colors hover:text-primary',
              )}
            >
              {link.label}
            </a>
          ))}
          <a href="#pricing" className="transition-colors hover:text-primary text-sm font-medium text-muted-foreground" onClick={(e) => {
            e.preventDefault()
            alert('Pricing is coming soon.')
          }}>
            Pricing
          </a>
        </div>
        <div className="flex items-center gap-4">
          <Button variant="outline" size="sm" onClick={() => {
            alert('Login is coming soon.')
          }}>
            Log in
          </Button>
          <Button asChild>
            <Link to="/analyze">Analyze My AI Costs</Link>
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
                onClick={() => setIsMobileMenuOpen(false)}
                className="block text-sm font-medium text-muted-foreground hover:text-primary transition-colors py-2"
              >
                {link.label}
              </a>
            ))}
            <a
              href="#pricing"
              onClick={(e) => {
                e.preventDefault()
                setIsMobileMenuOpen(false)
                alert('Pricing is coming soon.')
              }}
              className="block text-sm font-medium text-muted-foreground hover:text-primary transition-colors py-2"
            >
              Pricing
            </a>
            <Button
              variant="outline"
              onClick={() => {
                setIsMobileMenuOpen(false)
                alert('Login is coming soon.')
              }}
              className="w-full"
            >
              Log in
            </Button>
          </div>
        </div>
      )}
    </nav>
  )
}

'use client'

import { useCallback } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, Monitor } from 'lucide-react'
import { Button } from '@/components/ui/button'

const NAVBAR_HEIGHT = 80

export function Hero() {
  const navigate = useNavigate()

  const scrollToSection = useCallback(
    (id: string) => {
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

  const handleHowItWorksClick = useCallback(() => {
    if (window.location.pathname !== '/') {
      navigate('/')
    }
    // Allow navigation to complete before scrolling (cross-page)
    setTimeout(() => {
      scrollToSection('how-it-works')
    }, 100)
  }, [navigate, scrollToSection])

  return (
    <section className="relative pt-32 pb-20 lg:pt-48 lg:pb-32 overflow-hidden">
      <div className="mx-auto max-w-7xl px-6 lg:px-8 relative z-10">
        <div className="text-center lg:text-left max-w-3xl mx-auto lg:mx-0">
          <div className="inline-flex items-center gap-2 rounded-full border border-border bg-primary/10 px-3 py-1 text-xs font-medium text-primary mb-6">
            <span className="relative flex h-1.5 w-1.5 rounded-full bg-primary">
              <span className="absolute inset-0 animate-ping rounded-full mix-blend-multiply opacity-75 bg-primary" />
            </span>
            TOKENWISE × CREDEX - Intelligent AI Cost Optimization.
          </div>
          <h1 className="text-5xl font-bold tracking-tight text-foreground sm:text-6xl">
            Know your{' '}
            <span className="block text-primary">AI costs.</span>
            Optimize every token.
          </h1>
          <p className="mt-6 text-lg text-muted-foreground max-w-xl sm:mt-8 lg:mt-10 lg:text-xl">
            Understand your LLM spending, discover smarter model alternatives,
            and reduce your AI infrastructure costs with deterministic, verified
            pricing.
          </p>
          <div className="mt-10 sm:mt-12 flex flex-col sm:flex-row gap-4 justify-center lg:justify-start">
            <Button asChild size="lg" className="w-full sm:w-auto">
              <Link to="/analyze">
                Analyze My AI Costs <ArrowRight className="ml-2 h-4 w-4" />
              </Link>
            </Button>
            <Button
              variant="outline"
              size="lg"
              className="w-full sm:w-auto"
              onClick={handleHowItWorksClick}
            >
              <Monitor className="mr-2 h-4 w-4" /> How it works
            </Button>
          </div>
        </div>
        <div className="mt-20 relative mx-auto max-w-[680px] hidden lg:block">
          <div className="relative rounded-xl border border-border bg-card p-4 shadow-lg">
            <div className="flex gap-2 mb-3">
              <span className="h-3 w-3 rounded-full bg-red-500" />
              <span className="h-3 w-3 rounded-full bg-yellow-500" />
              <span className="h-3 w-3 rounded-full bg-green-500" />
            </div>
            <div className="flex items-end gap-1 text-[10px] font-mono text-muted-foreground">
              <span>openai</span>
              <span>anthropic</span>
              <span>google</span>
              <span>mistral</span>
              <span>deepseek</span>
            </div>
            <div className="mt-4 h-32 bg-muted/50 rounded-lg overflow-hidden relative">
              <div className="absolute inset-0 bg-primary/10 animate-pulse" />
              <div className="absolute bottom-0 left-0 h-1/2 w-full bg-primary" />
              <div className="absolute bottom-0 left-1/4 h-1/3 w-3/4 bg-green-500/60" />
              <div className="absolute bottom-0 left-3/4 h-1/4 w-1/4 bg-blue-500/60" />
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}

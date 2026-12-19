'use client'

import { BarChart3, Bot, Coins, ShieldCheck, Zap } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

const features = [
  {
    title: 'Multi-provider workload input',
    description:
      'OpenAI, Anthropic, Google Gemini, Mistral, DeepSeek, and hosted open-weight models — all in one form.',
    icon: <BarChart3 className="h-5 w-5" />,
  },
  {
    title: 'Natural-language intake',
    description:
      'Describe your workload in plain English. Groq extracts structured data with Pydantic validation and a manual fallback.',
    icon: <Bot className="h-5 w-5" />,
  },
  {
    title: 'Deterministic cost engine',
    description:
      'Backend-calculated costs using verified provider pricing. No LLM involvement in math, no double-counting.',
    icon: <Zap className="h-5 w-5" />,
  },
  {
    title: 'Optimization levers',
    description:
      'Prompt caching, batch processing, model routing, and committed-capacity discounts with full savings breakdown.',
    icon: <Coins className="h-5 w-5" />,
  },
  {
    title: 'Quality-compatible alternatives',
    description:
      'Cheapest model recommendations that meet your required quality tier, with trade-offs explained.',
    icon: <ShieldCheck className="h-5 w-5" />,
  },
  {
    title: 'Shareable public reports',
    description:
      'Unique public URLs with dynamic Open Graph images. Sensitive contact details stay private.',
    icon: <ShieldCheck className="h-5 w-5" />,
  },
]

export function Features() {
  return (
    <section id="features" className="py-20 bg-background">
      <div className="mx-auto max-w-7xl px-6 lg:px-8">
        <div className="text-center max-w-2xl mx-auto mb-16">
          <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Built for engineering teams
          </h2>
          <p className="mt-4 text-lg text-muted-foreground">
            Everything you need to understand and cut your LLM spend.
          </p>
        </div>
        <div className="grid gap-6 md:grid-cols-3">
          {features.map((feature) => (
            <Card key={feature.title}>
              <CardHeader>
                <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-border bg-muted/50 text-muted-foreground mb-4">
                  {feature.icon}
                </div>
                <CardTitle>{feature.title}</CardTitle>
                <CardDescription>{feature.description}</CardDescription>
              </CardHeader>
              <CardContent className="pt-0" />
            </Card>
          ))}
        </div>
      </div>
    </section>
  )
}

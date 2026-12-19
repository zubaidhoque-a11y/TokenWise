'use client'

import { BarChart3, Bot, CheckCircle2, Code, Link2 } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

const steps = [
  {
    number: '01',
    title: 'Enter your workload',
    description:
      'Add your LLM usage by provider, model, request volume, and token counts — or describe it in plain English.',
    icon: <Code className="h-5 w-5" />,
  },
  {
    number: '02',
    title: 'AI extracts your usage',
    description:
      'Groq converts your description into structured workload data, validated and ready for you to review and edit.',
    icon: <Bot className="h-5 w-5" />,
  },
  {
    number: '03',
    title: 'See your savings',
    description:
      'A deterministic cost engine compares your current spend against cheaper alternatives, caching, batching, routing, and committed capacity.',
    icon: <BarChart3 className="h-5 w-5" />,
  },
  {
    number: '04',
    title: 'Save and share',
    description:
      'Generate a unique public report URL with dynamic Open Graph images — no email or company details exposed.',
    icon: <Link2 className="h-5 w-5" />,
  },
]

export function HowItWorks() {
  return (
    <section id="how-it-works" className="py-20 border-y border-border/50 bg-background">
      <div className="mx-auto max-w-7xl px-6 lg:px-8">
        <div className="text-center max-w-2xl mx-auto mb-16">
          <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            How it works
          </h2>
          <p className="mt-4 text-lg text-muted-foreground">
            From workload input to a shareable optimization report in minutes.
          </p>
        </div>
        <div className="grid gap-8 md:grid-cols-2 lg:grid-cols-4">
          {steps.map((step) => (
            <Card key={step.number} className="hover:shadow-md transition-shadow">
              <CardHeader className="pb-3">
                <div className="flex items-center gap-2">
                  <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-muted text-muted-foreground">
                    {step.icon}
                  </div>
                  <span className="text-xs font-mono text-muted-foreground">
                    {step.number}
                  </span>
                </div>
                <CardTitle className="mt-4">{step.title}</CardTitle>
                <CardDescription>{step.description}</CardDescription>
              </CardHeader>
              <CardContent className="pt-0">
                <CheckCircle2 className="h-4 w-4 text-green-500" />
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </section>
  )
}

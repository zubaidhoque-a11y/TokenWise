'use client'

export function ExampleSavings() {
  const examples = [
    {
      model: 'GPT-4o',
      monthlySpend: '$2,400',
      alternative: 'GPT-4o-mini + routing',
      optimizedSpend: '$720',
      savings: '$1,680/mo',
    },
    {
      model: 'Claude 3 Opus',
      monthlySpend: '$3,100',
      alternative: 'Claude 3 Haiku + caching',
      optimizedSpend: '$930',
      savings: '$2,170/mo',
    },
  ]

  return (
    <section className="py-20 border-y border-border/50 bg-muted/50">
      <div className="mx-auto max-w-7xl px-6 lg:px-8">
        <div className="text-center max-w-2xl mx-auto mb-16">
          <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Example savings
          </h2>
          <p className="mt-4 text-lg text-muted-foreground">
            Estimates based on verified provider pricing. Actual results vary by
            usage pattern.
          </p>
        </div>
        <div className="grid gap-6 md:grid-cols-2">
          {examples.map((ex) => (
            <div
              key={ex.model}
              className="rounded-xl border border-border bg-card p-6 shadow-sm"
            >
              <div className="flex items-baseline gap-2 mb-2">
                <span className="text-2xl font-bold text-foreground">{ex.monthlySpend}</span>
                <span className="text-sm text-muted-foreground">current</span>
              </div>
              <p className="text-sm text-muted-foreground mb-4">{ex.model}</p>
              <div className="flex items-baseline gap-2 mb-1">
                <span className="text-2xl font-bold text-foreground">{ex.optimizedSpend}</span>
                <span className="text-sm text-muted-foreground">optimized</span>
              </div>
              <p className="text-sm text-muted-foreground mb-4">{ex.alternative}</p>
              <div className="text-sm font-semibold text-green-600">{ex.savings}</div>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

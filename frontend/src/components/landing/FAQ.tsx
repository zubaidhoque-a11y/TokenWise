'use client'

import { ChevronDown } from 'lucide-react'

const faqs = [
  {
    q: 'Is TokenWise free?',
    a: 'The cost analyzer is free to use during the public beta. Saving and sharing reports requires an account.',
  },
  {
    q: 'Which providers are supported?',
    a: 'OpenAI, Anthropic, Google Gemini, Mistral, DeepSeek, and hosted open-weight models such as Llama via Groq or Together.',
  },
  {
    q: 'Is my data stored?',
    a: 'Workload inputs and reports are stored in PostgreSQL. Public reports exclude your email and company details.',
  },
  {
    q: 'How are costs calculated?',
    a: 'All calculations run on the backend using verified provider pricing. AI is only used to extract structured workload data from natural language.',
  },
  {
    q: 'Is there a spending cap on AI extraction?',
    a: 'Yes. A hard daily LLM API spending cap of $5 protects against abuse.',
  },
]

export function FAQ() {
  return (
    <section id="faq" className="py-20 bg-background">
      <div className="mx-auto max-w-7xl px-6 lg:px-8">
        <div className="text-center max-w-2xl mx-auto mb-16">
          <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Frequently asked questions
          </h2>
          <p className="mt-4 text-lg text-muted-foreground">
            Everything you need to know about TokenWise.
          </p>
        </div>
        <div className="max-w-xl mx-auto space-y-4">
          {faqs.map((faq, i) => (
            <div key={i} className="border border-border rounded-xl bg-card p-6">
              <button className="flex w-full items-center justify-between text-left text-foreground">
                <span className="text-lg font-medium">{faq.q}</span>
                <ChevronDown className="h-5 w-5 transition-transform" />
              </button>
              <p className="mt-4 text-sm text-muted-foreground">{faq.a}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

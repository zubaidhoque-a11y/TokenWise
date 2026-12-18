"use client"

import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"
import { cn } from "@/lib/utils"

const tabsListVariants = cva(
  "inline-flex h-10 items-center justify-center rounded-md bg-muted p-1 text-muted-foreground"
)

const tabsTriggerVariants = cva(
  "inline-flex items-center justify-center whitespace-nowrap rounded-sm px-3 py-1.5 text-sm font-medium ring-offset-background transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm"
)

interface TabsListProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof tabsListVariants> {}

function TabsList({ className, ...props }: TabsListProps) {
  return <div className={cn(tabsListVariants(), className)} {...props} />
}

interface TabsTriggerProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof tabsTriggerVariants> {}

function TabsTrigger({ className, ...props }: TabsTriggerProps) {
  return (
    <button
      className={cn(tabsTriggerVariants(), className)}
      {...props}
    />
  )
}

interface TabsContentProps
  extends React.HTMLAttributes<HTMLDivElement> {
  value: string
}

function TabsContent({ value: _value, children, ...props }: TabsContentProps) {
  return <div {...props}>{children}</div>
}

interface TabsProps
  extends React.HTMLAttributes<HTMLDivElement> {
  value: string
  onValueChange: (value: string) => void
  children: React.ReactNode
  defaultValue?: string
  orientation?: "horizontal" | "vertical"
}

function Tabs({ value, onValueChange, children, defaultValue, orientation = "horizontal", ...props }: TabsProps) {
  const activeValue = value ?? defaultValue ?? ""

  // Convert children to array for easier manipulation
  const childrenArray = React.Children.toArray(children)

  // Find TabsList and TabsContent children
  const tabsListElement = childrenArray.find(
    (child): child is React.ReactElement<any> =>
      React.isValidElement(child) && child.type === TabsList
  )

  const tabsContentElements = childrenArray.filter(
    (child): child is React.ReactElement<any> =>
      React.isValidElement(child) && child.type === TabsContent
  )

  return (
    <div data-orientation={orientation} {...props}>
      {/* Render TabsList with cloned triggers */}
      {tabsListElement && (
        <TabsList {...tabsListElement.props}>
          {React.Children.map(tabsListElement.props.children, (trigger) => {
            if (!React.isValidElement(trigger)) return trigger
            const triggerProps = trigger.props as { value: string; onClick?: () => void }
            const triggerElement = trigger as React.ReactElement<React.ButtonHTMLAttributes<HTMLButtonElement>>
            return React.cloneElement(triggerElement, {
              onClick: () => onValueChange(triggerProps.value),
              "data-state": triggerProps.value === activeValue ? "active" : "inactive",
            } as React.ButtonHTMLAttributes<HTMLButtonElement> & { "data-state": string })
          })}
        </TabsList>
      )}

      {/* Render active TabsContent */}
      {tabsContentElements
        .filter((content) => content.props.value === activeValue)
        .map((content) => React.cloneElement(content, {}))}
    </div>
  )
}

interface TabsListItemProps
  extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode
}

function TabsListItem({ children, ...props }: TabsListItemProps) {
  return <TabsList {...props}>{children}</TabsList>
}

export { Tabs, TabsList, TabsTrigger, TabsContent, TabsListItem }
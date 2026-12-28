import type { ReactNode } from 'react'
import { Tooltip as Primitive } from 'radix-ui'

export function Tooltip({ label, children }: { label: string; children: ReactNode }) {
  return <Primitive.Root><Primitive.Trigger asChild>{children}</Primitive.Trigger><Primitive.Portal><Primitive.Content className="tooltip" sideOffset={8}>{label}<Primitive.Arrow className="tooltip-arrow" /></Primitive.Content></Primitive.Portal></Primitive.Root>
}
export const TooltipProvider = Primitive.Provider

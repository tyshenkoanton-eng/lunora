import type { ButtonHTMLAttributes } from 'react'

type Variant = 'primary' | 'ghost'

export function Button({
  variant = 'primary',
  className,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  const cls = ['lu-btn', `lu-btn--${variant}`, className].filter(Boolean).join(' ')
  return <button type="button" className={cls} {...rest} />
}

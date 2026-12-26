export function formatMoney(amount: string, currency: string): string {
  const match = /^(-?)(\d+)(?:\.(\d{1,4}))?$/.exec(amount)

  if (!match) {
    throw new Error('Invalid monetary amount')
  }

  const [, sign, whole, fraction = ''] = match

  const formatter = new Intl.NumberFormat('en-CA', {
    style: 'currency',
    currency,
    currencyDisplay: 'code',
  })

  const digits = formatter.resolvedOptions().maximumFractionDigits ?? 2

  const scale = 10n ** BigInt(digits)
  const sourceScale = 10000n

  const exact = BigInt(whole) * sourceScale + BigInt(fraction.padEnd(4, '0'))

  const scaled = exact * scale

  // Round display values only, using integer arithmetic.
  const rounded = (scaled + sourceScale / 2n) / sourceScale

  const integer = rounded / scale
  const decimal = (rounded % scale).toString().padStart(digits, '0')

  const grouped = new Intl.NumberFormat('en-CA', {
    maximumFractionDigits: 0,
  }).format(integer)

  const prefix = sign && rounded !== 0n ? '-' : ''

  return `${prefix}${currency} ${grouped}${digits > 0 ? `.${decimal}` : ''}`
}

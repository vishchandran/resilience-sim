import { describe, expect, it } from 'vitest'
import { formatMoney } from './money'

describe('Customer monetary presentation', () => {
  it.each([
    ['1150.5000', 'CAD', 'CAD 1,150.50'],
    ['1250.7500', 'CAD', 'CAD 1,250.75'],
    ['100.2500', 'CAD', 'CAD 100.25'],
    ['0.0000', 'CAD', 'CAD 0.00'],
    ['-10.2500', 'CAD', '-CAD 10.25'],
    ['12.3456', 'USD', 'USD 12.35'],
    ['12.3449', 'USD', 'USD 12.34'],
    ['100.5000', 'JPY', 'JPY 101'],
    ['100.1234', 'KWD', 'KWD 100.123'],
    ['100.1235', 'KWD', 'KWD 100.124'],
    ['9999999999999999.9999', 'CAD', 'CAD 10,000,000,000,000,000.00'],
  ])('formats %s %s without floating-point conversion', (amount, currency, expected) => {
    expect(formatMoney(amount, currency)).toBe(expected)
  })

  it('rejects malformed monetary values', () => {
    expect(() => formatMoney('1e6', 'CAD')).toThrow()
  })
})

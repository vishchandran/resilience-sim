import schemas from './account-schemas.json'
import { validate, type Schema } from './schema-validator'

export { isUuid } from './schema-validator'

const registry = schemas as Record<string, Schema>

export function validateAccountResponse(
  name: 'AccountList' | 'Balance' | 'PostingHistory',
  value: unknown,
): boolean {
  return validate(value, registry[name], registry)
}

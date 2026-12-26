import schemas from './payment-schemas.json'
import operations from './payment-operation-schemas.json'
import { validate, type Schema } from './schema-validator'
import type { PaymentKind } from '../domain/payments'

const registry = schemas.$defs as Record<string, Schema>

type Operation = 'quote' | 'submit' | 'status'

type ResponseDefinition = {
  media: string
  schema: Schema
}

const responseRegistry = operations as Record<
  string,
  Record<string, ResponseDefinition>
>

export function validatePaymentSchema(
  name: string,
  value: unknown,
): boolean {
  return Object.hasOwn(registry, name) &&
    validate(value, registry[name], registry)
}

export function validatePaymentResponse(
  kind: PaymentKind,
  operation: Operation,
  status: number,
  contentType: string,
  value: unknown,
): boolean {
  const definition =
    responseRegistry[`${kind}.${operation}`]?.[String(status)]

  if (!definition) return false

  const media = contentType.split(';')[0].trim().toLowerCase()

  return media === definition.media &&
    validate(value, definition.schema, registry)
}

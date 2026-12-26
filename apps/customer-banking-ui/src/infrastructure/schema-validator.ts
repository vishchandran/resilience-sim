export interface Schema {
  $ref?: string
  type?: string | string[]
  enum?: unknown[]
  const?: unknown
  pattern?: string
  format?: string
  minLength?: number
  maxLength?: number
  minimum?: number
  maximum?: number
  minItems?: number
  maxItems?: number
  properties?: Record<string, Schema>
  required?: string[]
  additionalProperties?: boolean
  items?: Schema
  anyOf?: Schema[]
  oneOf?: Schema[]
  allOf?: Schema[]
}



const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

export function isUuid(value: string): boolean {
  return uuidPattern.test(value)
}

function matchesType(value: unknown, type: string): boolean {
  switch (type) {
    case 'null':
      return value === null
    case 'array':
      return Array.isArray(value)
    case 'object':
      return typeof value === 'object' && value !== null && !Array.isArray(value)
    case 'integer':
      return Number.isInteger(value)
    case 'number':
      return typeof value === 'number' && Number.isFinite(value)
    default:
      return typeof value === type
  }
}

export function validate(
  value: unknown,
  schema: Schema,
  registry: Record<string, Schema>,
): boolean {
  if (schema.$ref) {
    const name = schema.$ref.split('/').pop() ?? ''
    const referenced = registry[name]
    if (!referenced || !validate(value, referenced, registry)) return false
  }

  if (schema.anyOf && !schema.anyOf.some((s) => validate(value, s, registry))) {
    return false
  }

  if (schema.oneOf && schema.oneOf.filter((s) => validate(value, s, registry)).length !== 1) {
    return false
  }

  if (schema.allOf && !schema.allOf.every((s) => validate(value, s, registry))) {
    return false
  }

  if (schema.type) {
    const types = Array.isArray(schema.type) ? schema.type : [schema.type]

    if (!types.some((type) => matchesType(value, type))) {
      return false
    }
  }

  if (schema.enum && !schema.enum.includes(value)) return false
  if ('const' in schema && value !== schema.const) return false

  if (typeof value === 'string') {
    if (schema.pattern && !new RegExp(schema.pattern).test(value)) {
      return false
    }

    if (schema.minLength !== undefined && value.length < schema.minLength) {
      return false
    }

    if (schema.maxLength !== undefined && value.length > schema.maxLength) {
      return false
    }

    if (schema.format === 'uuid' && !isUuid(value)) return false

    if (schema.format === 'uri') {
      try {
        new URL(value)
      } catch {
        return false
      }
    }

    if (
      schema.format &&
      !['uuid', 'date-time', 'uri'].includes(schema.format)
    ) {
      return false
    }


    if (
      schema.format === 'date-time' &&
      (!/T.*(?:Z|[+-]\d{2}:\d{2})$/i.test(value) || !Number.isFinite(Date.parse(value)))
    ) {
      return false
    }
  }

  if (typeof value === 'number') {
    if (schema.minimum !== undefined && value < schema.minimum) {
      return false
    }

    if (schema.maximum !== undefined && value > schema.maximum) {
      return false
    }
  }

  if (Array.isArray(value)) {
    if (schema.minItems !== undefined && value.length < schema.minItems) {
      return false
    }

    if (schema.maxItems !== undefined && value.length > schema.maxItems) {
      return false
    }

    if (schema.items) {
      const itemSchema = schema.items
      if (!value.every((item) => validate(item, itemSchema, registry))) return false
    }
  }

  if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
    const record = value as Record<string, unknown>
    const properties = schema.properties ?? {}

    if (schema.required?.some((field) => !Object.hasOwn(record, field))) {
      return false
    }

    for (const [field, item] of Object.entries(record)) {
      if (Object.hasOwn(properties, field)) {
        if (!validate(item, properties[field], registry)) return false
      } else if (schema.additionalProperties === false) {
        return false
      }
    }
  }

  return true
}

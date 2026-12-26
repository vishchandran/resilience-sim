import '@testing-library/jest-dom/vitest'

import { cleanup } from '@testing-library/react'
import { afterEach as cleanupAfterEach } from 'vitest'

cleanupAfterEach(() => {
  cleanup()
})

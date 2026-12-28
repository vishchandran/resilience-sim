const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const {chromium} = require(process.env.PW)

const H = process.env.H
const R = process.env.R
const host = process.env.HOST
const base = `https://${host}:8443`
const abortFile = path.join(H,'ABORT')

assert.equal(
  process.env.AUTHORIZE_ACTUAL_JOURNEY,
  'YES',
  'Explicit actual journey authorization required'
)

assert.equal(
  host,
  'customer-01.ca.dev.resilience.internal',
  'Only the approved local validation host is permitted'
)

assert.ok(process.env.CHROME_EXECUTABLE,
  'CHROME_EXECUTABLE is required')

assert.ok(
  /^[A-Za-z0-9+/]{43}=$/.test(process.env.PIN || ''),
  'A verified SHA-256 SPKI pin is required'
)

assert.ok(
  fs.existsSync(path.join(H,'owner-authorization.txt')),
  'Owner authorization evidence is required'
)

assert.ok(
  fs.existsSync(path.join(H,'monitor-ready')),
  'External runtime safety monitor is required'
)

assert.ok(
  Date.now() - fs.statSync(
    path.join(H,'monitor-ready')
  ).mtimeMs < 10000,
  'Runtime safety monitor heartbeat is stale'
)


const accountId =
  '00000000-0000-4000-8000-000000000011'

const allowed = new Map([
  ['POST /auth/customer/login',1],
  ['POST /auth/customer/logout',1],
  ['GET /api/v1/accounts',1],
  [`GET /api/v1/accounts/${accountId}/balance`,1],
  [`GET /api/v1/accounts/${accountId}/transactions`,1],
])

const counts = new Map()
const responses = []
const errors = []
let halted = false

function guard() {
  const heartbeat = path.join(H,'monitor-ready')

  if (!fs.existsSync(heartbeat) ||
      Date.now() - fs.statSync(heartbeat).mtimeMs >= 10000) {
    halted = true
    throw new Error('Runtime safety monitor unavailable')
  }

  if (halted || fs.existsSync(abortFile)) {
    halted = true
    throw new Error('Execution safety guard triggered')
  }
}

;(async()=>{
  let browser
  let context
  let page
  let timer
  let outcome = 'FAIL'

  try {
    guard()

    browser = await chromium.launch({
      executablePath: process.env.CHROME_EXECUTABLE,
      headless:true,
      args:[
        `--host-resolver-rules=MAP ${host} 127.0.0.1`,
        `--ignore-certificate-errors-spki-list=${process.env.PIN}`,
        '--no-proxy-server',
      ],
    })

    context = await browser.newContext({
      ignoreHTTPSErrors:false,
      serviceWorkers:'block',
      viewport:{width:1440,height:900},
    })

    page = await context.newPage()
    page.setDefaultTimeout(12000)

    timer = setInterval(()=>{
      if (fs.existsSync(abortFile) && !halted) {
        halted = true
        context.close().catch(()=>{})
      }
    },200)

    page.on('pageerror',error=>{
      errors.push(error.message)
      halted = true
    })

    page.on('response',response=>{
      const url = new URL(response.url())

      if (url.pathname.startsWith('/auth/') ||
          url.pathname.startsWith('/api/')) {

        responses.push({
          method:response.request().method(),
          endpoint:url.pathname,
          status:response.status(),
        })

        const expected =
          url.pathname.endsWith('/logout') ? 204 : 200

        if (response.status() !== expected) {
          errors.push(
            `Unexpected status ${response.status()} at ${url.pathname}`
          )
          halted = true
        }
      }
    })

    await context.route('**/*',async route=>{
      try {
        guard()

        const request = route.request()
        const url = new URL(request.url())
        const method = request.method()

        assert.equal(url.origin,base)

        if (url.pathname.startsWith('/auth/') ||
            url.pathname.startsWith('/api/')) {

          const key = `${method} ${url.pathname}`

          assert.ok(
            allowed.has(key),
            `Unapproved application request: ${key}`
          )

          const count = (counts.get(key)||0)+1

          assert.ok(
            count <= allowed.get(key),
            `Request limit exceeded: ${key}`
          )

          counts.set(key,count)
        } else {
          assert.ok(['GET','HEAD'].includes(method))
        }

        await route.continue()
      } catch (error) {
        halted = true
        errors.push(error.message)
        await route.abort().catch(()=>{})
      }
    })

    console.log('Opening actual deployed customer UI')

    await page.goto(base,{waitUntil:'domcontentloaded'})

    guard()

    const username = fs.readFileSync(
      path.join(R,'customer-username'),'utf8'
    ).trim()

    const password = fs.readFileSync(
      path.join(R,'ciam-runtime/validation-password'),'utf8'
    ).trim()

    await page.getByLabel('Username',{exact:true}).fill(username)
    await page.getByLabel('Password',{exact:true}).fill(password)

    guard()

    await page.locator('form button[type="submit"]').click()

    console.log('Customer login submitted once')

    await page.getByText('CAD 1,250.75',{exact:true})
      .first().waitFor()

    guard()

    console.log('Actual account balance displayed: PASS')

    // The dashboard automatically retrieves the selected
    // account's transaction history.
    const historyPath =
      `/api/v1/accounts/${accountId}/transactions`

    await page.waitForFunction(
      ()=>performance.getEntriesByType('resource').some(
        entry=>entry.name.includes('/transactions')
      ),
      null,
      {timeout:12000}
    )

    assert.ok(responses.some(
      response=>response.endpoint===historyPath &&
        response.status===200
    ))

    await page.getByText('CAD 1,250.75',{exact:true})
      .last().waitFor()

    console.log('Actual transaction history response: PASS')

    assert.equal(await page.evaluate(
      ()=>localStorage.length+sessionStorage.length
    ),0)

    const cookies = await context.cookies(`${base}/auth/customer/refresh`)
    const refresh = cookies.find(
      cookie=>cookie.name==='__Secure-ciam-customer-refresh'
    )

    assert.ok(refresh,'Refresh cookie missing')
    assert.equal(refresh.secure,true)
    assert.equal(refresh.httpOnly,true)
    assert.equal(refresh.sameSite,'Strict')
    assert.equal(refresh.path,'/auth/customer')

    console.log('Refresh cookie security attributes: PASS')

    guard()

    console.log('Initiating logout synchronization')

    const [logoutResponse] = await Promise.all([
      page.waitForResponse(response =>
        new URL(response.url()).origin === base &&
        new URL(response.url()).pathname === '/auth/customer/logout' &&
        response.request().method() === 'POST',
        {timeout:12000}
      ),
      page.getByRole('button',{
        name:/sign out|log out/i,
      }).click(),
    ])

    guard()

    assert.equal(
      logoutResponse.status(),
      204,
      'CIAM logout must return HTTP 204'
    )

    const completion = await logoutResponse.finished()

    assert.equal(
      completion,
      null,
      'Logout HTTP response must finish successfully'
    )

    console.log('Actual CIAM logout HTTP 204: PASS')

    await page.getByRole('heading',{
      name:'Welcome back',
      exact:true,
    }).waitFor()

    console.log('Local access cleared: PASS')

    let cookieRemoved = false
    const deadline = Date.now() + 3000

    while (Date.now() < deadline) {
      guard()

      const remaining = await context.cookies(
        `${base}/auth/customer/refresh`
      )

      if (!remaining.some(
        cookie=>cookie.name==='__Secure-ciam-customer-refresh'
      )) {
        cookieRemoved = true
        break
      }

      await new Promise(resolve=>setTimeout(resolve,100))
    }

    assert.ok(
      cookieRemoved,
      'Refresh cookie must be removed after successful logout'
    )

    await page.getByRole('button',{
      name:'Sign in',
      exact:true,
    }).waitFor()

    assert.equal(
      await page.getByText(
        'Local access cleared, but server sign-out could not be confirmed.',
        {exact:true}
      ).count(),
      0,
      'Remote logout failure must not be displayed'
    )

    guard()

    console.log('Logout and refresh cookie removal: PASS')

    for (const [key,limit] of allowed) {
      assert.equal(counts.get(key),limit,`Request coverage: ${key}`)
    }

    assert.equal(responses.length,5)
    assert.deepEqual(errors,[])

    outcome='PASS'

  } catch (error) {
    // Avoid recording Playwright diagnostics containing
    // credential input values.
    const safeMessage = String(error.message).split('\n')[0]
    const location = String(error.stack || '')
      .split('\n')
      .find(line => line.includes('actual-journey.cjs:'))

    errors.push(safeMessage)

    if (location) {
      const match = location.match(
        /actual-journey\.cjs:(\d+):(\d+)/
      )

      if (match) {
        errors.push(`Harness assertion location: ${match[1]}:${match[2]}`)
      }
    }
    process.exitCode=1

  } finally {
    if (timer) clearInterval(timer)

    if (context) await context.close().catch(()=>{})
    if (browser) await browser.close().catch(()=>{})

    const result = {
      scenario:'CJ-001',
      outcome,
      mode:'actual-deployed-banking',
      requests:Object.fromEntries(counts),
      responses,
      errors,
      paymentSubmissions:0,
      financialExecution:false,
      gatewayMemoryLimitMiB:64,
      safetyAbort:fs.existsSync(abortFile),
    }

    fs.writeFileSync(
      path.join(H,'actual-journey-result.json'),
      JSON.stringify(result,null,2)+'\n'
    )

    console.log(JSON.stringify(result,null,2))
  }
})().catch(()=>{
  console.error('Browser harness failed')
  process.exitCode=1
})

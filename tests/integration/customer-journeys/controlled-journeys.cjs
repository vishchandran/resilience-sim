const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const { randomUUID } = require('node:crypto')
const { chromium } = require(process.env.PW)

const base = 'https://127.0.0.1:5178'
const results = process.env.RESULTS

assert.ok(process.env.PW, 'PW is required')
assert.ok(results, 'RESULTS is required')
assert.ok(process.env.CHROME_EXECUTABLE,
  'CHROME_EXECUTABLE is required')


const accountId = '00000000-0000-4000-8000-000000000011'
const quoteId = '00000000-0000-4000-8000-000000000031'
const paymentId = '00000000-0000-4000-8000-000000000041'

const account = {
  account_id: accountId,
  currency: 'CAD',
  status: 'ACTIVE',
}

const balance = {
  account_id: accountId,
  currency: 'CAD',
  posted_balance: '1250.7500',
  reserved_balance: '0.0000',
  available_balance: '1250.7500',
  as_of: '2026-12-25T12:00:00Z',
}

const history = {
  postings: [{
    posting_id: 'synthetic-posting-001',
    journal_id: '33333333-3333-4333-8333-333333333333',
    transaction_id: null,
    direction: 'CREDIT',
    amount: '1250.7500',
    currency: 'CAD',
    posted_at: '2026-12-25T11:00:00Z',
  }],
  next_cursor: null,
}

const scenarios = [
  {id:'CJ-002', kind:'GMT', recovery:false},
  {id:'CJ-003', kind:'WIRE', recovery:false},
  {id:'CJ-004', kind:'GMT', recovery:true},
]

async function execute(browser, scenario) {
  const context = await browser.newContext({
    ignoreHTTPSErrors: true,
    serviceWorkers: 'block',
    viewport: {width:1440,height:900},
  })

  const page = await context.newPage()
  page.setDefaultTimeout(12000)

  const errors = []
  const requests = []
  const submissions = []
  const correlations = new Set()

  const token = [
    randomUUID().replaceAll('-',''),
    randomUUID().replaceAll('-',''),
    randomUUID().replaceAll('-',''),
  ].join('.')

  let authenticated = false
  let quote
  let acceptance
  let loginCount = 0
  let logoutCount = 0

  const prefix = scenario.kind === 'GMT'
    ? '/api/v1/gmt'
    : '/api/v1/wire'

  const submitPath = prefix + (
    scenario.kind === 'GMT' ? '/transfers' : '/payments'
  )

  const statusPath = submitPath + '/' + paymentId

  page.on('pageerror', error => errors.push(error.message))

  await context.route('**/*', async route => {
    const req = route.request()
    const url = new URL(req.url())
    const endpoint = url.pathname
    const method = req.method()
    const headers = req.headers()

    async function respond(status, payload, extra = {}) {
      await route.fulfill({
        status,
        headers: {
          'Content-Type':'application/json',
          'Cache-Control':'no-store',
          ...extra,
        },
        ...(payload === undefined
          ? {}
          : {body:JSON.stringify(payload)}),
      })
    }

    try {
      assert.equal(url.origin, base, 'External request blocked')

      if (!endpoint.startsWith('/auth/') &&
          !endpoint.startsWith('/api/')) {
        return route.continue()
      }

      requests.push({method, endpoint})

      if (endpoint === '/auth/customer/login') {
        assert.equal(method,'POST')
        assert.equal(authenticated,false)

        const body = req.postDataJSON()
        assert.equal(body.username,'journey-validation')
        assert.ok(body.password)

        authenticated = true
        loginCount++

        return respond(200,{
          access_token:token,
          token_type:'Bearer',
          expires_in:900,
        })
      }

      if (endpoint === '/auth/customer/logout') {
        assert.equal(method,'POST')
        assert.equal(authenticated,true)
        authenticated = false
        logoutCount++
        return respond(204)
      }

      assert.equal(authenticated,true)
      assert.equal(headers.authorization,`Bearer ${token}`)

      if (endpoint === '/api/v1/accounts') {
        assert.equal(method,'GET')
        return respond(200,{accounts:[account]})
      }

      if (endpoint === `/api/v1/accounts/${accountId}/balance`) {
        assert.equal(method,'GET')
        return respond(200,balance)
      }

      if (endpoint === `/api/v1/accounts/${accountId}/transactions`) {
        assert.equal(method,'GET')
        assert.equal(url.searchParams.get('limit'),'25')
        return respond(200,history)
      }

      const correlation = headers['x-correlation-id']
      assert.ok(correlation)
      assert.ok(!correlations.has(correlation))
      correlations.add(correlation)

      const responseHeaders = {
        'X-Correlation-ID':correlation,
      }

      if (endpoint === prefix + '/quotes') {
        assert.equal(method,'POST')

        const body = req.postDataJSON()

        assert.equal(body.source_account_id,accountId)
        assert.equal(body.source_amount,'500.0000')
        assert.equal(body.target_currency,'USD')
        assert.equal(body.beneficiary.country,'US')
        assert.equal(body.beneficiary.name,'Synthetic Beneficiary')
        assert.equal(body.beneficiary.account_reference,'DEMO-001')
        assert.equal(body.payment_purpose,'Family support')

        if (scenario.kind === 'WIRE') {
          assert.equal(body.beneficiary.bank_identifier,'DEMOUS33')
          assert.equal(body.beneficiary.address,'100 Example Street')
        }

        quote = {
          quote_id:quoteId,
          source_account_id:accountId,
          source_currency:'CAD',
          target_currency:'USD',
          source_amount:'500.0000',
          target_amount:'350.0000',
          exchange_rate:'0.70000000',
          fee_amount:scenario.kind === 'GMT'
            ? '5.0000' : '15.0000',
          total_debit_amount:scenario.kind === 'GMT'
            ? '505.0000' : '515.0000',
          created_at:new Date().toISOString(),
          expires_at:new Date(Date.now()+300000).toISOString(),
        }

        return respond(201,quote,responseHeaders)
      }

      if (endpoint === submitPath) {
        assert.equal(method,'POST')
        assert.ok(quote)

        const body = req.postDataJSON()
        const key = headers['idempotency-key']

        assert.ok(key)
        assert.equal(body.quote_id,quoteId)
        assert.equal(body.confirmed,true)

        submissions.push({key,body})

        acceptance ??= {
          payment_id:paymentId,
          status:'PENDING',
          accepted_at:new Date().toISOString(),
        }

        if (scenario.recovery && submissions.length === 1) {
          return route.abort('failed')
        }

        if (scenario.recovery) {
          assert.equal(key,submissions[0].key)
          assert.deepEqual(body,submissions[0].body)
        }

        return respond(202,acceptance,{
          ...responseHeaders,
          Location:statusPath,
        })
      }

      if (endpoint === statusPath) {
        assert.equal(method,'GET')
        assert.ok(acceptance)

        return respond(200,{
          payment_id:paymentId,
          quote_id:quoteId,
          status:'SUCCESSFUL',
          source_account_id:accountId,
          source_currency:'CAD',
          source_amount:'500.0000',
          target_currency:'USD',
          target_amount:'350.0000',
          created_at:acceptance.accepted_at,
          updated_at:new Date().toISOString(),
        },responseHeaders)
      }

      throw new Error(`Unexpected endpoint: ${method} ${endpoint}`)
    } catch (error) {
      errors.push(error.message)
      await route.abort().catch(()=>{})
    }
  })

  const button = name => page.getByRole('button',{name,exact:true})
  const heading = name => page.getByRole('heading',{name,exact:true})

  try {
    await page.goto(base,{waitUntil:'networkidle'})

    assert.equal(
      await page.evaluate(()=>window.location.protocol),
      'https:'
    )

    await page.getByLabel('Username',{exact:true})
      .fill('journey-validation')

    await page.getByLabel('Password',{exact:true})
      .fill(randomUUID())

    await page.locator('form button[type="submit"]').click()

    await page.getByText('CAD 1,250.75',{exact:true})
      .first().waitFor()

    await page.getByRole('button',{
      name:scenario.kind === 'GMT' ? 'GMT' : 'Wire',
      exact:true,
    }).click()

    await heading(
      scenario.kind === 'GMT'
        ? 'Global Money Transfer'
        : 'International Wire Payment'
    ).waitFor()

    await page.getByLabel('Source account')
      .selectOption(accountId)

    await page.getByLabel(/Amount to send/).fill('500')
    await page.getByLabel('Target currency').fill('USD')
    await page.getByLabel('Beneficiary name')
      .fill('Synthetic Beneficiary')
    await page.getByLabel('Account reference').fill('DEMO-001')
    await page.getByLabel('Country code').fill('US')

    if (scenario.kind === 'WIRE') {
      await page.getByLabel('Bank identifier (BIC/SWIFT)')
        .fill('DEMOUS33')
      await page.getByLabel('Beneficiary address')
        .fill('100 Example Street')
    }

    await page.getByLabel(/Payment purpose/).fill('Family support')

    await button('Get quote').click()
    await heading('Review your payment').waitFor()

    assert.equal(submissions.length,0)

    await button('Confirm and submit').click()

    if (scenario.recovery) {
      await heading('Payment outcome not confirmed').waitFor()

      assert.equal(submissions.length,1)
      assert.equal(await button('Back to accounts').isDisabled(),true)

      await button('Recover original submission').click()
    }

    await heading('Payment submitted').waitFor()

    await button('View latest status').click()
    await heading('Payment status').waitFor()

    await page.getByText('Successful',{exact:true}).waitFor()

    await button('Back to accounts').click()

    await page.getByText('CAD 1,250.75',{exact:true})
      .first().waitFor()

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

    assert.equal(logoutResponse.status(),204)
    assert.equal(await logoutResponse.finished(),null)

    await heading('Welcome back').waitFor()

    assert.equal(authenticated,false)
    assert.equal(loginCount,1)
    assert.equal(logoutCount,1)

    assert.equal(
      submissions.length,
      scenario.recovery ? 2 : 1
    )

    assert.equal(
      requests.filter(r=>r.endpoint===prefix+'/quotes').length,
      1
    )

    assert.ok(requests.some(r=>r.endpoint===statusPath))

    assert.ok(requests.some(
      r=>r.endpoint.endsWith('/transactions')
    ))

    assert.equal(await page.evaluate(
      ()=>localStorage.length + sessionStorage.length
    ),0)

    assert.deepEqual(errors,[])

    return {
      id:scenario.id,
      status:'PASS',
      mode:'controlled-HTTPS',
      payment:scenario.kind,
      requests:requests.length,
      submissions:submissions.length,
      uniqueSubmissionKeys:new Set(
        submissions.map(s=>s.key)
      ).size,
      loginCount,
      logoutCount,
      browserErrors:errors.length,
      actualFinancialExecution:false,
    }
  } catch (error) {
    await page.screenshot({
      path:path.join(results,scenario.id+'-failure.png'),
      fullPage:true,
    }).catch(()=>{})

    return {
      id:scenario.id,
      status:'FAIL',
      error:error.message,
      routeErrors:errors,
      requests,
    }
  } finally {
    await context.close()
  }
}

;(async()=>{
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_EXECUTABLE,
    headless:true,
  })

  const records = []

  try {
    for (const scenario of scenarios) {
      console.log(`Executing ${scenario.id}: ${scenario.kind}`)

      const result = await execute(browser,scenario)

      records.push(result)
      console.log(JSON.stringify(result))
    }
  } finally {
    await browser.close()

    fs.writeFileSync(
      path.join(results,'journey-results.json'),
      JSON.stringify(records,null,2)+'\n'
    )
  }

  const passed = records.filter(r=>r.status==='PASS').length

  console.log(`Integrated journeys: ${passed}/${scenarios.length} PASS`)

  if (passed !== scenarios.length) process.exitCode=1
})().catch(error=>{
  console.error(error.message)
  process.exitCode=1
})

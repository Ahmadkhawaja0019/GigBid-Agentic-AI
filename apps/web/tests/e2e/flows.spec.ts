import {test,expect, type Page} from '@playwright/test'

const job={id:'j-101',title:'Build a React booking dashboard',description:'React TypeScript booking forms with FastAPI.',requirements:['React','TypeScript'],budget:680,connects:8,client_id:'c-101',screening_questions:[],timeline:'3 weeks',category:'web'}
const evidence={id:'web-01',title:'Booking Portal',text:'Built a React TypeScript portal.',source:'synthetic://case/web-01',date:'2026-05-07',skills:['React']}
const run={thread_id:'bid:reviewer:web_developer:j-101',status:'awaiting_approval',job,
  analyses:{risk:{score:0,flags:[],injected_instruction:false},fit:{score:1,evidence_by_requirement:{React:[evidence],TypeScript:[evidence]},missing:[]}},
  decision:{action:'bid',reasons:['Matches evidence']},price:{amount:612,connects:8,rationale:'90% of listed budget'},
  draft:{text:'Hello, I can build this.\nI built Booking Portal using React.',claims:[{sentence:'I built Booking Portal using React.',evidence_ids:['web-01'],status:'supported'}]},
  critique:{issues:[]},compliance:{allowed:true,reasons:[]},interrupts:[{kind:'proposal'}],events:[{node:'scout',status:'complete'}]}

async function mock(page:Page, degraded=false){
  await page.route('**/api/**',async route=>{
    const request=route.request(),url=new URL(request.url()),path=url.pathname.replace('/api','')
    if(!url.pathname.startsWith('/api/'))return route.continue()
    const body=(value:unknown,status=200)=>route.fulfill({status,contentType:'application/json',body:JSON.stringify(value)})
    if(path==='/auth/login')return body({token:'mock-token'})
    if(path==='/jobs'&&degraded)return body({detail:'Marketplace unavailable'},503)
    if(path==='/jobs')return body([job])
    if(path==='/analytics')return body({connects_balance:60,messages:0,reply_rate:null})
    if(path==='/messages')return body([])
    if(path==='/settings/memory')return body([])
    if(path.startsWith('/runs/')&&request.method()==='POST')return body(run)
    if(path.startsWith('/approvals/')){
      const input=request.postDataJSON()
      return body({...run,status:input.action==='approve'?'submitted':'rejected',interrupts:[],
                   approval:input})
    }
    return body({})
  })
}
async function login(page:Page){
  const errors:string[]=[]
  page.on('pageerror',error=>errors.push(error.message))
  page.on('console',message=>{if(message.type()==='error')errors.push(message.text())})
  const response=await page.goto('/')
  try { await expect(page.getByLabel('Username')).toBeVisible({timeout:5000}) }
  catch { throw new Error(`Expected login form at ${page.url()} (HTTP ${response?.status()}); HTML: ${(await page.locator('body').innerHTML()).slice(0,600)}; errors: ${errors.join(' | ')}`) }
  await page.getByLabel('Username').fill('reviewer')
  await page.getByLabel('Password').fill('private-demo-password')
  await page.getByRole('button',{name:/Sign in/}).click()
}
test('onboarding sign-in and persona choice',async({page})=>{
  await mock(page);await login(page)
  await expect(page.getByRole('heading',{name:'Job inbox'})).toBeVisible()
  await page.getByRole('button',{name:'Settings'}).click()
  await page.getByRole('combobox').selectOption('ai_engineer')
  await expect(page.getByRole('combobox')).toHaveValue('ai_engineer')
})
test('approve proposal after evidence review',async({page})=>{
  await mock(page);await login(page)
  await page.getByRole('button',{name:/Analyse job/}).click()
  await expect(page.locator('.evidence').filter({hasText:'Booking Portal'}).first()).toBeVisible()
  await page.getByRole('button',{name:/Review proposal/}).click()
  await expect(page.getByText('Evidence: web-01')).toBeVisible()
  await page.getByRole('button',{name:/Approve and submit/}).click()
  await expect(page.getByText('Current status: submitted')).toBeVisible()
})
test('reject proposal with reason',async({page})=>{
  await mock(page);await login(page)
  await page.getByRole('button',{name:/Analyse job/}).click()
  await page.getByRole('button',{name:/Review proposal/}).click()
  await page.getByPlaceholder('Required if rejecting').fill('Rate too low')
  await page.getByRole('button',{name:'Reject proposal'}).click()
  await expect(page.getByText('Current status: rejected')).toBeVisible()
})
test('edit draft before approving',async({page})=>{
  await mock(page);await login(page)
  await page.getByRole('button',{name:/Analyse job/}).click()
  await page.getByRole('button',{name:/Review proposal/}).click()
  await page.getByLabel('Proposal draft').fill('I can help with your React project.')
  await page.getByRole('button',{name:/Approve and submit/}).click()
  await expect(page.getByText('Current status: submitted')).toBeVisible()
})
test('marketplace unavailable banner',async({page})=>{
  await mock(page,true);await login(page)
  await expect(page.getByRole('alert')).toContainText('Marketplace unavailable. Please retry when it recovers.')
  await expect(page.getByRole('button',{name:'Retry'})).toBeVisible()
})

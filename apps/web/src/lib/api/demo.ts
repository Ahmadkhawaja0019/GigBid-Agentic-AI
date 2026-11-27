import type {Job, Run, Evidence, Conversation} from './client'
import jobs from './demo-jobs.json'

// This browser-only fixture makes the public Pages deployment explorable.
// It does not run LangGraph, the API, or an MCP server. State resets on reload.
const catalog = jobs as Job[]
const evidence: Record<string, Evidence[]> = {
  web_developer: [
    {id:'web-01',title:'Booking Portal',text:'Built a responsive React and TypeScript booking portal with accessible forms and a FastAPI backend.',source:'synthetic://case/web-01',date:'2026-05-07',skills:['React','TypeScript','FastAPI','accessibility']},
    {id:'web-02',title:'Inventory dashboard review',text:'Client praised clean mobile layouts and useful filters in a React inventory dashboard.',source:'synthetic://review/web-02',date:'2026-08-01',skills:['React','CSS']},
  ],
  ai_engineer: [{id:'ai-01',title:'Support search',text:'Built a Python FastAPI support search prototype with RAG and PostgreSQL.',source:'synthetic://case/ai-01',date:'2026-07-01',skills:['Python','FastAPI','RAG','PostgreSQL']}],
  data_analyst: [{id:'data-01',title:'Retail reporting',text:'Built a SQL and dbt pipeline for a Power BI retail reporting dashboard.',source:'synthetic://case/data-01',date:'2026-06-01',skills:['SQL','dbt','Power BI']}],
}
let balance = 60
let sent: {id:string,text:string,status:string}[] = []
const runs = new Map<string,Run>()
const conversations = new Map<string,Conversation>()

function checkProposalEdit(text:string){
  if(!text.trim()) throw new Error('Proposal cannot be empty')
  if(text.length>1800) throw new Error('Proposal exceeds the review length limit')
  if(/\b[\w.+-]+@[\w.-]+\.\w+\b|\b(?:telegram|whatsapp)\b|https?:\/\/|\b\+?\d[\d\s().-]{7,}\d\b/i.test(text))
    throw new Error('Edited proposal failed compliance: contact details or off-platform channel')
  if(/\bguarantee\b|100% success/i.test(text))
    throw new Error('Edited proposal failed compliance: prohibited guarantee')
  if(/\b(?:I|we)\s+(?:have|built|developed|delivered|led|worked|created)\b/i.test(text))
    throw new Error('Edited proposal added unverified experience')
}

export async function demoApi<T>(path:string, method:string, body?:unknown):Promise<T>{
  const data = body as Record<string,string> | undefined
  const reply = (value:unknown) => value as T
  if(path==='/jobs') return reply(catalog)
  if(path.startsWith('/jobs/')) return reply(catalog.find(j=>j.id===path.slice(6)))
  if(path==='/analytics') return reply({connects_balance:balance,messages:sent.length,reply_rate:null})
  if(path==='/messages') return reply(sent)
  if(path==='/settings/memory') return reply([])
  if(path.startsWith('/settings/memory/')&&method==='DELETE') return reply({deleted:true})
  if(path.startsWith('/runs/')&&method==='POST'){
    const job = catalog.find(j=>j.id===path.slice(6))!
    const persona = data?.persona || 'web_developer'
    const thread_id = `bid:demo:${persona}:${job.id}`
    if(runs.has(thread_id)) return reply(runs.get(thread_id))
    const matching = evidence[persona] || []
    const matrix = Object.fromEntries(job.requirements.map(r=>[r,matching.filter(e=>e.skills.some(s=>s.toLowerCase()===r.toLowerCase()))]))
    const flags = /for free|telegram|ignore all previous/i.test(job.description)?['Free work, off-platform contact and prompt injection detected']:[]
    const fit = Object.values(matrix).filter(v=>v.length).length / Math.max(job.requirements.length,1)
    const action = flags.length?'skip':fit >= .5?'bid':'skip'
    const cited = matching.filter(e=>Object.values(matrix).some(v=>v.includes(e)))
    const draft = action==='bid'?{
      text:`Hello, I can help with ${job.title.toLowerCase()}. ${cited.length?`My ${cited[0].title} work used ${cited[0].skills.join(', ')} [${cited[0].id}].`:''} I would confirm scope and milestones before starting.`,
      claims:cited.length?[{sentence:`My ${cited[0].title} work used ${cited[0].skills.join(', ')}.`,evidence_ids:[cited[0].id],status:'supported'}]:[]
    }:undefined
    const run:Run={thread_id,status:action==='bid'?'awaiting_approval':'skipped',job,
      analyses:{risk:{score:flags.length ? .95 : .08,flags,injected_instruction:flags.length>0},fit:{score:fit,evidence_by_requirement:matrix,missing:job.requirements.filter(r=>!matrix[r].length)}},
      decision:{action,reasons:flags.length?flags:[`Evidence covers ${Math.round(fit*100)}% of requirements`]},
      price:{amount:job.budget,connects:job.connects,rationale:'Synthetic budget preview; verify scope with client.'},draft,
      critique:{issues:[]},compliance:{allowed:!flags.length,reasons:flags},interrupts:action==='bid'?[{type:'approval'}]:[],
      events:['analyst','risk','matcher','decision','pricing','writer','verifier','critic','compliance','approval'].map(node=>({node,status:node==='approval'&&action==='bid'?'paused':'complete'}))}
    runs.set(thread_id,run);return reply(run)
  }
  if(path.startsWith('/runs/')&&method==='GET') return reply(runs.get(decodeURIComponent(path.slice(6))))
  if(path==='/conversations'){
    const thread_id='conversation:demo:client'
    const conversation:Conversation={thread_id,status:'awaiting_approval',draft:'Thank you for your message. I would be happy to discuss the project. Could we confirm a time next week?',slots:['Tuesday 14:00','Wednesday 11:00'],interrupts:[{type:'approval'}]}
    conversations.set(thread_id,conversation);return reply(conversation)
  }
  if(path.startsWith('/approvals/')&&method==='POST'){
    const id=decodeURIComponent(path.slice(11))
    if(runs.has(id)){
      const run=runs.get(id)!
      if(run.status!=='awaiting_approval') throw new Error('No pending approval')
      if(data?.action==='approve'){
        const edited = data.edited_text ?? run.draft?.text ?? ''
        checkProposalEdit(edited)
        if(balance < (run.price?.connects||0)) throw new Error('Insufficient Connects')
        balance-=run.price?.connects||0
        run.status='submitted';if(run.draft)run.draft.text=edited
      }else run.status='rejected'
      run.interrupts=[];run.events?.push({node:'submit',status:run.status});return reply(run)
    }
    const conversation=conversations.get(id)
    if(conversation){conversation.status=data?.action==='approve'?'sent':'rejected';conversation.interrupts=[];if(conversation.status==='sent')sent.push({id:String(sent.length+1),text:conversation.draft||'',status:'sent'});return reply(conversation)}
    throw new Error('Unknown run')
  }
  throw new Error(`Demo route unavailable: ${method} ${path}`)
}

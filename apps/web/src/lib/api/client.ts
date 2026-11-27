const BASE = import.meta.env.VITE_API_URL || '/api'
import {demoApi} from './demo'
export const DEMO = import.meta.env.VITE_DEMO === '1'
export type Job = {id:string,title:string,description:string,requirements:string[],budget:number,connects:number,client_id:string,screening_questions:string[],timeline:string,category:string}
export type Run = {thread_id:string,status:string,job?:Job,analyses?:{job_spec?:Job,risk?:{score:number,flags:string[],injected_instruction:boolean},fit?:{score:number,evidence_by_requirement:Record<string,Evidence[]>,missing:string[]}},decision?:{action:string,reasons:string[]},price?:{amount:number,connects:number,rationale:string},draft?:{text:string,claims:{sentence:string,evidence_ids:string[],status:string}[]},critique?:{issues:string[]},compliance?:{allowed:boolean,reasons:string[]},interrupts?:unknown[],events?:{node:string,status:string}[],error?:string}
export type Conversation = {thread_id:string,status?:string,draft?:string,slots?:string[],interrupts?:unknown[]}
export type Evidence = {id:string,title:string,text:string,source:string,date:string,skills:string[]}
let token = sessionStorage.getItem('gigbid_token') || ''
export function setToken(value:string){token=value;sessionStorage.setItem('gigbid_token',value)}
export function hasToken(){return DEMO || !!token}
export async function api<T>(path:string, method='GET', data?:unknown):Promise<T>{
  if(DEMO) return demoApi<T>(path,method,data)
  const response = await fetch(BASE+path,{method,headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},body:data===undefined?undefined:JSON.stringify(data)})
  if(!response.ok){let message='Request failed';try{const body=await response.json();message=body.detail||message}catch{}throw new Error(message)}
  return response.json()
}

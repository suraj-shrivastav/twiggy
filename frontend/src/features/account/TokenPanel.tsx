import {useState} from 'react'
import {Api,message} from '@/lib/api'
import type {TokenList} from '@/lib/generated/contracts'
import {Button} from '@/components/ui/button'
export function TokenPanel({api}:{api:Api}){
 const [list,setList]=useState<TokenList>(),[error,setError]=useState(''),[busy,setBusy]=useState(false)
 async function load(id?:string){
 setBusy(true);setError('')
 try{
 if(id)await api.request('/mcp-tokens/'+encodeURIComponent(id),'DELETE')
 setList(await api.request('/mcp-tokens'))
 }catch(e){setError(message(e))}finally{setBusy(false)}
 }
 return <section><Button variant="ghost" disabled={busy} onClick={()=>load()}>View external access</Button>
 {list?.tokens.length===0&&<small>No credentials issued.</small>}
 {list?.tokens.map(t=><div className="row" key={t.id}><small>…{t.id.slice(-6)} · Expires {new Date(t.expires_at).toLocaleDateString()}</small>{t.revoked_at?'Revoked':<Button variant="outline" disabled={busy} onClick={()=>load(t.id)}>Revoke</Button>}</div>)}
 {error&&<p role="alert">{error}</p>}</section>
}

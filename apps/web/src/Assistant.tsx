import { FeatureIcon } from './ApplicationShell';
import {useEffect,useRef,useState} from 'react';
import {ArrowLeft,Send,Sprout,LoaderCircle} from 'lucide-react';
import type {components} from './api-schema';
import FarmContext,{type FarmProps} from './FarmContext';
import WeatherOutlook from './WeatherOutlook';
type Answer=components['schemas']['ChatResult'];
type Turn={question:string;answer:Answer};
const suggestions=['আগামীকাল বৃষ্টি হলে কী করব?','টমেটো গাছে কখন পানি দেব?','শীতকালে টমেটোর যত্ন কীভাবে নেব?','টমেটোর পাতা হলুদ হচ্ছে কেন?'];
const time=(s?:string|null)=>s?new Date(s).toLocaleString('bn-BD',{timeZone:'Asia/Dhaka'}):'অজানা';
export default function Assistant({farm}:{farm:FarmProps}){
 const {district,crop,stage}=farm;
 const [context,setContext]=useState<Answer["context"]>(null);
 useEffect(()=>{setTurns([]);setContext(null);setError('');},[district,crop,stage]);
 const [question,setQuestion]=useState('');const [turns,setTurns]=useState<Turn[]>([]);const [loading,setLoading]=useState(false);const [error,setError]=useState('');const bottom=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(turns.length||loading)bottom.current?.scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});},[turns,loading]);
 async function send(e:React.FormEvent){
  e.preventDefault();if(!question.trim()||!district)return;
  const q=question.trim();setLoading(true);setError('');const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),25000);
  try{
   const response=await fetch('/api/v1/assistant',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q,district_id:district,crop,growth_stage:stage,context,history:turns.slice(-6).map(t=>t.question)}),signal:controller.signal});
   const body=await response.json();if(!response.ok)throw Error(body.error?.message_bn||'উত্তর পাওয়া যায়নি। আবার চেষ্টা করুন।');
   setTurns(old=>[...old.slice(-5),{question:q,answer:body}]);setContext(body.context);setQuestion('');
  }catch(e){setError(e instanceof Error&&e.name==='AbortError'?'সময় বেশি লাগছে। আবার চেষ্টা করুন।':e instanceof Error?e.message:'সংযোগ পাওয়া যায়নি।');}
  finally{clearTimeout(timer);setLoading(false);}
 }
 return <main id="main-content" className="app-main assistant-page" tabIndex={-1}><a className="page-return" href="#/weather"><ArrowLeft size={18} aria-hidden="true"/>আবহাওয়া ও যত্ন</a>
 <h1><FeatureIcon id="assistant"/>কৃষি সহায়ক</h1><p>কৃষি নিয়ে আপনার কোনো প্রশ্ন আছে? আবহাওয়া ও নির্ভরযোগ্য কৃষি তথ্যের ভিত্তিতে সহায়তা পাওয়ার জন্য বাংলায় প্রশ্ন করুন।</p>
 <FarmContext {...farm} prefix="chat-" disabled={loading}/> <p className="quiet">প্রশ্ন ও উত্তর এই পাতায় সাময়িক থাকে। সর্বশেষ ছয়টি প্রশ্নের প্রসঙ্গ রাখা হয়; নতুন আলাপ বা পাতা বন্ধ করলে মুছে যায়। কৃষি বিশেষজ্ঞের পর্যালোচনা বাকি।</p>
 <div className="suggestions">{(crop==='tomato'?suggestions:['আগামীকাল বৃষ্টি হলে কী করব?','সেচের আগে কী দেখব?','জমিতে পানি জমেছে কী করব?']).map(raw=>{const q=raw.replaceAll('টমেটো',farm.crops.find(c=>c.id===crop)?.label_bn||'ফসল');return <button type="button" disabled={loading} key={q} onClick={()=>setQuestion(q)}>{q}</button>;})}</div>
 <div className="conversation" aria-label="কথোপকথন">{turns.map((t,i)=><article className="chat-turn" key={i}><p className="farmer-question"><strong>আপনার প্রশ্ন</strong><br/>{t.question}</p><div className="chat-answer"><h2>কৃষি সহায়ক</h2><p>{t.answer.answer_bn}</p>
 {(['rain','temperature'].includes(t.answer.topic))&&<WeatherOutlook weather={t.answer.weather} district={farm.districts.find(d=>d.id===district)?.label_bn}/>}
 {(t.answer.advice || []).map(a=><div className="chat-action" key={a.id}><h3>{a.title_bn}</h3><p>{a.text_bn}</p><p className="applicability">{a.applicability_bn}</p>{a.source_ids.map(id=>{const source=(t.answer.sources||[]).find(s=>s.id===id);return source&&<a key={id} href={source.url} target="_blank" rel="noreferrer">{source.title}</a>;})}</div>)}
 {t.answer.clarification_bn&&<p className="clarification">{t.answer.clarification_bn}</p>}
 {(t.answer.sources || []).length>0&&<div className="chat-sources"><strong>তথ্যসূত্র</strong>{(t.answer.sources || []).map(s=><a key={s.id} href={s.url} target="_blank" rel="noreferrer">{s.title}</a>)}</div>}
 <p className="quiet">{t.answer.ai.message_bn}{t.answer.context_used?' আগের প্রশ্নের প্রসঙ্গ ব্যবহার হয়েছে।':''}</p></div></article>)}</div>
 <div ref={bottom}/>{loading&&<p role="status"><LoaderCircle className="spinner" size={18}/> তথ্যসূত্র দেখে উত্তর সাজানো হচ্ছে…</p>}
 {error&&<p className="error" role="alert">{error}</p>}
 <form onSubmit={send} className="chat-compose"><label htmlFor="chat-question">আপনার প্রশ্ন লিখুন</label><textarea id="chat-question" required minLength={2} maxLength={600} value={question} disabled={loading} onChange={e=>setQuestion(e.target.value)} rows={3}/><button className="submit" disabled={loading||!district||question.trim().length<2}>প্রশ্ন পাঠান <Send size={18}/></button></form>
 <button className="text-button" disabled={loading} onClick={()=>{setTurns([]);setContext(null);setQuestion('');setError('');}}>নতুন আলাপ শুরু করুন</button><p className="quiet">রোগ নিশ্চিত করা, কীটনাশকের মাত্রা বা সব কৃষি প্রশ্নের উত্তর এখানে পাওয়া যায় না। সমস্যা বাড়লে স্থানীয় কৃষি কর্মকর্তার সাহায্য নিন।</p>
 </main>;
}

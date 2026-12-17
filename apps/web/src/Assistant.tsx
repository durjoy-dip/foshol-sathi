import {VoiceNote} from './AdviceActions';
import {apiError} from './apiError';
import { FeatureIcon } from './ApplicationShell';
import {useEffect,useRef,useState} from 'react';
import {RotateCcw,ArrowLeft,Send,Mic,Square,Volume2,LoaderCircle} from 'lucide-react';
import {formatSpokenAnswer,useBanglaSpeech} from './useBanglaSpeech';
import type {components} from './api-schema';
import FarmContext,{type FarmProps} from './FarmContext';
import WeatherOutlook from './WeatherOutlook';
type Answer=components['schemas']['ChatResult'];
type Turn={id:number;question:string;answer:Answer};
const suggestions=['আগামীকাল বৃষ্টি হলে কী করব?','টমেটো গাছে কখন পানি দেব?','শীতকালে টমেটোর যত্ন কীভাবে নেব?','টমেটোর পাতা হলুদ হচ্ছে কেন?'];
export default function Assistant({farm}:{farm:FarmProps}){
 const {district,crop,stage}=farm;
 const cropLabel=farm.crops.find(c=>c.id===crop)?.label_bn;
 const districtLabel=farm.districts.find(d=>d.id===district)?.label_bn;
 const generation=useRef(0);const pending=useRef<AbortController|null>(null);
 const [pendingQuestion,setPendingQuestion]=useState('');
 const pendingRef=useRef<HTMLElement>(null);
 const latestTurnRef=useRef<HTMLElement>(null);
 const [context,setContext]=useState<Answer["context"]>(null);
 const pendingTopic=context?.topic||'';
 const confirmCrop=context?.requires_crop_confirmation;
 const choosePeriod=pendingTopic.startsWith('period_');
 const [question,setQuestion]=useState('');
 const speech=useBanglaSpeech(setQuestion);
 useEffect(()=>{speech.reset();generation.current++;pending.current?.abort();setLoading(false);setPendingQuestion('');setTurns([]);setContext(null);setQuestion('');setError('');},[district,crop,stage]);
 useEffect(()=>()=>{generation.current++;pending.current?.abort();},[]);
 const chooseMoisture=pendingTopic==='soil_confirmation'||(pendingTopic==='irrigation'&&context?.soil_moisture==='unknown');
 const [turns,setTurns]=useState<Turn[]>([]);const [loading,setLoading]=useState(false);const [error,setError]=useState('');
 const latest=turns.at(-1);
 // A seventh turn replaces the oldest one, so the list length can stay unchanged.
 useEffect(()=>{
   if(error)return;
   const target=pendingQuestion?pendingRef.current:latestTurnRef.current;
   if(!target)return;
   const frame=requestAnimationFrame(()=>target.scrollIntoView({
     block:'start',behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',
   }));
   return()=>cancelAnimationFrame(frame);
 },[pendingQuestion,latest?.id,error]);
 async function send(e:React.FormEvent){e.preventDefault();await ask(question);}
 async function ask(text:string){
  if(loading||speech.listening||!text.trim()||!district||!crop)return;
  speech.reset();
  const version=++generation.current;const q=text.trim();setPendingQuestion(q);setLoading(true);setError('');const controller=new AbortController();pending.current=controller;const timer=setTimeout(()=>controller.abort(),25000);
  try{
   const response=await fetch('/api/v1/assistant',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q,district_id:district,crop,growth_stage:stage,context,history:turns.slice(-6).map(t=>t.question)}),signal:controller.signal});
   if(!response.ok){
    const message=await apiError(response,'উত্তর পাওয়া যায়নি। আবার চেষ্টা করুন।');
    if(version===generation.current)setError(message);
    return;
   }
   const body=await response.json();
   if(version!==generation.current)return;
   setTurns(old=>[...old.slice(-5),{id:version,question:q,answer:body}]);setContext(body.context);setQuestion('');
  }catch(e){if(version===generation.current)setError(e instanceof Error&&e.name==='AbortError'?'সময় বেশি লাগছে। আবার চেষ্টা করুন।':'সংযোগ পাওয়া যায়নি। আবার চেষ্টা করুন।');}
  finally{clearTimeout(timer);if(version===generation.current){setLoading(false);setPendingQuestion('');}}
 }
 return <main id="main-content" className="app-main assistant-page" tabIndex={-1}><a className="page-return" href="#/weather"><ArrowLeft size={18} aria-hidden="true"/>আবহাওয়া ও যত্ন</a>
 <h1><FeatureIcon id="assistant"/>কৃষি সহায়ক</h1>
 {!speech.canRead&&<VoiceNote/>}
 <p>কৃষি নিয়ে আপনার কোনো প্রশ্ন আছে? আবহাওয়া ও নির্ভরযোগ্য কৃষি তথ্যের ভিত্তিতে সহায়তা পাওয়ার জন্য বাংলায় প্রশ্ন করুন।</p>
 <FarmContext {...farm} prefix="chat-" disabled={loading}/> <p className="quiet">প্রশ্ন ও উত্তর এই পাতায় সাময়িক থাকে। সর্বশেষ ছয়টি প্রশ্নের প্রসঙ্গ রাখা হয়; নতুন আলাপ বা পাতা বন্ধ করলে মুছে যায়। কৃষি বিশেষজ্ঞের পর্যালোচনা বাকি।</p>
 <div className="suggestions">{(crop==='tomato'?suggestions:['আগামীকাল বৃষ্টি হলে কী করব?','সেচের আগে কী দেখব?','জমিতে পানি জমেছে কী করব?']).map(raw=>{const q=raw.replaceAll('টমেটো',farm.crops.find(c=>c.id===crop)?.label_bn||'ফসল');return <button type="button" disabled={loading||speech.listening||!district||!crop} key={q} onClick={()=>void ask(q)}>{q}</button>;})}</div>
 <div className="conversation" aria-label="কথোপকথন">{turns.map(t=><article className="chat-turn" ref={t===latest?latestTurnRef:null} key={t.id}><p className="farmer-question"><strong>আপনার প্রশ্ন</strong><br/>{t.question}</p><div className="chat-answer"><div className="speech-row">
   <h2>কৃষি সহায়ক</h2>
   {speech.canRead && <button type="button" className="speech-control" disabled={speech.listening}
     aria-pressed={speech.reading===t.id}
     onClick={()=>speech.read(t.id, formatSpokenAnswer(t,districtLabel))}>
     {speech.reading===t.id ? <><Square size={18} aria-hidden="true"/>থামান</> : <><Volume2 size={18} aria-hidden="true"/>উত্তর শুনুন</>}
   </button>}
 </div>
 <div id={'answer-'+t.id}><p>{t.answer.answer_bn}</p>
 {(['rain','temperature'].includes(t.answer.topic))&&<WeatherOutlook compact weather={t.answer.weather} district={districtLabel}/>}
 {(t.answer.advice || []).map(a=><div className="chat-action" key={a.id}><h3>{a.title_bn}</h3><p>{a.text_bn}</p><p className="applicability">{a.applicability_bn}</p>{a.source_ids.map(id=>{const source=(t.answer.sources||[]).find(s=>s.id===id);return source&&<a key={id} href={source.url} target="_blank" rel="noreferrer">{source.title}</a>;})}</div>)}
 {t.answer.clarification_bn&&<p className="clarification">{t.answer.clarification_bn}</p>}
 </div>
 {(t.answer.sources || []).length>0&&<div className="chat-sources"><strong>তথ্যসূত্র</strong>{(t.answer.sources || []).map(s=><a key={s.id} href={s.url} target="_blank" rel="noreferrer">{s.title}</a>)}</div>}
 <p className="quiet">{t.answer.ai.message_bn}{t.answer.context_used?' আগের প্রশ্নের প্রসঙ্গ ব্যবহার হয়েছে।':''}</p></div></article>)}</div>
 {cropLabel&&(confirmCrop||choosePeriod||chooseMoisture||latest?.answer.status==='clarify'||latest?.answer.topic==='symptom')&&<div className="suggestions" aria-label="উত্তর নিশ্চিত করুন">
 {confirmCrop&&<button type="button" disabled={loading||speech.listening} onClick={()=>void ask('নির্বাচিত ফসল '+cropLabel)}>{cropLabel} নিশ্চিত করুন</button>}
 {choosePeriod&&['আগামীকাল','সাধারণ পূর্বাভাস দিন'].map(period=><button type="button" disabled={loading||speech.listening} key={period} onClick={()=>void ask(cropLabel+' '+period)}>{cropLabel} · {period}</button>)}
 {chooseMoisture&&['মাটি এখন শুকনো','মাটি এখন ভেজা'].map(state=><button type="button" disabled={loading||speech.listening} key={state} onClick={()=>void ask(cropLabel+' '+state)}>{cropLabel} · {state}</button>)}
 <a href="#/weather">আবহাওয়া ও যত্ন পাতায় যান</a>
 <a href="#/inputs">সার ও বালাই ব্যবস্থাপনা পাতায় যান</a>
 <a href="#/health">ফসলের স্বাস্থ্য পাতায় যান</a>
 </div>}
 <article ref={pendingRef} className="chat-pending" hidden={!loading}><p className="farmer-question"><strong>আপনার প্রশ্ন</strong><br/>{pendingQuestion}</p><p role="status"><LoaderCircle className="spinner" size={18}/> তথ্যসূত্র দেখে উত্তর সাজানো হচ্ছে…</p></article>
 {error&&<p className="error" role="alert">{error}</p>}
 <form onSubmit={send} className="chat-compose">
   <div className="speech-row">
     <label htmlFor="chat-question">আপনার প্রশ্ন লিখুন</label>
     {speech.canListen && <button type="button" className="speech-control" disabled={loading}
       aria-pressed={speech.listening} aria-controls="chat-question" aria-describedby="speech-note"
       onClick={()=>speech.toggleMic(question)}>
       {speech.listening ? <><Square size={18} aria-hidden="true"/>শোনা বন্ধ করুন</> : <><Mic size={18} aria-hidden="true"/>কণ্ঠে প্রশ্ন করুন</>}
     </button>}
   </div>
   <textarea id="chat-question" required minLength={2} maxLength={600} value={question}
     disabled={loading} onChange={e=>{if(speech.listening)speech.reset();setQuestion(e.target.value);}} rows={3}/>
   <p className="speech-status" role="status" aria-live="polite">{speech.status}</p>
   {speech.canListen && <p id="speech-note" className="quiet">ব্রাউজার কথা বুঝতে অন্য সেবায় আপনার কণ্ঠ পাঠাতে পারে। ফসলসাথী শুধু পাঠানো লেখা পায়।</p>}
   <button className="submit" aria-busy={loading} disabled={loading||speech.listening||!district||!crop||question.trim().length<2}>প্রশ্ন পাঠান <Send size={18}/></button>
 </form>
 <button type="button" className="secondary-action chat-reset" disabled={loading} onClick={()=>{speech.reset();setTurns([]);setContext(null);setQuestion('');setError('');requestAnimationFrame(()=>document.getElementById('chat-question')?.focus());}}><RotateCcw size={18} strokeWidth={1.5} aria-hidden="true"/>নতুন আলাপ শুরু করুন</button><p className="quiet">রোগ নিশ্চিত করা, কীটনাশকের মাত্রা বা সব কৃষি প্রশ্নের উত্তর এখানে পাওয়া যায় না। সমস্যা বাড়লে স্থানীয় কৃষি কর্মকর্তার সাহায্য নিন।</p>
 </main>;
}

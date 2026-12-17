import {CallCenter,ReadAloud} from './AdviceActions';
import {apiError} from './apiError';
import { FeatureIcon } from './ApplicationShell';
import {useEffect,useRef,useState} from 'react';
import {Check} from 'lucide-react';
import FarmContext,{type FarmProps} from './FarmContext';
import calendarRecords from '../../../content/regional_calendars.json';
import type {components} from './api-schema';
type Observation=components['schemas']['HealthOption'];
type Health=components['schemas']['HealthResult'];
type Calendar={crop:string;district_id:string;status:string;calendar:null|{region_bn:string;period_bn:string;stages_bn:string[];source_url:string;source_title:string;review_status:string}};
export function supportsCalendar(crop:string,district:string) {
  return calendarRecords.some(record=>record.crop===crop&&record.district_ids.includes(district));
}

export default function Supporting({mode,farm}:{mode:'calendar'|'health';farm:FarmProps;symptoms?:{id:string;label_bn:string}[]}){
 const resultHeading=useRef<HTMLHeadingElement>(null);
 const [contextStage,setContextStage]=useState('');
 const healthStage=contextStage||'unknown';
 const allowedDistricts=new Set(calendarRecords.filter(r=>r.crop===farm.crop).flatMap(r=>r.district_ids));
 const availableDistricts=farm.districts.filter(d=>allowedDistricts.has(d.id));
 useEffect(()=>{if(mode==='calendar'&&farm.district&&!allowedDistricts.has(farm.district))farm.onDistrict('');},[mode,farm.crop,farm.district]);
 useEffect(()=>{setContextStage('');},[farm.crop]);
 const [options,setOptions]=useState<Observation[]>([]);const [selected,setSelected]=useState<string[]>([]);const [result,setResult]=useState<Health|null>(null);const [calendar,setCalendar]=useState<Calendar|null>(null);const [busy,setBusy]=useState(false);const [error,setError]=useState('');const [retry,setRetry]=useState(0);
 const [answers,setAnswers]=useState<Record<string,string>>({});
 const questions = new Map(options.filter(option=>selected.includes(option.id))
   .flatMap(option=>option.triage_questions ?? []).map(question=>[question.id,question]));
 const [submitFailed,setSubmitFailed]=useState(false);
 useEffect(()=>{let alive=true;const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),8000);setSelected([]);setAnswers({});setResult(null);setCalendar(null);setOptions([]);setError('');setSubmitFailed(false);setBusy(true);
 const path=!farm.crop?null:mode==='health'?`/api/v1/crop-health/options?crop=${farm.crop}&growth_stage=unknown`:farm.district?`/api/v1/regional-calendar/${farm.crop}?district_id=${farm.district}`:null;
 if(!path){setBusy(false);clearTimeout(timer);return()=>controller.abort();}
 fetch(path,{signal:controller.signal}).then(r=>{if(!r.ok)throw Error();return r.json();}).then(b=>{if(!controller.signal.aborted){if(mode==='health')setOptions(b.symptoms);else setCalendar(b);}}).catch(()=>{if(alive)setError('তথ্য পাওয়া যায়নি বা সময় বেশি লাগছে। আবার চেষ্টা করুন।');}).finally(()=>{clearTimeout(timer);if(alive)setBusy(false);});
 return()=>{alive=false;clearTimeout(timer);controller.abort();};},[mode,farm.crop,mode==='calendar'?farm.district:null,retry]);
 useEffect(()=>{if(!result||result.crop!==farm.crop)return;const frame=requestAnimationFrame(()=>{resultHeading.current?.scrollIntoView({block:'start',behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});resultHeading.current?.focus({preventScroll:true});});return()=>cancelAnimationFrame(frame);},[result,farm.crop]);
 const visibleCalendar=calendar?.crop===farm.crop&&calendar?.district_id===farm.district?calendar:null;
 const needsStage=selected.some(id=>options.find(o=>o.id===id)?.stages[0]!=='*')||(farm.crop==='aman'&&selected.includes('waterlogged'));
 const incompatible=selected.some(id=>{const r=options.find(o=>o.id===id);return r&&!r.stages.includes('*')&&!r.stages.includes(healthStage);});
 async function submitHealth() {
  if(busy||!farm.crop||!selected.length||(needsStage&&!contextStage)||incompatible)return;
  setBusy(true);setError('');setSubmitFailed(false);
  const controller=new AbortController();
  const fallback='সতর্কতা পাওয়া যায়নি। সংযোগ দেখে আবার চেষ্টা করুন।';
  const timer=setTimeout(()=>controller.abort(),8000);
  try {
   const response=await fetch('/api/v1/crop-health',{
    method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({
      crop:farm.crop,growth_stage:needsStage?healthStage:'unknown',symptoms:selected,
      context_answers:Object.keys(answers).length ? answers : undefined
    }),
    signal:controller.signal
   });
   if(!response.ok){
    setError(await apiError(response,fallback));
    setSubmitFailed(true);
    return;
   }
   setResult(await response.json());
  }catch{
   setSubmitFailed(true);
   setError(fallback);
  }finally{
   clearTimeout(timer);setBusy(false);
  }
 }
 function clearSubmitError() {
  if(submitFailed){setSubmitFailed(false);setError('');}
 }
 const disclosure='এটি আপনার বলা লক্ষণভিত্তিক প্রাথমিক নির্দেশনা। নিশ্চিত রোগ নির্ণয় নয়।';
 const escalations=[...new Set(result?.guidance.map(a=>a.escalation_bn))];
 return <main id="main-content" className="app-main assistant-page" tabIndex={-1}><a className="page-return" href="#/weather">আবহাওয়া ও যত্ন</a><h1><FeatureIcon id={mode==='calendar'?'calendar':'health'}/>{mode==='calendar'?'ফসলের ক্যালেন্ডার':'ফসলের স্বাস্থ্য'}</h1><FarmContext {...farm} key={mode==='calendar'?farm.crop:mode} districts={mode==='calendar'?availableDistricts:farm.districts} cropFirst={mode==='calendar'} districtHint={mode==='calendar'?'যাচাইকৃত আঞ্চলিক পঞ্জিকা আছে—শুধু এমন জেলাগুলো দেখানো হচ্ছে।':undefined} hideDistrict={mode==='health'} hideStage disabled={busy}/>
 {error&&<p role="alert">{error} <button type="button" onClick={()=>submitFailed?void submitHealth():setRetry(v=>v+1)}>আবার চেষ্টা করুন</button></p>}
 {mode==='calendar'?<section className="form-card" aria-live="polite">{!farm.crop?<p>আপনার ফসল বেছে নিন।</p>:!farm.district?<p>আপনার জেলা বেছে নিন।</p>:busy?<p role="status">আঞ্চলিক পঞ্জিকা দেখা হচ্ছে…</p>:visibleCalendar?.calendar?<><h2>{farm.districts.find(d=>d.id===farm.district)?.label_bn} · {visibleCalendar.calendar.region_bn} অঞ্চল</h2><h3>{farm.crops.find(c=>c.id===farm.crop)?.label_bn}</h3><div className="calendar-period"><span>পঞ্জিকার সময়কাল</span><strong>{visibleCalendar.calendar.period_bn}</strong></div><ol>{visibleCalendar.calendar.stages_bn.map(s=><li key={s}>{s}</li>)}</ol><p>মাসের পরিসর পুরো আঞ্চলিক পঞ্জিকার; প্রতিটি ধাপের নির্দিষ্ট তারিখ নয়। জাত ও রোপণের সময় অনুযায়ী জমির ধাপ আলাদা হতে পারে। আবহাওয়া ও মাঠের অবস্থা মিলিয়ে স্থানীয় কৃষি কর্মকর্তার পরামর্শ নিন।</p><a href={visibleCalendar.calendar.source_url} target="_blank" rel="noreferrer">{visibleCalendar.calendar.source_title} · মূল নথি</a><p className="quiet">{visibleCalendar.calendar.review_status}</p></>:visibleCalendar?.status==='unsupported'?<><h2>এই জেলা ও ফসলের যাচাইকৃত আঞ্চলিক পঞ্জিকা এখন নেই</h2><p>অন্য অঞ্চলের পঞ্জিকা আপনার জেলার নামে দেখানো হচ্ছে না।</p><a href={`https://www.bamis.gov.bd/en/calendar/1/${farm.crop==='aman'?'74':farm.crop==='potato'?'52':'13'}/`} target="_blank" rel="noreferrer">BAMIS-এর মূল আঞ্চলিক পঞ্জিকা খুঁজুন</a></>:null}</section>:<form onSubmit={e=>{e.preventDefault();void submitHealth();}}><p>ফসল বেছে নিয়ে যা দেখছেন তা জানান। একাধিক লক্ষণ বেছে নিতে পারেন।</p><fieldset disabled={busy||!farm.crop}><legend>আপনি কী দেখছেন? একাধিক লক্ষণ বেছে নিতে পারেন</legend><div className="symptoms">{options.map(s=><label className={`symptom ${selected.includes(s.id)?'selected':''}`} key={s.id}><input type="checkbox" checked={selected.includes(s.id)} onChange={()=>{clearSubmitError();setResult(null);setAnswers({});setSelected(old=>s.id==='unsure'?(old.includes(s.id)?[]:['unsure']):old.includes(s.id)?old.filter(x=>x!==s.id):[...old.filter(x=>x!=='unsure'),s.id]);}}/><span className="check-box" aria-hidden="true">{selected.includes(s.id)&&<Check size={16}/>}</span>{s.label_bn}</label>)}</div></fieldset>{needsStage&&<div className="health-context"><label htmlFor="health-context-stage">এই পর্যবেক্ষণের জন্য ফসলের ধাপ জানান</label><select id="health-context-stage" value={contextStage} disabled={busy} onChange={e=>{clearSubmitError();setAnswers({});setContextStage(e.target.value);setResult(null);}}><option value="">ধাপ বেছে নিন</option>{Object.entries(farm.crops.find(c=>c.id===farm.crop)?.stages||{}).map(([id,label])=><option key={id} value={id}>{label}</option>)}</select>{contextStage==='unknown'&&<p>ধাপ নিশ্চিত নয়; ধাপভিত্তিক সিদ্ধান্ত দেওয়া হবে না। সাধারণ পর্যবেক্ষণ ও সতর্কতা দেখুন।</p>}{incompatible&&<p role="alert">এই ধাপে নির্বাচিত পর্যবেক্ষণটি প্রযোজ্য নয়। ধাপ বা লক্ষণ যাচাই করুন।</p>}</div>}
 <section className="triage-questions" aria-live="polite">
   {questions.size>0 && <>
     <h2>আরও কিছু তথ্য দিন <span>ঐচ্ছিক</span></h2>
     <p>যতটুকু জানেন বেছে নিন। উত্তর মুছতে আবার চাপুন।</p>
     {Array.from(questions.values(), question=>
       <fieldset key={question.id} disabled={busy}>
         <legend>{question.label_bn}</legend>
         <div className="triage-choices">
           {Object.entries(question.choices).map(([id,label])=>
             <button type="button" key={id} aria-pressed={answers[question.id]===id}
               onClick={()=>{
                 clearSubmitError();
                 setResult(null);
                 const next={...answers};
                 if(next[question.id]===id) delete next[question.id];
                 else next[question.id]=id;
                 setAnswers(next);
               }}>
               {answers[question.id]===id && <Check size={18} aria-hidden="true"/>}
               {label}
             </button>
           )}
         </div>
       </fieldset>
     )}
   </>}
 </section>
 <button className="submit" aria-busy={busy} disabled={busy||!selected.length||(needsStage&&!contextStage)||incompatible}>
   {busy?'তথ্য সাজানো হচ্ছে…':'সতর্কতা দেখুন'}
 </button>
 {result&&result.crop===farm.crop&&<section className="health-results" aria-live="polite">
   <h2 ref={resultHeading} tabIndex={-1} className="health-result-heading">আপনার করণীয় ও সতর্কতা</h2>
   {!busy&&<ReadAloud parts={[
     farm.crops.find(c=>c.id===result.crop)?.label_bn,disclosure,result.triage_label_bn,result.context_summary_bn,result.action_bn,...result.context_notes_bn,
     result.triage_level==='escalate'?result.escalation_bn:null,
     needsStage&&contextStage!=='unknown'?result.stage_note_bn:null,
     ...result.guidance.flatMap(a=>[a.label_bn,a.observe_bn,a.action_bn!==result.action_bn?a.action_bn:null]),
     ...escalations,
   ]}/>}
   <p className="health-disclosure">{disclosure}</p>
   <div className="triage-result" data-level={result.triage_level}>
     <h3>{result.triage_label_bn}</h3>
     {result.context_summary_bn&&<p className="quiet">{result.context_summary_bn}</p>}
     <p>{result.action_bn}</p>
     {result.context_notes_bn.map(note=><p key={note}>{note}</p>)}
     {result.triage_level==='escalate'&&<p>{result.escalation_bn}</p>}
   </div>
   {needsStage&&contextStage!=='unknown'&&<p>{result.stage_note_bn}</p>}
   {result.guidance.map(a=><article className="health-guidance" key={a.id}>
     <h3>{a.label_bn}</h3>
     <p><strong>যা দেখবেন </strong>{a.observe_bn}</p>
     {result.action_bn!==a.action_bn&&<p><strong>সতর্কতা </strong>{a.action_bn}</p>}
     {a.source_ids.map(id=>{
       const source=result.sources.find(s=>s.id===id);
       return source&&<p key={id}><a href={source.url} target="_blank" rel="noreferrer">{source.title}</a></p>;
     })}
   </article>)}
   <section className="health-escalation">
     <h3>কখন সহায়তা নেবেন</h3>
     {escalations.map(t=><p key={t}>{t}</p>)}
     <CallCenter/>
   </section>
   <p className="quiet">উৎসভিত্তিক নির্দেশনা। কৃষি বিশেষজ্ঞের পর্যালোচনা বাকি।</p>
 </section>}
 </form>}</main>;
}

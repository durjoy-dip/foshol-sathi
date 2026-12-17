import {ReadAloud} from './AdviceActions';
import {spokenForecast} from './useBanglaSpeech';
import {apiError} from './apiError';
import {useFeatureFarm} from './useFeatureFarm';
import { FeatureIcon } from './ApplicationShell';
import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { ArrowRight, ArrowLeft, Check, LoaderCircle, Sprout, ShieldCheck, BookOpen, ExternalLink, CircleHelp } from 'lucide-react';
import '@fontsource/noto-sans-bengali/400.css';
import '@fontsource/noto-sans-bengali/500.css';
import '@fontsource/noto-sans-bengali/600.css';
import './style.css';
import './identity.css';
import ApplicationShell from './ApplicationShell';
import { HomeHero, FeatureOverview } from './HomeSections';
import Assistant from './Assistant';
import FarmContext, {type Crop, type CropId, type FarmProps} from './FarmContext';
import WeatherOutlook from './WeatherOutlook';
import Supporting, {supportsCalendar} from './Supporting';
import FertilizerIPM from './FertilizerIPM';
import DiseaseLibrary from './DiseaseLibrary';
import type { components } from './api-schema';
type Result = components['schemas']['Result'];
type Options = {
    crops: Crop[];
    symptoms: {
        id: string;
        label_bn: string;
    }[];
    districts: {
        id: string;
        label_bn: string;
    }[];
};
const bangla = (n: number) => n.toLocaleString('bn-BD');
class ApiError extends Error {
}
const DocsPortal=React.lazy(()=>import('./DocsPortal'));
function App() {
    const [hash,setView]=useState(window.location.hash);
    const docs=hash==='#/docs'||(!hash&&window.location.pathname==='/docs');
    const view=hash==='#care'||hash.startsWith('#source-')||hash==='#how'?'#/weather':hash;
    useEffect(()=>{const change=()=>setView(window.location.hash);window.addEventListener("hashchange",change);return()=>window.removeEventListener("hashchange",change);},[]);
    useEffect(()=>{if(hash==='#care'){const frame=requestAnimationFrame(()=>{const care=document.getElementById('care');care?.scrollIntoView({block:'start'});care?.focus({preventScroll:true});});return()=>cancelAnimationFrame(frame);}},[hash]);
    const [options, setOptions] = useState<Options | null>(null);
    const [selected, setSelected] = useState<string[]>([]);
    const [district, setDistrict] = useState('');
    const [crop,setCrop]=useState<CropId|''>('');
    const [stage,setStage]=useState('unknown');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<Result | null>(null);
    const [submitted,setSubmitted]=useState<{district:string;crop:CropId|'';stage:string;selected:string[]}|null>(null);
    const pending=useRef<AbortController|null>(null);
    const resultRef = useRef<HTMLElement>(null);
    const weatherReader = useRef<{stop:()=>void}>(null);
    const contextVersion = useRef(0);
    const [retry, setRetry] = useState(0);
    // Keep the last complete pair separate. Choosing a crop in the library
    // must never associate it with a district from a different feature.
    const [lastPair,setLastPair]=useState<{crop:CropId;district:string;view:string}>();
    const [lastCrop,setLastCrop]=useState<{crop:CropId;view:string}>();
    function withPrevious(farm:FarmProps):FarmProps {
        const cropOnly=view==='#/health'||view==='#/reference';
        const validPair=(crop:CropId,district:string)=>view!=='#/calendar'||supportsCalendar(crop,district);
        const last=cropOnly?lastCrop:lastPair;
        const location=lastPair&&validPair(lastPair.crop,lastPair.district)
            ? options?.districts.find(d=>d.id===lastPair.district) : undefined;
        function remember(crop:CropId|'',district:string) {
            if(!crop)return;
            setLastCrop({crop,view});
            if(district&&validPair(crop,district))setLastPair({crop,district,view});
        }
        return {
            ...farm,
            previous:last&&last.view!==view ? {crop:last.crop,district:cropOnly?undefined:location} : undefined,
            onCrop:value=>{farm.onCrop(value);remember(value,farm.district);},
            onDistrict:value=>{farm.onDistrict(value);if(value)remember(farm.crop,value);},
        };
    }
    const inputsFarm=useFeatureFarm(options);
    const assistantFarm=useFeatureFarm(options);const healthFarm=useFeatureFarm(options);const calendarFarm=useFeatureFarm(options);const referenceFarm=useFeatureFarm(options);
    useEffect(() => { if(docs)return; const controller = new AbortController(); const timeout = setTimeout(() => controller.abort(), 8000); fetch('/api/v1/options', { signal: controller.signal }).then(r => { if (!r.ok)
        throw Error(); return r.json(); }).then(data=>{if(!Array.isArray(data.crops))throw Error("Incompatible API");setOptions(data);}).catch(e => { if (!options)
        setError('সেবার সঙ্গে সংযোগ হচ্ছে না। আবার সংযোগের চেষ্টা করুন।'); }).finally(() => clearTimeout(timeout)); return () => { clearTimeout(timeout); controller.abort(); }; }, [retry,docs]);
    useEffect(() => { if (result) {
        resultRef.current?.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
        resultRef.current?.focus({ preventScroll: true });
    } }, [result]);
    function invalidate(){contextVersion.current++;pending.current?.abort();setLoading(false);setError('');}
    function choose(id: string) { invalidate(); setSelected(old => id === 'unsure' ? old.includes(id) ? [] : [id] : old.includes(id) ? old.filter(x => x !== id) : [...old.filter(x => x !== 'unsure'), id]); }
    async function submit(e: React.FormEvent) {
        e.preventDefault();
        setError('');
        if (!district || !crop) {
            setError('আপনার জেলা ও ফসল বেছে নিন।');
            return;
        }
        setLoading(true);
        pending.current?.abort();
        const version=++contextVersion.current;
        const snapshot={district,crop,stage,selected:[...selected]};
        const controller = new AbortController();
        pending.current=controller;
        const timer = setTimeout(() => controller.abort(), 30000);
        try {
            const data = new FormData();
            data.set('crop', crop);
            data.set('growth_stage',stage);
            data.set('symptoms', JSON.stringify(selected));
            if (district)
                data.set('district_id', district);
            const response = await fetch('/api/v1/analyze', { method: 'POST', body: data, signal: controller.signal });
            if (!response.ok)
                throw new ApiError(await apiError(response, 'পরামর্শ পাওয়া যায়নি। আবার চেষ্টা করুন।'));
            const body = await response.json();
            if(version===contextVersion.current){setResult(body);setSubmitted(snapshot);}
        }
        catch (err) {
            if(version===contextVersion.current)setError(err instanceof Error ? (err.name === 'AbortError' ? 'সময় বেশি লাগছে। সংযোগ যাচাই করে আবার চেষ্টা করুন।' : err instanceof ApiError ? err.message : "সংযোগ বিচ্ছিন্ন হয়েছে। আবার চেষ্টা করুন।") : 'সংযোগ বিচ্ছিন্ন হয়েছে। আবার চেষ্টা করুন।');
        }
        finally {
            clearTimeout(timer);
            if(version===contextVersion.current)setLoading(false);
        }
    }
    const adviceGroups = result ? (['now','prepare','watch'] as const).map(group => ({
        group,
        cards: result.advice.filter(card => (card.group || 'watch') === group),
    })) : [];
    const stale=submitted && (district!==submitted.district||crop!==submitted.crop||stage!==submitted.stage||JSON.stringify(selected)!==JSON.stringify(submitted.selected));
    const readingOrder = adviceGroups.flatMap(({cards}) => cards);
    const farm={district,onDistrict:(v:string)=>{invalidate();setDistrict(v);},crop,onCrop:(v:CropId|'')=>{invalidate();setCrop(v);setStage('unknown');setSelected([]);},stage,onStage:(v:string)=>{invalidate();setStage(v);},crops:options?.crops||[],districts:options?.districts||[]};
    if(docs) return <ApplicationShell active="docs"><main id="main-content" className="app-main portal" lang="en" tabIndex={-1}>
      <React.Suspense fallback={<p role="status">Loading Live Docs…</p>}><DocsPortal/></React.Suspense>
    </main></ApplicationShell>;
    if(!options && error) return <ApplicationShell active={view === "#/inputs" ? "inputs" : view === "#/assistant" ? "assistant" : view === "#/health" ? "health" : view === "#/calendar" ? "calendar" : view === "#/reference" ? "reference" : view === "#/weather" ? "climate" : "home"}><main id="main-content" className="app-main" tabIndex={-1}><h1>ফসলসাথী</h1><p role="alert">{error}</p><button className="submit" onClick={()=>{setError('');setRetry(x=>x+1);}}>আবার সংযোগ করুন</button></main></ApplicationShell>;
    if(view === "#/inputs") return <ApplicationShell active="inputs"><FertilizerIPM farm={withPrevious(inputsFarm)}/></ApplicationShell>;
    if(view === "#/reference") return <ApplicationShell active="reference"><DiseaseLibrary farm={withPrevious(referenceFarm)}/></ApplicationShell>;
    if(view === "#/assistant") return <ApplicationShell active="assistant"><Assistant farm={withPrevious(assistantFarm)}/></ApplicationShell>;
    if(view === "#/calendar" || view === "#/health") return <ApplicationShell active={view === "#/calendar"?'calendar':'health'}><Supporting key={view} mode={view === "#/calendar"?'calendar':'health'} farm={withPrevious(view==='#/calendar'?calendarFarm:healthFarm)} symptoms={options?.symptoms||[]}/></ApplicationShell>;
    if(view !== '#/weather') return <ApplicationShell active="home"><main id="main-content" className="app-main landing-page" tabIndex={-1}><HomeHero crops={options?.crops||[]}/><FeatureOverview/>  <section className="bottom-note"><ShieldCheck size={22}/><p>অতিরিক্ত দাবি নয়, তথ্যের ভিত্তিতে পাশে থাকা।<span>ফসলসাথী এখন পরীক্ষামূলক পরামর্শ সেবা। কৃষি বিশেষজ্ঞের বিকল্প নয়।</span></p></section></main></ApplicationShell>;
    return <ApplicationShell active="climate"><main id="main-content" className="app-main homepage weather-page" tabIndex={-1}>
  <h1><FeatureIcon id="climate"/>আবহাওয়া ও ফসলের যত্ন</h1>
  <section className="advisory-layout" aria-label="আবহাওয়াভিত্তিক যত্ন শুরু করুন">
  <aside className="advisory-introduction" id="how"><p className="section-kicker">আপনার জমির প্রসঙ্গ</p><h2>জেলা থেকে শুরু,<br/>যত্নে সঠিক প্রসঙ্গ</h2><p>ফসল ও বৃদ্ধির ধাপ মিলিয়ে করণীয় দেখুন। গাছের সমস্যা জানানো ঐচ্ছিক—লক্ষণ না দিলেও শুরু করতে পারবেন।</p><ol className="care-steps"><li><span>০১</span><div><strong>আপনার জেলা বেছে নিন</strong><p>পূর্বাভাস জেলার রেফারেন্স স্থানের, মাঠের সরাসরি মাপ নয়।</p></div></li><li><span>০২</span><div><strong>ফসল ও বৃদ্ধির ধাপ জানান</strong><p>নিশ্চিত না হলে ‘জানি না’ বেছে নিন।</p></div></li><li><span>০৩</span><div><strong>সূত্রসহ করণীয় পড়ুন</strong><p>পূর্বাভাস, প্রযোজ্যতা ও সীমাবদ্ধতা মিলিয়ে দেখুন।</p></div></li></ol></aside>
  <section id="care" tabIndex={-1} className="form-card" aria-labelledby="form-heading"><div className="card-heading"><div><span className="small-label">ফসলের আগাম যত্ন</span><h2 id="form-heading">চাষের তথ্য দিন</h2></div><span className="crop-pill"><Sprout size={16}/> {options?.crops.find(c=>c.id===crop)?.label_bn}</span></div>
  <form onSubmit={submit}><FarmContext {...withPrevious(farm)}/><details className="observations"><summary>গাছ বা জমির সমস্যা জানাবেন? · ঐচ্ছিক</summary><fieldset disabled={loading || !options || !crop || !district}><legend>যা দেখছেন বেছে নিন, অথবা বাদ দিন</legend><div className="symptoms">{options?.symptoms.filter(s=>options?.crops.find(c=>c.id===crop)?.symptom_ids.includes(s.id)).map(s => <label key={s.id} className={`symptom ${selected.includes(s.id) ? 'selected' : ''}`}><input type="checkbox" checked={selected.includes(s.id)} onChange={() => choose(s.id)}/><span className="check-box">{selected.includes(s.id) && <Check size={14}/>}</span>{s.label_bn}</label>)}</div></fieldset></details>

  {error && <div className="error" role="alert">{error}{!options && <button type="button" onClick={() => { setError(''); setRetry(x => x + 1); }}>আবার সংযোগ করুন</button>}</div>}
  <button className="submit" type="submit" aria-busy={loading} disabled={loading || !options || !crop || !district}>{loading ? <><LoaderCircle className="spinner" size={19}/> উৎসভিত্তিক নির্দেশনা সাজানো হচ্ছে…</> : <>আবহাওয়া ও কৃষি পরামর্শ দেখুন <ArrowRight size={19}/></>}</button><p className="submit-note">লক্ষণ জানানো ঐচ্ছিক। ছবি আপলোড করা যায় না। AI সেবা না থাকলে উৎসভিত্তিক তালিকা দেখানো হবে।</p></form></section></section>
  <div role="status" className="sr-only" aria-live="polite">{loading ? 'নির্দেশনা তৈরি হচ্ছে। অনুগ্রহ করে অপেক্ষা করুন।' : result ? 'আপনার নির্দেশনা প্রস্তুত।' : ''}</div>
  {result && <section className="results" tabIndex={-1} ref={resultRef} aria-labelledby="result-title"><div className="result-top"><div><span className="eyebrow">আবহাওয়াভিত্তিক আগাম যত্ন</span><h2 id="result-title">আবহাওয়া ও জমির যত্নে করণীয়</h2></div><span className="mode-pill">{result.ai.mode === 'ai_selection' ? 'AI দিয়ে সাজানো' : 'উৎসভিত্তিক তালিকা'}</span></div>
  {!stale&&!loading&&<ReadAloud ref={weatherReader} parts={[
    options?.districts.find(d=>d.id===submitted?.district)?.label_bn,
    options?.crops.find(c=>c.id===submitted?.crop)?.label_bn,
    submitted&&submitted.stage!=='unknown'?options?.crops.find(c=>c.id===submitted.crop)?.stages[submitted.stage]:null,
    ...spokenForecast(result.weather),result.observations.length?'রোগ নির্ণয় করা হয়নি':null,
    ...readingOrder.flatMap(card=>[card.title_bn,card.text_bn]),...result.next_steps_bn,
    'পূর্বাভাস নিশ্চিত নয়। আপনার জমির অবস্থা মিলিয়ে সিদ্ধান্ত নিন।',
  ]}/>}
  <div className="submitted-context" aria-label="দেখানো পরামর্শের তথ্য"><strong>জেলা: {options?.districts.find(d=>d.id===submitted?.district)?.label_bn}</strong><span>ফসল: {options?.crops.find(c=>c.id===submitted?.crop)?.label_bn}</span><span>বৃদ্ধির ধাপ: {options?.crops.find(c=>c.id===submitted?.crop)?.stages[submitted?.stage||'unknown']}</span></div>{stale&&<p className="pending-context" role="status">তথ্য বদলেছে। আগের তথ্যের পরামর্শ দেখানো হচ্ছে। নতুন পরামর্শ পেতে আবার বোতাম চাপুন।</p>}<WeatherOutlook weather={result.weather} district={options?.districts.find(d=>d.id===result.district_id)?.label_bn}/><p className="quiet">{result.review_status_bn}</p><p className="result-context">আপনার জানানো লক্ষণ: {result.observations.length ? result.observations.map(x => options?.symptoms.find(s => s.id === x)?.label_bn).join(' · ') : 'দেওয়া হয়নি'}</p><div className="notice"><CircleHelp size={18}/><div><strong>{result.observations.length?'রোগ নির্ণয় করা হয়নি':'আপনার তথ্য অনুযায়ী প্রাথমিক পরামর্শ'}</strong><p className="mode-detail">{result.ai.message_bn}</p></div></div>{adviceGroups.map(({group,cards})=>cards.length>0&&<section key={group}><h3>{group==='now'?'এখন যা করবেন':group==='prepare'?'আগামী দিনের প্রস্তুতি':'যে বিষয়গুলো খেয়াল রাখবেন'}</h3><div className="advice-grid">{cards.map(a=><article className="advice-card" key={a.id}><span className="advice-number">{bangla(readingOrder.indexOf(a) + 1)}</span><h3>{a.title_bn}</h3><p>{a.text_bn}</p><p className="applicability">কেন এই পরামর্শ: {a.applicability_bn}</p><div className="card-sources">{a.source_ids.map(id => <a key={id} href={'#source-' + id}>তথ্যসূত্র <ArrowRight size={12}/></a>)}</div></article>)}</div></section>)}
  <div className="expert"><Sprout size={24}/><div><h3>সরাসরি পরামর্শ কখন নেবেন?</h3>{result.next_steps_bn.map(t => <p key={t}>{t}</p>)}</div></div><div className="sources"><h3><BookOpen size={18}/> যে তথ্যের ভিত্তিতে নির্দেশনা</h3>{result.sources.map(s => <a className="source" id={'source-' + s.id} href={s.url} target="_blank" rel="noreferrer" key={s.id}><div><strong>{s.title}</strong><span>উৎস দেখা হয়েছে: {s.checked_on}</span></div><ExternalLink size={17}/></a>)}</div><details className="limitations"><summary>এই সেবার সীমাবদ্ধতা</summary><ul>{result.limitations_bn.map(t => <li key={t}>{t}</li>)}</ul><p>পূর্বাভাস নিশ্চিত নয়। আপনার জমির অবস্থা মিলিয়ে সিদ্ধান্ত নিন।</p></details><button type="button" className="edit-context" onClick={()=>{
    weatherReader.current?.stop();
    document.getElementById('care')?.scrollIntoView({block:'start'});
    document.getElementById('district')?.focus({preventScroll:true});
  }}><ArrowLeft size={18}/> নতুন করে তথ্য দিন</button></section>}
</main></ApplicationShell>;
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><App /></React.StrictMode>);

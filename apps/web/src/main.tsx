import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { ArrowRight, ArrowLeft, Check, ChevronDown, Camera, Leaf, LoaderCircle, MapPin, Sprout, ShieldCheck, BookOpen, X, ExternalLink, CircleHelp, Droplets } from 'lucide-react';
import '@fontsource/noto-sans-bengali/400.css';
import '@fontsource/noto-sans-bengali/500.css';
import '@fontsource/noto-sans-bengali/600.css';
import './style.css';
import Assistant from './Assistant';
import FarmContext, {type Crop, type CropId} from './FarmContext';
import WeatherOutlook from './WeatherOutlook';
import Supporting from './Supporting';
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
const localTime = (value?: string | null) => value ? new Date(value).toLocaleString('bn-BD', { timeZone: 'Asia/Dhaka', dateStyle: 'medium', timeStyle: 'short' }) + ' BST' : 'অজানা';
const bangla = (n: number) => n.toLocaleString('bn-BD');
class ApiError extends Error {
}
function App() {
    const [view,setView]=useState(window.location.hash);
    useEffect(()=>{const change=()=>setView(window.location.hash);window.addEventListener("hashchange",change);return()=>window.removeEventListener("hashchange",change);},[]);
    const [options, setOptions] = useState<Options | null>(null);
    const [selected, setSelected] = useState<string[]>([]);
    const [district, setDistrict] = useState('');
    const [crop,setCrop]=useState<CropId>('tomato');
    const [stage,setStage]=useState('unknown');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<Result | null>(null);
    const resultRef = useRef<HTMLElement>(null);
    const contextVersion = useRef(0);
    const [retry, setRetry] = useState(0);
    useEffect(() => { const controller = new AbortController(); const timeout = setTimeout(() => controller.abort(), 8000); fetch('/api/v1/options', { signal: controller.signal }).then(r => { if (!r.ok)
        throw Error(); return r.json(); }).then(data=>{if(!Array.isArray(data.crops))throw Error("Incompatible API");setOptions(data);}).catch(e => { if (!options)
        setError('সেবার সঙ্গে সংযোগ হচ্ছে না। আবার সংযোগের চেষ্টা করুন।'); }).finally(() => clearTimeout(timeout)); return () => { clearTimeout(timeout); controller.abort(); }; }, [retry]);
    useEffect(() => { if (result) {
        resultRef.current?.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
        resultRef.current?.focus({ preventScroll: true });
    } }, [result]);
    function choose(id: string) { setError(''); setSelected(old => id === 'unsure' ? old.includes(id) ? [] : [id] : old.includes(id) ? old.filter(x => x !== id) : [...old.filter(x => x !== 'unsure'), id]); }
    async function submit(e: React.FormEvent) {
        e.preventDefault();
        setError('');
        if (!district) {
            setError('আপনার জেলা বেছে নিন।');
            return;
        }
        setLoading(true);
        const version=contextVersion.current;
        setResult(null);
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), 30000);
        try {
            const data = new FormData();
            data.set('crop', crop);
            data.set('growth_stage',stage);
            data.set('symptoms', JSON.stringify(selected));
            if (district)
                data.set('district_id', district);
            const response = await fetch('/api/v1/analyze', { method: 'POST', body: data, signal: controller.signal });
            const body = await response.json();
            if (!response.ok)
                throw new ApiError(body.error?.message_bn || 'পরামর্শ পাওয়া যায়নি। আবার চেষ্টা করুন।');
            if(version===contextVersion.current) setResult(body);
        }
        catch (err) {
            setError(err instanceof Error ? (err.name === 'AbortError' ? 'সময় বেশি লাগছে। সংযোগ যাচাই করে আবার চেষ্টা করুন।' : err instanceof ApiError ? err.message : "সংযোগ বিচ্ছিন্ন হয়েছে। আবার চেষ্টা করুন।") : 'সংযোগ বিচ্ছিন্ন হয়েছে। আবার চেষ্টা করুন।');
        }
        finally {
            clearTimeout(timer);
            setLoading(false);
        }
    }
    const farm={district,onDistrict:(v:string)=>{contextVersion.current++;setDistrict(v);setResult(null);},crop,onCrop:(v:CropId)=>{contextVersion.current++;setCrop(v);setStage('unknown');setSelected([]);setResult(null);},stage,onStage:(v:string)=>{contextVersion.current++;setStage(v);setResult(null);},crops:options?.crops||[],districts:options?.districts||[]};
    if(!options && error) return <main><h1>ফসলসাথী</h1><p role="alert">{error}</p><button className="submit" onClick={()=>{setError('');setRetry(x=>x+1);}}>আবার সংযোগ করুন</button></main>;
    if(view === "#/assistant") return <Assistant farm={farm}/>;
    if(view === "#/calendar" || view === "#/health") return <Supporting key={view} mode={view === "#/calendar"?'calendar':'health'} farm={farm} symptoms={options?.symptoms||[]}/>;
    return <><header className="header"><a href="#" className="brand" aria-label="ফসলসাথী হোম"><span className="brand-mark"><Sprout size={24}/></span><span>ফসলসাথী</span></a><a href="#/assistant" className="header-link">কৃষি সহায়ক</a><a href="#how" className="header-link">যেভাবে কাজ করে <ArrowRight size={16}/></a></header>
  <main><section className="intro"><div className="eyebrow">আবহাওয়া বুঝে ফসলের যত্ন · প্রাথমিক সংস্করণ</div><h1>আবহাওয়া বুঝে চাষাবাদ,<br /><span>আগাম যত্নে সুরক্ষিত ফসল</span></h1><p className="lead">জেলা ও জমির অবস্থা জানান। পাওয়া গেলে স্থানীয় পূর্বাভাস এবং<br className="desktop"/> কৃষি তথ্যের ভিত্তিতে সতর্কতা ও করণীয় দেখুন।</p><div className="intro-note"><CircleHelp size={18}/><span>আগামী ২৪ ঘণ্টা ও পরের দুই দিনের উপলব্ধ পূর্বাভাস</span></div></section>
  <div className="workspace"><aside className="guide" id="how">{crop === "tomato" && <div className="crop-illustration" aria-hidden="true"><svg viewBox="0 0 300 240" fill="none"><path d="M147 231C137 166 155 92 149 30" stroke="#4C7152" strokeWidth="5"/><path d="M148 141C85 148 69 101 53 77C113 72 155 91 148 141Z" fill="#7E9F75"/><path d="M148 104C205 118 230 77 248 51C192 45 155 62 148 104Z" fill="#A3B493"/><path d="M148 161C179 153 192 158 205 181M145 133C119 132 104 141 96 165" stroke="#4C7152" strokeWidth="4"/><path d="M143 65C112 66 100 37 93 21C128 24 143 36 143 65Z" fill="#456F50"/><circle cx="96" cy="178" r="35" fill="#CC7156"/><path d="M79 146L94 155L107 146L101 159L116 165L97 163L87 169L88 158Z" fill="#426F4D"/><circle cx="208" cy="194" r="28" fill="#D9A468"/><path d="M196 167L206 174L218 168L212 179L225 184L207 181L199 186L201 177Z" fill="#4C7152"/><path d="M73 218C116 233 206 239 247 218" stroke="#C9D1BF" strokeWidth="2"/></svg><span>আপনার টমেটো, আপনার পর্যবেক্ষণ</span></div>}<h2>আপনার এলাকার আবহাওয়া<br />আগাম যত্নের করণীয়</h2><ol className="steps"><li><span>১</span><div><strong>জেলা বেছে নিন</strong><p>আপনি নিজে যা দেখছেন, সেটিই বেছে নিন।</p></div></li><li><span>২</span><div><strong>জমির তথ্য দিন</strong><p>এটি ঐচ্ছিক; লক্ষণ ছাড়াও করণীয় পাবেন।</p></div></li><li><span>৩</span><div><strong>উৎসসহ করণীয় পড়ুন</strong><p>সাধারণ সতর্কতা ও বিশেষজ্ঞের সাহায্য নেওয়ার ধাপ।</p></div></li></ol><p className="privacy"><Leaf size={17}/> আপনার ছবি সংরক্ষণ বা মডেল শেখাতে ব্যবহার করা হয় না।</p></aside>
  <section className="form-card" aria-labelledby="form-heading"><div className="card-heading"><div><span className="small-label">ফসলের আগাম যত্ন</span><h2 id="form-heading">আপনার এলাকা বেছে নিন</h2></div><span className="crop-pill"><Sprout size={16}/> {options?.crops.find(c=>c.id===crop)?.label_bn}</span></div>
  <form onSubmit={submit}><FarmContext {...farm} disabled={loading}/><details className="observations"><summary>গাছ বা জমির সমস্যা জানাবেন? · ঐচ্ছিক</summary><fieldset disabled={loading || !options}><legend>যা দেখছেন বেছে নিন, অথবা বাদ দিন</legend><div className="symptoms">{options?.symptoms.filter(s=>options?.crops.find(c=>c.id===crop)?.symptom_ids.includes(s.id)).map(s => <label key={s.id} className={`symptom ${selected.includes(s.id) ? 'selected' : ''}`}><input type="checkbox" checked={selected.includes(s.id)} onChange={() => choose(s.id)}/><span className="check-box">{selected.includes(s.id) && <Check size={14}/>}</span>{s.label_bn}</label>)}</div></fieldset></details>

  {error && <div className="error" role="alert">{error}{!options && <button type="button" onClick={() => { setError(''); setRetry(x => x + 1); }}>আবার সংযোগ করুন</button>}</div>}
  <button className="submit" type="submit" disabled={loading || !options}>{loading ? <><LoaderCircle className="spinner" size={19}/> উৎসভিত্তিক নির্দেশনা সাজানো হচ্ছে…</> : <>আবহাওয়া ও কৃষি পরামর্শ দেখুন <ArrowRight size={19}/></>}</button><p className="submit-note">লক্ষণ না জানিয়েও পরামর্শ পাবেন। AI সেবা না থাকলে উৎসভিত্তিক তালিকা দেখানো হবে।</p></form></section></div>
  <div role="status" className="sr-only" aria-live="polite">{loading ? 'নির্দেশনা তৈরি হচ্ছে। অনুগ্রহ করে অপেক্ষা করুন।' : result ? 'আপনার নির্দেশনা প্রস্তুত।' : ''}</div>
  {result && <section className="results" tabIndex={-1} ref={resultRef} aria-labelledby="result-title"><div className="result-top"><div><span className="eyebrow">আবহাওয়াভিত্তিক আগাম যত্ন</span><h2 id="result-title">আবহাওয়া ও জমির যত্নে করণীয়</h2></div><span className="mode-pill">{result.ai.mode === 'ai_selection' ? 'AI দিয়ে সাজানো' : 'উৎসভিত্তিক তালিকা'}</span></div><WeatherOutlook weather={result.weather} district={options?.districts.find(d=>d.id===result.district_id)?.label_bn}/><p className="quiet">{result.review_status_bn}</p><p className="result-context">সহায়ক পর্যবেক্ষণ: {result.observations.length ? result.observations.map(x => options?.symptoms.find(s => s.id === x)?.label_bn).join(' · ') : 'দেওয়া হয়নি'}</p><div className="notice"><CircleHelp size={18}/><div><strong>রোগ নির্ণয় করা হয়নি</strong><p className="mode-detail">{result.ai.message_bn}</p></div></div>{(['now','prepare','watch'] as const).map(group=>result.advice.some(a=>(a.group||'watch')===group)&&<section key={group}><h3>{group==='now'?'এখন যা করবেন':group==='prepare'?'আগামী দিনের প্রস্তুতি':'যে বিষয়গুলো খেয়াল রাখবেন'}</h3><div className="advice-grid">{result.advice.filter(a=>(a.group||'watch')===group).map((a,i)=><article className="advice-card" key={a.id}><span className="advice-number">{bangla(i + 1)}</span><h3>{a.title_bn}</h3><p>{a.text_bn}</p><p className="applicability">প্রযোজ্যতা: {a.applicability_bn}</p><div className="card-sources">{a.source_ids.map(id => <a key={id} href={'#source-' + id}>তথ্যসূত্র <ArrowRight size={12}/></a>)}</div></article>)}</div></section>)}
  <div className="expert"><Sprout size={24}/><div><h3>সরাসরি পরামর্শ কখন নেবেন?</h3>{result.next_steps_bn.map(t => <p key={t}>{t}</p>)}</div></div><div className="sources"><h3><BookOpen size={18}/> যে তথ্যের ভিত্তিতে নির্দেশনা</h3>{result.sources.map(s => <a className="source" id={'source-' + s.id} href={s.url} target="_blank" rel="noreferrer" key={s.id}><div><strong>{s.title}</strong><span>উৎস দেখা হয়েছে: {s.checked_on}</span></div><ExternalLink size={17}/></a>)}</div><details className="limitations"><summary>এই সেবার সীমাবদ্ধতা</summary><ul>{result.limitations_bn.map(t => <li key={t}>{t}</li>)}</ul><p>এটি প্রাথমিক সহায়ক সেবা। ছবি থেকে রোগ নির্ণয় বা গাছ সুস্থ থাকার নিশ্চয়তা দেওয়া হয় না।</p></details><button className="text-button back" onClick={() => { setResult(null); document.getElementById('form-heading')?.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }}><ArrowLeft size={16}/> নতুন করে তথ্য দিন</button></section>}
  <nav className="support-nav" aria-label="সহায়ক সুবিধা"><a href="#/assistant">কৃষি সহায়ক</a><a href="#/health">ফসলের স্বাস্থ্য</a><a href="#/calendar">ফসলের ক্যালেন্ডার</a></nav><p className="assistant-entry"><a href="#/assistant">ফসলের যত্ন নিয়ে প্রশ্ন আছে? কৃষি সহায়ক খুলুন →</a></p><section className="bottom-note"><ShieldCheck size={22}/><p>অতিরিক্ত দাবি নয়, তথ্যের ভিত্তিতে পাশে থাকা।<span>ফসলসাথী এখন পরীক্ষামূলক পরামর্শ সেবা। কৃষি বিশেষজ্ঞের বিকল্প নয়।</span></p></section></main><footer><span className="footer-brand"><Sprout size={18}/> ফসলসাথী</span><span>তথ্যভিত্তিক যত্ন, দায়িত্বশীল প্রযুক্তি।</span></footer></>;
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><App /></React.StrictMode>);

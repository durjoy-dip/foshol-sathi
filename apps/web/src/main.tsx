import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { ArrowRight, ArrowLeft, Check, ChevronDown, Camera, Leaf, LoaderCircle, MapPin, Sprout, ShieldCheck, BookOpen, X, ExternalLink, CircleHelp, Droplets } from 'lucide-react';
import '@fontsource/noto-sans-bengali/400.css';
import '@fontsource/noto-sans-bengali/500.css';
import '@fontsource/noto-sans-bengali/600.css';
import './style.css';
import Assistant from './Assistant';
import type { components } from './api-schema';
type Result = components['schemas']['Result'];
type Options = {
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
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<Result | null>(null);
    const resultRef = useRef<HTMLElement>(null);
    const [retry, setRetry] = useState(0);
    useEffect(() => { const controller = new AbortController(); const timeout = setTimeout(() => controller.abort(), 8000); fetch('/api/v1/options', { signal: controller.signal }).then(r => { if (!r.ok)
        throw Error(); return r.json(); }).then(setOptions).catch(e => { if (!options)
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
        setResult(null);
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), 30000);
        try {
            const data = new FormData();
            data.set('crop', 'tomato');
            data.set('symptoms', JSON.stringify(selected));
            if (district)
                data.set('district_id', district);
            const response = await fetch('/api/v1/analyze', { method: 'POST', body: data, signal: controller.signal });
            const body = await response.json();
            if (!response.ok)
                throw new ApiError(body.error?.message_bn || 'পরামর্শ পাওয়া যায়নি। আবার চেষ্টা করুন।');
            setResult(body);
        }
        catch (err) {
            setError(err instanceof Error ? (err.name === 'AbortError' ? 'সময় বেশি লাগছে। সংযোগ যাচাই করে আবার চেষ্টা করুন।' : err instanceof ApiError ? err.message : "সংযোগ বিচ্ছিন্ন হয়েছে। আবার চেষ্টা করুন।") : 'সংযোগ বিচ্ছিন্ন হয়েছে। আবার চেষ্টা করুন।');
        }
        finally {
            clearTimeout(timer);
            setLoading(false);
        }
    }
    if(view === "#/assistant") return <Assistant district={district} onDistrict={setDistrict} districts={options?.districts || []}/>;
    return <><header className="header"><a href="#" className="brand" aria-label="ফসলসাথী হোম"><span className="brand-mark"><Sprout size={24}/></span><span>ফসলসাথী</span></a><a href="#/assistant" className="header-link">কৃষি সহায়ক</a><a href="#how" className="header-link">যেভাবে কাজ করে <ArrowRight size={16}/></a></header>
  <main><section className="intro"><div className="eyebrow">আবহাওয়া বুঝে টমেটোর যত্ন · প্রাথমিক সংস্করণ</div><h1>আবহাওয়া বুঝে চাষাবাদ,<br /><span>আগাম যত্নে সুরক্ষিত ফসল</span></h1><p className="lead">জেলা ও জমির অবস্থা জানান। পাওয়া গেলে স্থানীয় পূর্বাভাস এবং<br className="desktop"/> কৃষি তথ্যের ভিত্তিতে সতর্কতা ও করণীয় দেখুন।</p><div className="intro-note"><CircleHelp size={18}/><span>আগামী ২৪ ঘণ্টার পূর্বাভাস ও টমেটোর আগাম যত্ন</span></div></section>
  <div className="workspace"><aside className="guide" id="how"><div className="crop-illustration" aria-hidden="true"><svg viewBox="0 0 300 240" fill="none"><path d="M147 231C137 166 155 92 149 30" stroke="#4C7152" strokeWidth="5"/><path d="M148 141C85 148 69 101 53 77C113 72 155 91 148 141Z" fill="#7E9F75"/><path d="M148 104C205 118 230 77 248 51C192 45 155 62 148 104Z" fill="#A3B493"/><path d="M148 161C179 153 192 158 205 181M145 133C119 132 104 141 96 165" stroke="#4C7152" strokeWidth="4"/><path d="M143 65C112 66 100 37 93 21C128 24 143 36 143 65Z" fill="#456F50"/><circle cx="96" cy="178" r="35" fill="#CC7156"/><path d="M79 146L94 155L107 146L101 159L116 165L97 163L87 169L88 158Z" fill="#426F4D"/><circle cx="208" cy="194" r="28" fill="#D9A468"/><path d="M196 167L206 174L218 168L212 179L225 184L207 181L199 186L201 177Z" fill="#4C7152"/><path d="M73 218C116 233 206 239 247 218" stroke="#C9D1BF" strokeWidth="2"/></svg><span>আপনার টমেটো, আপনার পর্যবেক্ষণ</span></div><h2>আপনার এলাকার আবহাওয়া<br />আগাম যত্নের করণীয়</h2><ol className="steps"><li><span>১</span><div><strong>জেলা বেছে নিন</strong><p>আপনি নিজে যা দেখছেন, সেটিই বেছে নিন।</p></div></li><li><span>২</span><div><strong>জমির তথ্য দিন</strong><p>এটি ঐচ্ছিক; লক্ষণ ছাড়াও করণীয় পাবেন।</p></div></li><li><span>৩</span><div><strong>উৎসসহ করণীয় পড়ুন</strong><p>সাধারণ সতর্কতা ও বিশেষজ্ঞের সাহায্য নেওয়ার ধাপ।</p></div></li></ol><p className="privacy"><Leaf size={17}/> আপনার ছবি সংরক্ষণ বা মডেল শেখাতে ব্যবহার করা হয় না।</p></aside>
  <section className="form-card" aria-labelledby="form-heading"><div className="card-heading"><div><span className="small-label">টমেটো চাষের আগাম যত্ন</span><h2 id="form-heading">আপনার এলাকা বেছে নিন</h2></div><span className="crop-pill"><Sprout size={16}/> টমেটো</span></div>
  <form onSubmit={submit}>  <label className="field-title location-label" htmlFor="district"><MapPin size={18}/> আপনার জেলা <span>প্রয়োজন</span></label><div className="select-wrap"><select required id="district" value={district} onChange={e => setDistrict(e.target.value)} disabled={loading}><option value="">জেলা বেছে নিন</option>{options?.districts.map(d => <option key={d.id} value={d.id}>{d.label_bn}</option>)}</select><ChevronDown size={17}/></div><p className="quiet">এখন ঢাকা ও রাজশাহী জেলার শহর এলাকার পূর্বাভাস পাওয়া যায়। মাঠের নির্দিষ্ট মাপ নয়।</p><div className="field-title"><Sprout size={18}/> ফসল: টমেটো</div><details className="observations"><summary>গাছ বা জমির সমস্যা জানাবেন? · ঐচ্ছিক</summary><fieldset disabled={loading || !options}><legend>যা দেখছেন বেছে নিন, অথবা বাদ দিন</legend><div className="symptoms">{options?.symptoms.map(s => <label key={s.id} className={`symptom ${selected.includes(s.id) ? 'selected' : ''}`}><input type="checkbox" checked={selected.includes(s.id)} onChange={() => choose(s.id)}/><span className="check-box">{selected.includes(s.id) && <Check size={14}/>}</span>{s.label_bn}</label>)}</div></fieldset></details>

  {error && <div className="error" role="alert">{error}{!options && <button type="button" onClick={() => { setError(''); setRetry(x => x + 1); }}>আবার সংযোগ করুন</button>}</div>}
  <button className="submit" type="submit" disabled={loading || !options}>{loading ? <><LoaderCircle className="spinner" size={19}/> উৎসভিত্তিক নির্দেশনা সাজানো হচ্ছে…</> : <>আবহাওয়া ও কৃষি পরামর্শ দেখুন <ArrowRight size={19}/></>}</button><p className="submit-note">লক্ষণ না জানিয়েও পরামর্শ পাবেন। AI সেবা না থাকলে উৎসভিত্তিক তালিকা দেখানো হবে।</p></form></section></div>
  <div role="status" className="sr-only" aria-live="polite">{loading ? 'নির্দেশনা তৈরি হচ্ছে। অনুগ্রহ করে অপেক্ষা করুন।' : result ? 'আপনার নির্দেশনা প্রস্তুত।' : ''}</div>
  {result && <section className="results" tabIndex={-1} ref={resultRef} aria-labelledby="result-title"><div className="result-top"><div><span className="eyebrow">আবহাওয়াভিত্তিক আগাম যত্ন</span><h2 id="result-title">আবহাওয়া ও জমির যত্নে করণীয়</h2></div><span className="mode-pill">{result.ai.mode === 'ai_selection' ? 'AI দিয়ে সাজানো' : 'উৎসভিত্তিক তালিকা'}</span></div><div className="weather"><Droplets size={18}/><div><strong>স্থানীয় আবহাওয়ার প্রেক্ষাপট · {options?.districts.find(d => d.id === result.district_id)?.label_bn || 'জেলা দেওয়া হয়নি'}</strong>{result.weather.status === 'available' ? <><p>নির্ধারিত সময়ে মোট বৃষ্টিপাত: {bangla(result.weather.precipitation_mm || 0)} মিমি</p><p>তাপমাত্রা: {bangla(result.weather.temperature_min_c ?? 0)}–{bangla(result.weather.temperature_max_c ?? 0)} °C · আর্দ্রতা: {bangla(result.weather.humidity_min_pct ?? 0)}–{bangla(result.weather.humidity_max_pct ?? 0)}%</p><p>{result.weather.note_bn}</p><p>পূর্বাভাস তৈরি: {localTime(result.weather.updated_at)}</p><p>সময়: {localTime(result.weather.forecast_start)} — {localTime(result.weather.forecast_end)}</p><p>তথ্য সংগ্রহ: {localTime(result.weather.retrieved_at)} · সার্ভারে সংরক্ষিত পূর্বাভাস</p><a href={result.weather.source_url || '#'} target="_blank" rel="noreferrer">MET Norway · সংক্ষিপ্ত সারাংশ <ExternalLink size={16}/></a> · <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC BY 4.0</a></> : <p>{result.weather.status === 'disabled' ? 'পূর্বাভাস চালু করার অনুমতি ও যোগাযোগের তথ্য এখনো দেওয়া হয়নি।' : result.weather.status === 'no_location' ? 'পূর্বাভাসের জন্য জেলা বেছে নিন।' : 'পূর্বাভাস পাওয়া যায়নি। আবহাওয়া অজানা ধরে নির্দেশনা দেওয়া হয়েছে।'}</p>}</div></div><p className="quiet">{result.review_status_bn}</p><p className="result-context">সহায়ক পর্যবেক্ষণ: {result.observations.length ? result.observations.map(x => options?.symptoms.find(s => s.id === x)?.label_bn).join(' · ') : 'দেওয়া হয়নি'}</p><div className="notice"><CircleHelp size={18}/><div><strong>রোগ নির্ণয় করা হয়নি</strong><p className="mode-detail">{result.ai.message_bn}</p></div></div><div className="advice-heading"><h3>এখন যা খেয়াল রাখবেন</h3><p>আপনার দেওয়া তথ্যের ভিত্তিতে সাধারণ সতর্কতা</p></div><div className="advice-grid">{result.advice.map((a, i) => <article className="advice-card" key={a.id}><span className="advice-number">{bangla(i + 1)}</span><h3>{a.title_bn}</h3><p>{a.text_bn}</p><p className="applicability">প্রযোজ্যতা: {a.applicability_bn}</p><div className="card-sources">{a.source_ids.map(id => <a key={id} href={'#source-' + id}>তথ্যসূত্র <ArrowRight size={12}/></a>)}</div></article>)}</div>
  <div className="expert"><Sprout size={24}/><div><h3>সরাসরি পরামর্শ কখন নেবেন?</h3>{result.next_steps_bn.map(t => <p key={t}>{t}</p>)}</div></div><div className="sources"><h3><BookOpen size={18}/> যে তথ্যের ভিত্তিতে নির্দেশনা</h3>{result.sources.map(s => <a className="source" id={'source-' + s.id} href={s.url} target="_blank" rel="noreferrer" key={s.id}><div><strong>{s.title}</strong><span>উৎস দেখা হয়েছে: {s.checked_on}</span></div><ExternalLink size={17}/></a>)}</div><details className="limitations"><summary>এই সেবার সীমাবদ্ধতা</summary><ul>{result.limitations_bn.map(t => <li key={t}>{t}</li>)}</ul><p>এটি প্রাথমিক সহায়ক সেবা। ছবি থেকে রোগ নির্ণয় বা গাছ সুস্থ থাকার নিশ্চয়তা দেওয়া হয় না।</p></details><button className="text-button back" onClick={() => { setResult(null); document.getElementById('form-heading')?.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }}><ArrowLeft size={16}/> নতুন করে তথ্য দিন</button></section>}
  <p className="assistant-entry"><a href="#/assistant">টমেটো চাষ নিয়ে প্রশ্ন আছে? কৃষি সহায়ক খুলুন →</a></p><section className="bottom-note"><ShieldCheck size={22}/><p>অতিরিক্ত দাবি নয়, তথ্যের ভিত্তিতে পাশে থাকা।<span>ফসলসাথী এখন পরীক্ষামূলক পরামর্শ সেবা। কৃষি বিশেষজ্ঞের বিকল্প নয়।</span></p></section></main><footer><span className="footer-brand"><Sprout size={18}/> ফসলসাথী</span><span>তথ্যভিত্তিক যত্ন, দায়িত্বশীল প্রযুক্তি।</span></footer></>;
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><App /></React.StrictMode>);

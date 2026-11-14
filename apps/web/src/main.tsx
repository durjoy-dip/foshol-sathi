import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { ArrowRight, ArrowLeft, Check, ChevronDown, Camera, Leaf, LoaderCircle, MapPin, Sprout, ShieldCheck, BookOpen, X, ExternalLink, CircleHelp, Droplets } from 'lucide-react';
import '@fontsource/noto-sans-bengali/400.css';
import '@fontsource/noto-sans-bengali/500.css';
import '@fontsource/noto-sans-bengali/600.css';
import './style.css';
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
const bangla = (n: number) => n.toLocaleString('bn-BD');
class ApiError extends Error {
}
function App() {
    const [options, setOptions] = useState<Options | null>(null);
    const [selected, setSelected] = useState<string[]>([]);
    const [district, setDistrict] = useState('');
    const [file, setFile] = useState<File | null>(null);
    const [preview, setPreview] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<Result | null>(null);
    const resultRef = useRef<HTMLElement>(null);
    const fileRef = useRef<HTMLInputElement>(null);
    const cameraRef = useRef<HTMLInputElement>(null);
    const [retry, setRetry] = useState(0);
    useEffect(() => { const controller = new AbortController(); fetch('/api/v1/options', { signal: controller.signal }).then(r => { if (!r.ok)
        throw Error(); return r.json(); }).then(setOptions).catch(e => { if (e.name !== 'AbortError')
        setError('সেবার সঙ্গে সংযোগ হচ্ছে না। আবার সংযোগের চেষ্টা করুন।'); }); return () => controller.abort(); }, [retry]);
    useEffect(() => { if (!file) {
        setPreview('');
        return;
    } const url = URL.createObjectURL(file); setPreview(url); return () => URL.revokeObjectURL(url); }, [file]);
    useEffect(() => { if (result) {
        resultRef.current?.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
        resultRef.current?.focus({ preventScroll: true });
    } }, [result]);
    function choose(id: string) { setError(''); setSelected(old => id === 'unsure' ? old.includes(id) ? [] : [id] : old.includes(id) ? old.filter(x => x !== id) : [...old.filter(x => x !== 'unsure'), id]); }
    async function addPhoto(candidate?: File) {
        setError('');
        if (!candidate)
            return;
        if (!['image/jpeg', 'image/png', 'image/webp'].includes(candidate.type)) {
            setError('JPG, PNG বা WebP ছবি দিন।');
            return;
        }
        if (candidate.size > 5 * 1024 * 1024) {
            setError('ছবিটি ৫ MB-এর চেয়ে বড়। ছোট একটি ছবি দিন।');
            return;
        }
        try {
            const im = await createImageBitmap(candidate);
            const bad = Math.min(im.width, im.height) < 256 || im.width * im.height > 12000000;
            im.close();
            if (bad) {
                setError('ছবির ছোট পাশ অন্তত ২৫৬ পিক্সেল এবং মোট মাপ সর্বোচ্চ ১২ মেগাপিক্সেল হতে হবে।');
                return;
            }
            setFile(candidate);
        }
        catch {
            setError('ছবিটি পড়া যায়নি। অন্য একটি ছবি চেষ্টা করুন।');
        }
    }
    async function submit(e: React.FormEvent) {
        e.preventDefault();
        setError('');
        if (!selected.length) {
            setError('আপনার দেখা অন্তত একটি লক্ষণ বেছে নিন।');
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
            if (file)
                data.set('image', file);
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
    return <><header className="header"><a href="#" className="brand" aria-label="ফসলসাথী হোম"><span className="brand-mark"><Sprout size={24}/></span><span>ফসলসাথী</span></a><a href="#how" className="header-link">যেভাবে কাজ করে <ArrowRight size={16}/></a></header>
  <main><section className="intro"><div className="eyebrow">টমেটো চাষের জন্য · প্রাথমিক সংস্করণ</div><h1>টমেটোর যত্নে,<br /><span>লক্ষণভিত্তিক পরামর্শ</span></h1><p className="lead">আপনি যে লক্ষণ দেখছেন, তা বেছে নিন। নির্ভরযোগ্য কৃষি তথ্য থেকে<br className="desktop"/> সাধারণ সতর্কতা ও পরবর্তী করণীয় পড়ুন।</p><div className="intro-note"><CircleHelp size={18}/><span>আপনার বলা লক্ষণ থেকে নির্দেশনা — ছবি থেকে রোগ নির্ণয় নয়</span></div></section>
  <div className="workspace"><aside className="guide" id="how"><div className="crop-illustration" aria-hidden="true"><svg viewBox="0 0 300 240" fill="none"><path d="M147 231C137 166 155 92 149 30" stroke="#4C7152" strokeWidth="5"/><path d="M148 141C85 148 69 101 53 77C113 72 155 91 148 141Z" fill="#7E9F75"/><path d="M148 104C205 118 230 77 248 51C192 45 155 62 148 104Z" fill="#A3B493"/><path d="M148 161C179 153 192 158 205 181M145 133C119 132 104 141 96 165" stroke="#4C7152" strokeWidth="4"/><path d="M143 65C112 66 100 37 93 21C128 24 143 36 143 65Z" fill="#456F50"/><circle cx="96" cy="178" r="35" fill="#CC7156"/><path d="M79 146L94 155L107 146L101 159L116 165L97 163L87 169L88 158Z" fill="#426F4D"/><circle cx="208" cy="194" r="28" fill="#D9A468"/><path d="M196 167L206 174L218 168L212 179L225 184L207 181L199 186L201 177Z" fill="#4C7152"/><path d="M73 218C116 233 206 239 247 218" stroke="#C9D1BF" strokeWidth="2"/></svg><span>আপনার টমেটো, আপনার পর্যবেক্ষণ</span></div><h2>আপনার দেখা লক্ষণ<br />যত্নের পরের ধাপ</h2><ol className="steps"><li><span>১</span><div><strong>লক্ষণগুলো জানান</strong><p>আপনি নিজে যা দেখছেন, সেটিই বেছে নিন।</p></div></li><li><span>২</span><div><strong>চাইলে সহায়ক ছবি দিন</strong><p>ছবি ছাড়াও পরামর্শ পাবেন। ছবি থেকে রোগ নির্ণয় করা হয় না।</p></div></li><li><span>৩</span><div><strong>উৎসসহ করণীয় পড়ুন</strong><p>সাধারণ সতর্কতা ও বিশেষজ্ঞের সাহায্য নেওয়ার ধাপ।</p></div></li></ol><p className="privacy"><Leaf size={17}/> আপনার ছবি সংরক্ষণ বা মডেল শেখাতে ব্যবহার করা হয় না।</p></aside>
  <section className="form-card" aria-labelledby="form-heading"><div className="card-heading"><div><span className="small-label">আপনার গাছের কথা</span><h2 id="form-heading">কী লক্ষণ দেখছেন?</h2></div><span className="crop-pill"><Sprout size={16}/> টমেটো</span></div>
  <form onSubmit={submit}><fieldset disabled={loading || !options}><legend>এক বা একাধিক লক্ষণ বেছে নিন <span className="required">*</span></legend><div className="symptoms">{options?.symptoms.map(s => <label key={s.id} className={`symptom ${selected.includes(s.id) ? 'selected' : ''}`}><input type="checkbox" checked={selected.includes(s.id)} onChange={() => choose(s.id)}/><span className="check-box">{selected.includes(s.id) && <Check size={14}/>}</span>{s.label_bn}</label>)}</div></fieldset>
  <div className="section-line"/><div className="field-title"><Camera size={18}/><label htmlFor="photo">সহায়ক পাতার ছবি</label><span>ঐচ্ছিক</span></div><input ref={fileRef} id="photo" type="file" accept="image/jpeg,image/png,image/webp" className="file-input" tabIndex={-1} aria-describedby="photo-help" disabled={loading} onChange={e => { void addPhoto(e.target.files?.[0]); e.target.value = ''; }}/><input ref={cameraRef} type="file" accept="image/jpeg,image/png,image/webp" capture="environment" className="file-input" tabIndex={-1} aria-describedby="photo-help" aria-label="ক্যামেরায় ছবি তুলুন" disabled={loading} onChange={e => { void addPhoto(e.target.files?.[0]); e.target.value = ''; }}/>
  {preview ? <div className="preview"><img src={preview} alt="আপনার বেছে নেওয়া সহায়ক পাতার ছবি"/><div><strong>সহায়ক ছবি যোগ করা হয়েছে</strong><p>ছবিটি থেকে রোগ বা লক্ষণ বিশ্লেষণ করা হয়নি</p><span className="photo-size">{file ? bangla(Math.ceil(file.size / 1024)) : ''} KB</span><button type="button" className="text-button" disabled={loading} onClick={() => setFile(null)}><X size={15}/> ছবি সরান</button></div></div> : <div className="upload-area"><div className="upload-icon"><Camera size={24}/></div><strong>চাইলে একটি সহায়ক ছবি যোগ করুন</strong><p>ছবি ছাড়াও নির্দেশনা পাবেন</p><div className="upload-actions"><button type="button" className="secondary" onClick={() => fileRef.current?.click()} disabled={loading}>ছবি বেছে নিন</button><button type="button" className="text-button" onClick={() => cameraRef.current?.click()} disabled={loading}>ক্যামেরা খুলুন <ArrowRight size={16}/></button></div><span className="upload-formats">JPG, PNG বা WebP · সর্বোচ্চ ৫ MB</span></div>}
  <p className="field-help" id="photo-help"><CircleHelp size={18}/> এই সংস্করণে ছবি কেবল গ্রহণ ও যাচাই করা হয়। ছবির বিষয়বস্তু বিশ্লেষণ করা হয় না; নির্দেশনা সাজানো হয় আপনার বেছে নেওয়া লক্ষণ থেকে।</p>
  <label className="field-title location-label" htmlFor="district"><MapPin size={18}/> আপনার জেলা <span>ঐচ্ছিক</span></label><div className="select-wrap"><select id="district" value={district} onChange={e => setDistrict(e.target.value)} disabled={loading}><option value="">পরে জানাব / তালিকায় নেই</option>{options?.districts.map(d => <option key={d.id} value={d.id}>{d.label_bn}</option>)}</select><ChevronDown size={17}/></div><p className="quiet">প্রাথমিক সংস্করণে নির্বাচিত ৯টি জেলা। নির্দিষ্ট ঠিকানা প্রয়োজন নেই।</p>
  {error && <div className="error" role="alert">{error}{!options && <button type="button" onClick={() => { setError(''); setRetry(x => x + 1); }}>আবার সংযোগ করুন</button>}</div>}
  <button className="submit" type="submit" disabled={loading || !options}>{loading ? <><LoaderCircle className="spinner" size={19}/> উৎসভিত্তিক নির্দেশনা সাজানো হচ্ছে…</> : <>পরবর্তী করণীয় দেখুন <ArrowRight size={19}/></>}</button><p className="submit-note">আপনার দেখা লক্ষণ থেকে নির্দেশনা সাজানো হবে। AI সেবা না থাকলে উৎসভিত্তিক তালিকা দেখানো হবে।</p></form></section></div>
  <div role="status" className="sr-only" aria-live="polite">{loading ? 'নির্দেশনা তৈরি হচ্ছে। অনুগ্রহ করে অপেক্ষা করুন।' : result ? 'আপনার নির্দেশনা প্রস্তুত।' : ''}</div>
  {result && <section className="results" tabIndex={-1} ref={resultRef} aria-labelledby="result-title"><div className="result-top"><div><span className="eyebrow">লক্ষণভিত্তিক নির্দেশনা</span><h2 id="result-title">আপনার বলা লক্ষণ অনুযায়ী করণীয়</h2></div><span className="mode-pill">{result.ai.mode === 'ai_selection' ? 'AI দিয়ে সাজানো' : 'উৎসভিত্তিক তালিকা'}</span></div><p className="result-context">আপনার বলা লক্ষণ: {result.observations.map(x => options?.symptoms.find(s => s.id === x)?.label_bn).join(' · ')}</p><div className="notice"><CircleHelp size={18}/><div><strong>রোগ নির্ণয় করা হয়নি</strong><p>{result.message_bn}</p><p className="mode-detail">{result.ai.message_bn}</p></div></div><div className="image-receipt"><Camera size={18}/><div><span>{result.image.status === 'not_provided' ? 'ছবি ছাড়াই পরামর্শ' : 'সহায়ক ছবির অবস্থা'}</span><p>{result.image.message_bn}</p></div></div><div className="advice-heading"><h3>এখন যা খেয়াল রাখবেন</h3><p>আপনার দেওয়া তথ্যের ভিত্তিতে সাধারণ সতর্কতা</p></div><div className="advice-grid">{result.advice.map((a, i) => <article className="advice-card" key={a.id}><span className="advice-number">{bangla(i + 1)}</span><h3>{a.title_bn}</h3><p>{a.text_bn}</p><div className="card-sources">{a.source_ids.map(id => <a key={id} href={'#source-' + id}>তথ্যসূত্র <ArrowRight size={12}/></a>)}</div></article>)}</div>
  {result.weather.status === 'available' && <div className="weather"><Droplets size={19}/><div><strong>আপনার জেলার আবহাওয়া প্রসঙ্গ</strong><p>{result.weather.note_bn}</p><p>পূর্বাভাস: {result.weather.forecast_start} — {result.weather.forecast_end}</p><p>সংগ্রহ: {result.weather.retrieved_at}</p><a href={result.weather.source_url || '#'} target="_blank" rel="noreferrer">Open-Meteo · CC BY 4.0 <ExternalLink size={12}/></a></div></div>}
  {result.weather.status === 'unavailable' && <p className="quiet">আবহাওয়ার তথ্য এখন পাওয়া যায়নি। উপরের নির্দেশনা আবহাওয়ার তথ্যের উপর নির্ভর করে না।</p>}
  <div className="expert"><Sprout size={24}/><div><h3>সরাসরি পরামর্শ কখন নেবেন?</h3>{result.next_steps_bn.map(t => <p key={t}>{t}</p>)}</div></div><div className="sources"><h3><BookOpen size={18}/> যে তথ্যের ভিত্তিতে নির্দেশনা</h3>{result.sources.map(s => <a className="source" id={'source-' + s.id} href={s.url} target="_blank" rel="noreferrer" key={s.id}><div><strong>{s.title}</strong><span>উৎস দেখা হয়েছে: {s.checked_on}</span></div><ExternalLink size={17}/></a>)}</div><details className="limitations"><summary>এই সেবার সীমাবদ্ধতা</summary><ul>{result.limitations_bn.map(t => <li key={t}>{t}</li>)}</ul><p>এটি প্রাথমিক সহায়ক সেবা। ছবি থেকে রোগ নির্ণয় বা গাছ সুস্থ থাকার নিশ্চয়তা দেওয়া হয় না।</p></details><button className="text-button back" onClick={() => { setResult(null); document.getElementById('form-heading')?.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }}><ArrowLeft size={16}/> নতুন করে তথ্য দিন</button></section>}
  <section className="bottom-note"><ShieldCheck size={22}/><p>অতিরিক্ত দাবি নয়, তথ্যের ভিত্তিতে পাশে থাকা।<span>ফসলসাথী এখন পরীক্ষামূলক পরামর্শ সেবা। কৃষি বিশেষজ্ঞের বিকল্প নয়।</span></p></section></main><footer><span className="footer-brand"><Sprout size={18}/> ফসলসাথী</span><span>Team Odyssey · AI Builders Congress 2026</span><span>তথ্যভিত্তিক যত্ন, দায়িত্বশীল প্রযুক্তি।</span></footer></>;
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><App /></React.StrictMode>);

import {ArrowUp} from 'lucide-react';
import { FeatureIcon } from './ApplicationShell';
import type {FarmProps} from './FarmContext';
import FarmContext from './FarmContext';
import records from '../../../content/disease_library.json';
import health from '../../../content/health_guidance.json';
const images=import.meta.glob('./assets/reference/*.webp',{eager:true,query:'?url',import:'default'}) as Record<string,string>;
export default function DiseaseLibrary({farm}:{farm:FarmProps}){
 function changeCrop(){const select=document.getElementById('crop');select?.scrollIntoView({block:'start',behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});select?.focus({preventScroll:true});}
 return <main id="main-content" className="app-main assistant-page reference-page" tabIndex={-1}><a className="page-return" href="#/weather">আবহাওয়া ও যত্ন</a><h1><FeatureIcon id="reference"/>ফসলের রোগের উদাহরণ</h1><p>শেখার জন্য উৎসে চিহ্নিত রোগের ছবি। আপনার গাছের সঙ্গে মিল মানেই একই রোগ নয়। এখানে ছবি আপলোড বা স্বয়ংক্রিয় রোগ শনাক্তকরণ নেই।</p><FarmContext {...farm} hideDistrict hideStage/>
 <div className="reference-list">{records.filter(r=>r.crop===farm.crop).map(r=><article key={r.id} className="reference-entry"><figure><img src={images['./assets/reference/'+r.image.file]} width={r.image.width} height={r.image.height} loading="lazy" alt={r.image.alt_bn}/><figcaption>{r.image.author} · <a href={r.image.page} target="_blank" rel="noreferrer">মূল ছবি</a> · <a href={r.image.licence_url} target="_blank" rel="noreferrer">লাইসেন্স</a></figcaption></figure><div><h2>{r.name_bn}</h2><p lang="en">{r.name_en}</p><p>{r.description_bn}</p><p>{r.precaution_bn}</p><p className="quiet">{r.scope_bn}</p>{r.source_ids.map(id=>{const s=health.sources.find(s=>s.id===id);return s&&<p key={id}><a href={s.url} target="_blank" rel="noreferrer">{s.title}</a></p>;})}</div></article>)}</div>{farm.crop&&<button type="button" className="secondary-action reference-change-crop" onClick={changeCrop}><ArrowUp size={18} strokeWidth={1.5} aria-hidden="true"/>ফসল পরিবর্তন করুন</button>}</main>;
}

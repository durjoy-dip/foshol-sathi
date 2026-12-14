import {useState} from 'react';
import {bnNumber} from './dates';
import {ArrowUp} from 'lucide-react';
import { FeatureIcon } from './ApplicationShell';
import type {FarmProps} from './FarmContext';
import FarmContext from './FarmContext';
import records from '../../../content/disease_library.json';
import health from '../../../content/health_guidance.json';
const images=import.meta.glob('./assets/reference/*.webp',{eager:true,query:'?url',import:'default'}) as Record<string,string>;
type RecordEntry=typeof records[number];
const src=(file:string)=>images['./assets/reference/'+file];

function PhotoGallery({record}:{record:RecordEntry}){
  const [index,setIndex]=useState(0);
  const photos=record.images;
  const current=photos[index];
  return <figure className="disease-gallery">
    <img className="gallery-main" src={src(current.file)} width={current.width} height={current.height}
      loading="lazy" alt={current.alt_bn}/>
    {photos.length>1&&<div className="gallery-picker" role="radiogroup" aria-label={record.name_bn+' ছবির তালিকা'}>
      {photos.map((photo,i)=><label className="gallery-thumb" key={photo.id}>
        <input type="radio" name={'photo-'+record.id} checked={index===i}
          aria-label={'ছবি '+bnNumber(i+1)+' · '+photo.caption_bn} onChange={()=>setIndex(i)}/>
        <img src={src(photo.file)} loading="lazy" alt={photo.alt_bn} width={64} height={48}/>
      </label>)}
    </div>}
    <figcaption aria-live="polite" aria-atomic="true">
      <strong>{bnNumber(index+1)} / {bnNumber(photos.length)}</strong> · {current.caption_bn}
      <span>{current.author} · <a href={current.page} target="_blank" rel="noreferrer">মূল ছবি</a>
        {' · '}<a href={current.licence_url} target="_blank" rel="noreferrer">লাইসেন্স</a>
      </span>
    </figcaption>
  </figure>;
}

export default function DiseaseLibrary({farm}:{farm:FarmProps}){
 function changeCrop(){const select=document.getElementById('crop');select?.scrollIntoView({block:'start',behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});select?.focus({preventScroll:true});}
 return <main id="main-content" className="app-main assistant-page reference-page" tabIndex={-1}><a className="page-return" href="#/weather">আবহাওয়া ও যত্ন</a><h1><FeatureIcon id="reference"/>ফসলের রোগের উদাহরণ</h1><p>শেখার জন্য উৎসে চিহ্নিত রোগের ছবি। আপনার গাছের সঙ্গে মিল মানেই একই রোগ নয়। এখানে ছবি আপলোড বা স্বয়ংক্রিয় রোগ শনাক্তকরণ নেই।</p><FarmContext {...farm} hideDistrict hideStage/>
 <div className="reference-list">{records.filter(r=>r.crop===farm.crop).map(r=><article key={r.id} className="reference-entry"><PhotoGallery record={r}/><div><h2>{r.name_bn}</h2><p lang="en">{r.name_en}</p><p>{r.description_bn}</p><p>{r.precaution_bn}</p><p className="quiet">{r.scope_bn}</p>{r.source_ids.map(id=>{const s=health.sources.find(s=>s.id===id);return s&&<p key={id}><a href={s.url} target="_blank" rel="noreferrer">{s.title}</a></p>;})}</div></article>)}</div>{farm.crop&&<button type="button" className="secondary-action reference-change-crop" onClick={changeCrop}><ArrowUp size={18} strokeWidth={1.5} aria-hidden="true"/>ফসল পরিবর্তন করুন</button>}</main>;
}

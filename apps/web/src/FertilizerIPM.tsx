import FertilizerDiagram from './FertilizerDiagram';
import {CallCenter,ReadAloud} from './AdviceActions';
import {apiError} from './apiError';
import {useEffect, useRef, useState} from 'react';
import {CloudRain, ShieldCheck} from 'lucide-react';
import {FeatureIcon, PageReturn} from './ApplicationShell';
import FarmContext, {type FarmProps} from './FarmContext';
import WeatherOutlook from './WeatherOutlook';
import type {components} from './api-schema';
import {bnNumber} from './dates';

type Options = components['schemas']['GuideOptions'];
type Guide = components['schemas']['GuideResult'];
type Request = components['schemas']['GuideRequest'];
const modes = {fertilizer:'সুষম সার নির্দেশিকা',ipm:'নিরাপদ IPM ও বালাইনাশক'};

function NutrientTable({table}:{table: components['schemas']['Reference']}) {
  return <details className="input-reference">
    <summary>মাটি পরীক্ষা অনুযায়ী সাধারণ রেফারেন্স মাত্রা</summary>
    <p>প্রতিটি পুষ্টি উপাদানের জন্য মাটি পরীক্ষার আলাদা শ্রেণি দেখুন। এগুলো পুরো মৌসুমের পুষ্টি উপাদান, বস্তার সারের ওজন বা এক কিস্তির পরিমাণ নয়।</p>
    <table>
      <caption>পুষ্টি উপাদান · কেজি/হেক্টর</caption>
      <thead><tr><th scope="col">উপাদান</th>
        {table.classes_bn.map(label=><th scope="col" key={label}>{label}</th>)}
      </tr></thead>
      <tbody>{table.nutrients.map(n=><tr key={n.symbol}>
        <th scope="row">{n.name_bn} <span lang="en">({n.symbol})</span></th>
        {n.ranges.map((r,i)=><td key={i} data-class={table.classes_bn[i]}>
          {r?.replace(/[0-9]/g,d=>bnNumber(Number(d))) ?? '—'}
        </td>)}
      </tr>)}</tbody>
    </table>
    <p className="quiet">ড্যাশ চিহ্নের অর্থ সারণিতে ওই ঘরের মাত্রা দেওয়া নেই। নিজে থেকে পণ্যের ওজনে রূপান্তর করবেন না।</p>
  </details>;
}

function Result({guide,crop,district}:{guide:Guide;crop?:string;district?:string}) {
  const heading=useRef<HTMLHeadingElement>(null);
  useEffect(()=>{
    const frame=requestAnimationFrame(()=>{
      heading.current?.scrollIntoView({block:'start'});
      heading.current?.focus({preventScroll:true});
    });
    return()=>cancelAnimationFrame(frame);
  },[guide]);
  const f=guide.fertilizer;
  const noForecast=(district ? district+' জেলার পূর্বাভাস পাওয়া যায়নি।' : 'জেলা বাছাই না করায় পূর্বাভাস দেখা হয়নি।')+' কাজের আগে স্থানীয় আবহাওয়া যাচাই করুন।';
  const rainCaution='পূর্বাভাসে বৃষ্টি থাকলেই এই বার্তা আসে। বৃষ্টি ভারী হবে কি না স্থানীয়ভাবে যাচাই করুন।';
  const condition=f?.products_bn.length?'মাটি পরীক্ষায় প্রয়োজন হলে':'এ ধাপে নতুন করে সার নয়';
  const ipmNote='এটি নিশ্চিত রোগ নির্ণয় নয়। চার ধাপে নিরাপদ করণীয় দেখুন।';
  return <section className="input-result" aria-labelledby="guide-title">
    <h2 id="guide-title" tabIndex={-1} ref={heading}>{crop} · {guide.stage_bn}</h2>
    {guide.weather_warning_bn && <aside className="input-rain">
      <h3><CloudRain aria-hidden="true"/>আবহাওয়া সতর্কতা · {district}</h3>
      <p>{guide.weather_warning_bn}</p>
      <p>{rainCaution}</p>
    </aside>}
    <ReadAloud parts={[
      crop,guide.stage_bn,guide.weather_warning_bn,guide.weather_warning_bn?rainCaution:null,
      guide.weather.status!=='available'?noForecast:null,guide.safety_bn,
      ...(f ? [f.reference?.scope_bn,condition,f.products_bn.join(', '),f.timing_bn,f.placement_bn,f.disclaimer_bn]
        : [guide.issue_bn,ipmNote,...guide.ipm_steps.flatMap(s=>[s.title_bn,s.text_bn])]),
    ]}/>
    {guide.weather.status==='available' ?
      <details className="input-reference">
        <summary>{district} জেলার পূর্বাভাসের সব সময়কাল দেখুন</summary>
        <WeatherOutlook weather={guide.weather} district={district}/>
      </details> :
      <p className="quiet">{noForecast}</p>}
    <div className="input-safety"><ShieldCheck aria-hidden="true"/><p>{guide.safety_bn}</p></div>
    {f ? <>
      {f.reference&&<p className="input-scope">{f.reference.scope_bn}</p>}
      <h3>{condition}</h3>
      {f.products_bn.length>0 && <ul className="input-products">{f.products_bn.map(product=><li key={product}>{product}</li>)}</ul>}
      <dl><dt>কখন</dt><dd>{f.timing_bn}</dd><dt>কোথায় ও কীভাবে</dt><dd>{f.placement_bn}</dd></dl>
      {f.products_bn.length>0&&guide.growth_stage!=='harvest'&&<FertilizerDiagram crop={guide.crop} stage={guide.growth_stage}/>}
      <p className="soil-disclaimer">{f.disclaimer_bn}</p>
      {f.reference && <NutrientTable table={f.reference}/>}
    </> : <>
      <h3>{guide.issue_bn}</h3>
      <p>{ipmNote}</p>
      <ol className="ipm-steps">{guide.ipm_steps.map((s,i)=><li key={s.title_bn}>
        <span aria-hidden="true">{bnNumber(i+1)}</span>
        <div><h4>{s.title_bn}</h4><p>{s.text_bn}</p>{i===1&&<CallCenter/>}</div>
      </li>)}</ol>
    </>}
    <p className="quiet">{guide.review_status}</p>
    <details className="input-reference">
      <summary>তথ্যসূত্র ও প্রযোজ্যতা</summary>
      {guide.sources.map(s=><div key={s.id}>
        <a href={s.url} target="_blank" rel="noreferrer">{s.title}</a>
        <p className="quiet">{s.scope_bn}</p>
      </div>)}
    </details>
  </section>;
}

export default function FertilizerIPM({farm}:{farm:FarmProps}) {
  const {crop,district,stage}=farm;
  const [mode,setMode]=useState<Guide['mode']>('fertilizer');
  const [issue,setIssue]=useState('');
  const [options,setOptions]=useState<Options>();
  const [retry,setRetry]=useState(0);
  const [guide,setGuide]=useState<Guide>();
  const [error,setError]=useState('');
  const [busy,setBusy]=useState(false);
  const request=useRef<AbortController|null>(null);
  const current=options?.crop===crop ? options : undefined;

  useEffect(()=>{
    setOptions(undefined);
    if(!crop)return;
    const controller=new AbortController();
    let active=true;
    const timeout=setTimeout(()=>controller.abort(),8000);
    fetch('/api/v1/inputs/options?crop='+crop,{signal:controller.signal})
      .then(r=>{if(!r.ok)throw Error();return r.json();})
      .then(data=>{if(active)setOptions(data);})
      .catch(()=>{if(active)setError('তালিকা পাওয়া যায়নি।');})
      .finally(()=>clearTimeout(timeout));
    return ()=>{active=false;clearTimeout(timeout);controller.abort();};
  },[crop,retry]);
  useEffect(()=>()=>request.current?.abort(),[]);
  function clear(){
    setGuide(undefined);
    setError('');
  }
  async function submit(){
    if(!crop||!current||busy)return;
    const data:Request={crop,mode,growth_stage:stage,issue_id:mode==='ipm'?issue:undefined,district_id:district||undefined};
    clear();
    setBusy(true);
    const controller=new AbortController();
    request.current=controller;
    const fallback='এখন নির্দেশিকা পাওয়া যাচ্ছে না। একটু পরে চেষ্টা করুন।';
    const timeout=setTimeout(()=>controller.abort(),16000);
    try{
      const response=await fetch('/api/v1/inputs/guide',{
        method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data),signal:controller.signal,
      });
      if(!response.ok){setError(await apiError(response,fallback));return;}
      setGuide(await response.json());
    }catch{
      setError(fallback);
    }finally{
      clearTimeout(timeout);
      setBusy(false);
    }
  }

  return <main id="main-content" tabIndex={-1} className="app-main assistant-page inputs-page">
    <PageReturn/>
    <h1><FeatureIcon id="inputs"/>সার ও বালাই ব্যবস্থাপনা</h1>
    <p>ফসলের ধাপ মিলিয়ে নির্দেশিকা দেখুন। জেলা বেছে নিলে বৃষ্টির পূর্বাভাসও যাচাই করা হবে।</p>
    <div className="input-modes" role="group" aria-label="নির্দেশিকার ধরন">
      {(['fertilizer','ipm'] as const).map(id=><button key={id} type="button" disabled={busy}
        aria-pressed={id===mode} onClick={()=>{if(id!==mode){setMode(id);if(current)clear();}}}>{modes[id]}</button>)}
    </div>
    <form onSubmit={e=>{e.preventDefault();void submit();}}>
      <FarmContext {...farm} cropFirst hideStage optionalDistrict disabled={busy}
        districtHint="ঐচ্ছিক। জেলার পূর্বাভাস মাঠের মাপ নয়।"
        onCrop={v=>{clear();setIssue('');farm.onCrop(v);}}
        onDistrict={v=>{if(current)clear();farm.onDistrict(v);}}/>
      {crop&&!current&&!error&&<p role="status">তালিকা আনা হচ্ছে…</p>}
      {current&&<div className="farm-context">
        <div className="farm-field"><label htmlFor="stage">ফসলের ধাপ</label>
          <select id="stage" required disabled={busy} value={stage==='unknown'?'':stage}
            onChange={e=>{clear();farm.onStage(e.target.value);}}>
            <option value="">ধাপ বেছে নিন</option>
            {Object.entries(current.stages).map(([id,label])=><option key={id} value={id}>{label}</option>)}
          </select>
        </div>
        {mode==='ipm'&&<div className="farm-field"><label htmlFor="issue">মাঠে কী দেখছেন?</label>
          <select id="issue" required disabled={busy} value={issue} onChange={e=>{clear();setIssue(e.target.value);}}>
            <option value="">সমস্যা বেছে নিন</option>
            {Object.entries(current.issues).map(([id,label])=><option key={id} value={id}>{label}</option>)}
          </select>
        </div>}
      </div>}
      {error&&<p role="alert">{error}</p>}
      {error&&!current?<button type="button" className="secondary-action" onClick={()=>{clear();setRetry(x=>x+1);}}>আবার চেষ্টা করুন</button>:
        <button className="submit" aria-busy={busy} disabled={busy||!current?.stages[stage]||(mode==='ipm'&&!issue)}>
          {busy?'নির্দেশিকা আনা হচ্ছে…':error?'আবার চেষ্টা করুন':'নির্দেশিকা দেখুন'}
        </button>}
    </form>
    {guide&&<Result guide={guide} crop={farm.crops.find(c=>c.id===crop)?.label_bn}
      district={farm.districts.find(d=>d.id===district)?.label_bn}/>}
  </main>;
}

import {useId} from 'react';
import type {components} from './api-schema';
import {bangladeshTime as when,bnNumber as number,bangladeshDate} from './dates';

type Weather=components['schemas']['Weather'];
type Period=components['schemas']['ForecastPeriod'];
const n=(v?:number|null)=>v==null?'অজানা':number(v);
const ordinal=['১ম','২য়','৩য়'];

function coverage(period:Period) {
  const hours=(Date.parse(period.end)-Date.parse(period.start))/3600000;
  return {
    full:period.complete&&hours===24,
    duration:Number.isFinite(hours)&&hours>0?number(hours)+' ঘণ্টা':'সময়কাল অজানা',
  };
}

function ForecastChart({periods}:{periods:Period[]}) {
  const hatch=useId();
  const peak=Math.max(...periods.map(p=>p.precipitation_mm??0))||1;
  const temperatures=periods.flatMap(p=>[p.temperature_min_c,p.temperature_max_c])
    .filter((t):t is number=>t!=null);
  const low=temperatures.length?Math.min(...temperatures):0;
  const high=temperatures.length?Math.max(...temperatures):0;
  const position=(t:number)=>high===low?223:248-50*(t-low)/(high-low);
  const description=periods.map((p,i)=>{
    const {full,duration}=coverage(p);
    return `${ordinal[i]} সময়কাল, ${full?'সম্পূর্ণ':'আংশিক'} ${duration}, বৃষ্টি ${n(p.precipitation_mm)} মিমি, তাপমাত্রা ${n(p.temperature_min_c)}–${n(p.temperature_max_c)} °C`;
  }).join('। ');

  return <figure className="forecast-chart">
    <figcaption>এক নজরে বৃষ্টি ও তাপমাত্রা</figcaption>
    <svg width="100%" height="292" role="img" aria-label={description}>
      <defs>
        <pattern id={hatch} width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="6" height="6" fill="var(--lime)"/>
          <path d="M 0 0 V 6" stroke="var(--forest)" strokeWidth="4"/>
        </pattern>
      </defs>
      <text x="0" y="24">বৃষ্টিপাত (মিমি)</text>
      <text x="0" y="168">তাপমাত্রা (°C)</text>
      {[76,108,140,198,223,248].map(y=>
        <line key={y} x1="0" x2="100%" y1={y} y2={y} stroke="var(--line)"/>
      )}
      {periods.map((p,i)=>{
        const {full,duration}=coverage(p);
        const x=(i+0.5)*100/periods.length+'%';
        const rain=p.precipitation_mm;
        const min=p.temperature_min_c;
        const max=p.temperature_max_c;
        const height=rain==null?0:64*rain/peak;
        return <g key={p.start} textAnchor="middle" data-coverage={full?'full':'partial'}>
          <text x={x} y="52" fontWeight="600">{ordinal[i]} · {full?'পূর্ণ':'আংশিক'}</text>
          {rain!=null&&<rect x={x} y={140-height} width="32" height={height}
            transform="translate(-16 0)" fill={full?'var(--leaf)':`url(#${hatch})`}/>}
          <text x={x} y={132-height}>{rain==null?'অজানা':n(rain)+' মিমি'}</text>
          {min!=null&&max!=null&&<>
            <line x1={x} x2={x} y1={position(min)} y2={position(max)}
              stroke="var(--forest)" strokeWidth="4" strokeDasharray={full?undefined:'5 3'}/>
            {[min,max].map((value,j)=><circle key={j} cx={x} cy={position(value)} r="5"
              stroke="var(--forest)" strokeWidth="2" fill={j?'var(--lime)':'white'}/>)}
          </>}
          <text x={x} y="187">{min==null||max==null?'অজানা':n(min)+'–'+n(max)}</text>
          <text x={x} y="280">{duration}</text>
        </g>;
      })}
    </svg>
    {periods.every(p=>p.precipitation_mm===0)&&
      <p>দেখানো সময়কালগুলোতে বৃষ্টির পূর্বাভাস নেই (০ মিমি)।</p>}
    {periods.some(p=>!coverage(p).full)&&
      <p>আংশিক সময়ের বৃষ্টি শুধু দেখানো ঘণ্টাগুলোর হিসাব। পুরো দিনের মোট বৃষ্টি নয়।</p>}
  </figure>;
}

export default function WeatherOutlook({weather:w,district,compact=false}:{weather:Weather;district?:string;compact?:boolean}){
  const periods=w.periods?.length?w.periods:w.forecast_start&&w.forecast_end?[{
    start:w.forecast_start,end:w.forecast_end,
    complete:(Date.parse(w.forecast_end)-Date.parse(w.forecast_start))===86400000,
    precipitation_mm:w.precipitation_mm,temperature_min_c:w.temperature_min_c,
    temperature_max_c:w.temperature_max_c,humidity_min_pct:w.humidity_min_pct,
    humidity_max_pct:w.humidity_max_pct
  }]:[];
  const content=<>
    <h3>স্থানীয় আবহাওয়ার পূর্বাভাস · {district}</h3>
    {w.status==='available'?<>
      {w.calendar_day&&<p className="forecast-reference-date">যে দিনের পূর্বাভাস: {bangladeshDate(w.calendar_day)}</p>}
      {!compact&&periods.length>0&&<ForecastChart periods={periods}/>}
      {(compact?periods.slice(0,1):periods).map((p,i)=>{
        const {full,duration}=coverage(p);
        return <section className="forecast-period" key={p.start}>
          <h4>{ordinal[i]} সময়কাল</h4>
          <p className="forecast-status">{full?'সম্পূর্ণ ২৪ ঘণ্টা':'আংশিক পূর্বাভাস'} · {duration}</p>
          <p>{when(p.start)} — {when(p.end)}</p>
          <dl>
            <div><dt>বৃষ্টিপাত</dt><dd>{n(p.precipitation_mm)} মিমি</dd></div>
            <div><dt>তাপমাত্রা</dt><dd>{n(p.temperature_min_c)}–{n(p.temperature_max_c)} °C</dd></div>
            <div><dt>আর্দ্রতা</dt><dd>{n(p.humidity_min_pct)}–{n(p.humidity_max_pct)}%</dd></div>
          </dl>
        </section>;
      })}
      {!periods.length&&<p>পূর্বাভাসের সময়কাল পাওয়া যায়নি।</p>}
      <p>{w.note_bn}</p>
      <p>তথ্য আনা হয়েছে: {when(w.retrieved_at)} · পূর্বাভাস তৈরি: {when(w.updated_at)}</p>
      <a href={w.source_url||'https://api.met.no/'} target="_blank" rel="noreferrer">MET Norway · সারাংশ</a> · <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC BY 4.0</a>
    </>:<p>{w.status==='disabled'?'সরাসরি পূর্বাভাস বন্ধ আছে।':'পূর্বাভাস পাওয়া যায়নি। আবহাওয়া অজানা ধরে নির্দেশনা দেওয়া হয়েছে।'}</p>}
  </>;
  return compact?<details className="weather assistant-weather" open>
    <summary><span>স্থানীয় আবহাওয়া</span><strong className="weather-district">জেলা: {district||'অজানা'}</strong></summary>
    <div>{content}</div>
  </details>:<section className="weather"><div>{content}</div></section>;
}

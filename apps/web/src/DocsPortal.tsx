import {apiError} from './apiError';
import {useEffect, useRef, useState} from 'react';
import {ArrowRight, Check, Copy, Play, RefreshCw} from 'lucide-react';
import type {components} from './api-schema';
import './docs.css';

type Summary=components['schemas']['SystemSummary'];
type Triage=components['schemas']['HealthResult'] & {prescription_issued:false};
const repo='https://github.com/durjoy-dip/foshol-sathi/blob/main/';
const sample={
  jsonrpc:'2.0',id:3,method:'tools/call',
  params:{name:'triage_crop_health',arguments:{
    crop:'aman',growth_stage:'vegetative',symptoms:['spots'],
    context_answers:{spread:'widespread',soil:'wet',irrigation:'recent'},
  }},
};
const flow=[
  ['Input','A grower selects a district, crop, stage and observations in Bangla.'],
  ['Rules','Python checks the crop and stage. Uncertain soil or dates prompt clarification.'],
  ['Weather','MET Norway forecasts are validated and cached. Partial periods stay labelled.'],
  ['Local AI','FLAN-T5 Small can reorder eligible cards on CPU. Source lookup covers timeouts.'],
  ['Safety','Python checks returned IDs and puts reported standing water first.'],
  ['Output','Farmers see cited actions, limits and referral steps. Agents get structured JSON.'],
];

function Command({label,command}:{label:string;command:string}){
  const [state,setState]=useState('Copy');
  const code=useRef<HTMLElement>(null);
  const timer=useRef<number>(undefined);
  useEffect(()=>()=>clearTimeout(timer.current),[]);
  async function copy(){
    try{
      await navigator.clipboard.writeText(command);
      if(!code.current)return;
      clearTimeout(timer.current);
      setState('Copied');
      timer.current=window.setTimeout(()=>setState('Copy'),2000);
    }catch{
      if(!code.current)return;
      clearTimeout(timer.current);
      const range=document.createRange();
      range.selectNodeContents(code.current);
      const selection=window.getSelection();
      selection?.removeAllRanges();
      selection?.addRange(range);
      setState('Copy manually');
    }
  }
  return <div className="docs-command">
    <div><strong>{label}</strong><button type="button" onClick={copy} aria-label={'Copy '+label}>
      {state==='Copied'?<Check size={16}/>:<Copy size={16}/>}<span aria-live="polite">{state}</span>
    </button></div>
    <pre><code ref={code}>{command}</code></pre>
  </div>;
}

function McpCheck({version}:{version:string}){
  const [busy,setBusy]=useState(false);
  const [reply,setReply]=useState<Triage>();
  const [error,setError]=useState('');
  const controller=useRef<AbortController|null>(null);
  useEffect(()=>()=>controller.current?.abort(),[]);
  async function run(){
    if(controller.current)return;
    const request=new AbortController();
    controller.current=request;
    setBusy(true);
    setReply(undefined);
    setError('');
    const fallback='The live check could not verify a grounded response. Please retry.';
    const timer=setTimeout(()=>request.abort(),12000);
    try{
      const response=await fetch('/mcp',{
        method:'POST',signal:request.signal,body:JSON.stringify(sample),
        headers:{'Content-Type':'application/json','Accept':'application/json, text/event-stream','MCP-Protocol-Version':version},
      });
      if(!response.ok){
        setError(await apiError(response,fallback,'en'));
        return;
      }
      const message=await response.json();
      const data=message?.result?.structuredContent;
      if(message?.jsonrpc!=='2.0'||message.id!==sample.id||message.result?.isError!==false||
        data?.crop!=='aman'||data?.triage_level!=='escalate'||data.diagnosis!==null||
        data.prescription_issued!==false||typeof data.action_bn!=='string'||
        typeof data.triage_label_bn!=='string'||!Array.isArray(data.sources)||!data.sources.length)throw Error();
      setReply(data);
    }catch{
      setError(fallback);
    }finally{
      clearTimeout(timer);
      controller.current=null;
      setBusy(false);
    }
  }
  return <section className="docs-check" aria-labelledby="check-title">
    <div>
      <h3 id="check-title">Try the Aman triage check</h3>
      <p>Leaf spots are widespread at tillering. The soil is wet after recent irrigation. The expected action is a local referral.</p>
      <p lang="bn">আমন ধানে পাতায় বাদামি দাগ ছড়িয়েছে। মাটি ভেজা, সম্প্রতি সেচ দেওয়া হয়েছে।</p>
    </div>
    <div>
      <button type="button" className="docs-action" aria-busy={busy} disabled={busy} onClick={run}>
        <Play size={18} aria-hidden="true"/>{busy?'Checking…':'Run Aman MCP check'}
      </button>
      <p>One fixed request per click. Farmer and MCP requests share a limit of 10 per minute per client.</p>
    </div>
    <div className="docs-response" role="status">
      {error&&<p>{error}</p>}
      {reply&&<>
        <h4>Verified response · {reply.triage_level}</h4>
        <p lang="bn">{reply.triage_label_bn}। {reply.action_bn}</p>
        <code>diagnosis = null · prescription_issued = false</code>
        <details><summary>Inspect returned JSON and sources</summary><pre>{JSON.stringify(reply,null,2)}</pre></details>
      </>}
    </div>
  </section>;
}

function Protocol({info}:{info:Summary}){
  const version=info.mcp_protocol_version;
  const init={jsonrpc:'2.0',id:1,method:'initialize',params:{
    protocolVersion:version,capabilities:{},clientInfo:{name:'finalist-check',version:'1.0'},
  }};
  const curl=(message:object)=>"curl -sS '"+window.location.origin+"/mcp' -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' -H 'MCP-Protocol-Version: "+version+"' --data '"+JSON.stringify(message)+"'";
  return <>
    <p>Use <code>POST /mcp</code> for stateless JSON-RPC 2.0 or connect a local client over stdio. The server supports MCP {version} and limits incoming messages to 64 KiB.</p>
    <McpCheck version={version}/>
    <div className="docs-tools">{Object.entries(info.mcp_tools).map(([name,description])=>
      <article key={name}><h3><code>{name}</code></h3><p>{description}</p></article>)}</div>
    <h3>Read-only resources</h3>
    {Object.entries(info.mcp_resources).map(([uri,label])=><p key={uri}><code>{uri}</code><br/>{label}</p>)}
    <details className="docs-commands">
      <summary>Copy commands for HTTP and stdio</summary>
      <p>Run the HTTP commands in order from a shell. Each POST uses one request. The initialized notification returns HTTP 202 with an empty body.</p>
      <Command label="Start an MCP session" command={[
        curl(init),curl({jsonrpc:'2.0',method:'notifications/initialized'}),
        curl({jsonrpc:'2.0',id:2,method:'tools/list'}),
      ].join('\n')}/>
      <Command label="Call Aman triage" command={curl(sample)}/>
      <Command label="List resources" command={curl({jsonrpc:'2.0',id:4,method:'resources/list'})}/>
      <Command label="Read crop registry" command={curl({jsonrpc:'2.0',id:5,method:'resources/read',params:{uri:'foshol://registry/crops-and-districts'}})}/>
      <Command label="Start stdio from the project environment" command="python -m services.mcp.server"/>
    </details>
  </>;
}

function Evidence(){
  return <section className="docs-section">
    <h2>Why photo diagnosis stays disabled</h2>
    <p>Two Bangladesh tomato image collections tested whether a classifier could safely reassure farmers. The labels came from dataset folders. Independent field diagnoses were unavailable.</p>
    <div className="docs-evidence">
      <article>
        <h3>Phase 3 · 60 external images</h3>
        <p>ResNet accepted 0/60. ConvNeXt accepted 15/60, all as healthy. Only 5/15 were correct (33.3% precision). Each model had 0/12 correct accepted bacterial cases.</p>
        <strong>10/48</strong>
        <p>Nonhealthy images accepted as healthy by ConvNeXt (20.8%). One scored 0.9668.</p>
        <a href={repo+'docs/PHASE3_FIELD_RESULTS.md'}>Read the Phase 3 report</a>
      </article>
      <article>
        <h3>Phase 8.6 · frozen ResNet-18</h3>
        <p>A trained linear head matched 151/272 internal images (55.51%, macro F1 0.4395). On the two compatible external labels it matched 4/24 (16.67%, macro F1 0.1818). Bacterial recall was 0/12.</p>
        <strong>0/60</strong>
        <p>External images accepted by the frozen safety rules. Precision was undefined. Even an aurora photo scored 0.9986 for healthy before rejection.</p>
        <a href={repo+'docs/PHASE86_DELIVERY.md'}>Read the Phase 8.6 report</a>
      </article>
    </div>
    <p lang="bn">ছবি বা লক্ষণ দেখে রোগ নিশ্চিত করা হয় না। সমস্যা ছড়ালে স্থানীয় কৃষি কর্মকর্তার পরামর্শ নিন।</p>
    <p>Uploads remain disabled. The assistant cannot invent advice, URLs, pesticide brands or chemical doses. Fertilizer cannot cure infections. Excess urea can worsen fungal sheath blight and bacterial leaf blight in rice.</p>
  </section>;
}

function Provenance(){
  return <section className="docs-section">
    <h2>Data, ownership and licensing</h2>
    <p>Farmers can use the app without accounts. The browser keeps the current conversation in memory and sends limited context to the service. Optional browser speech recognition may process audio externally. The app receives submitted text.</p>
    <dl className="docs-sources">
      <dt>Weather</dt><dd><a href="https://api.met.no/weatherapi/locationforecast/2.0/">MET Norway Locationforecast</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. The backend sends district reference coordinates and caches forecasts. The <a href="https://github.com/nuhil/bangladesh-geocode">Bangladesh Geocode</a> registry uses MIT-licensed data with documented point adjustments.</dd>
      <dt>Agronomy</dt><dd><a href="https://www.bamis.gov.bd/crops/view/74">BAMIS / DAE</a> and <a href="https://apps.barc.gov.bd/fertilizer_recommendation/FRG%20English%2030.10.2024.pdf">BARC FRG 2024</a> inform water, calendar and nutrient guidance. <a href="https://extension.umn.edu/disease-management/early-blight-tomato-and-potato">UMN</a> and <a href="https://extension.umd.edu/resource/bacterial-diseases-tomato">UMD</a> inform observation and prevention. Source links accompany the Bangla text.</dd>
      <dt>Images</dt><dd><a href="/licenses/DISEASE-IMAGES.txt">Wikimedia Commons credits</a> record authors, licences and modifications. Reference photos are for education. Research datasets and diagnostic weights stay outside the serving image.</dd>
      <dt>Local inference</dt><dd><a href="https://huggingface.co/google/flan-t5-small">Google FLAN-T5 Small</a> · Apache 2.0. The container includes a <a href={repo+'content/advisory-model.lock.json'}>pinned checkpoint</a> for offline ranking. It needs no hosted model API.</dd>
    </dl>
  </section>;
}

export default function DocsPortal(){
  const [info,setInfo]=useState<Summary>();
  const [ready,setReady]=useState('Checking');
  const [retry,setRetry]=useState(0);
  const [failed,setFailed]=useState(false);
  useEffect(()=>{
    const controller=new AbortController();
    let active=true;
    const timer=setTimeout(()=>controller.abort(),10000);
    setReady('Checking');
    setFailed(false);
    setInfo(undefined);
    async function read(path:string){
      const response=await fetch(path,{signal:controller.signal,cache:'no-store'});
      if(!response.ok)throw Error();
      return response.json();
    }
    const health=read('/readyz').then(r=>{
      if(active)setReady(r.status==='ready'?'Ready':'Unavailable');
    }).catch(()=>{if(active)setReady('Unavailable');});
    const metadata=read('/api/v1/system-summary').then(data=>{
      if(!data?.mcp_tools||!data?.mcp_resources||!data?.model_revision)throw Error();
      if(active)setInfo(data);
    }).catch(()=>{if(active)setFailed(true);});
    Promise.all([health,metadata]).finally(()=>clearTimeout(timer));
    return ()=>{active=false;clearTimeout(timer);controller.abort();};
  },[retry]);

  return <>
    <header className="docs-intro">
      <div><p className="docs-byline">Team Odyssey · AIBC 2026 finalist</p>
        <h1>Foshol Sathi</h1>
        <p lang="bn" className="docs-bangla">ফসলসাথী · আবহাওয়া বুঝে ফসলের যত্ন</p>
        <h2>AgriSphere AI · Climate Smart Farming</h2>
        <p>A district rain forecast leaves a farmer with a practical question. Should I change what I do in the field today? Foshol Sathi combines crop stage and local observations with weather to suggest specific checks in Bangla, on a phone, without a login.</p>
        <a className="docs-action" href="#/weather">Open crop care <ArrowRight size={18}/></a>
      </div>
      <aside className="docs-status" aria-labelledby="live-heading">
        <h2 id="live-heading">Live system status</h2>
        <div role="status">Readiness · <strong>{ready}</strong></div>
        {info&&<>
          <dl>{[
            ['App version',info.app_version],['AI configured',info.ai_configured?'Yes':'No'],
            ['Weather enabled',info.weather_enabled?'Yes':'No'],['Photo uploads',info.photo_upload_policy],
            ['Districts',info.district_count],['Crops',info.crop_count],['Regional calendars',info.regional_calendar_count],
            ['Reference images',info.disease_image_count],['MCP tools',info.mcp_tool_count],
          ].map(([key,v])=><div key={key}><dt>{key}</dt><dd>{v}</dd></div>)}</dl>
          <p>Configuration does not guarantee a live forecast or an inference on each request.</p>
        </>}
        {failed&&<p role="alert">System summary unavailable. MCP checks are paused.</p>}
        <button type="button" onClick={()=>setRetry(x=>x+1)}><RefreshCw size={16}/> Refresh status</button>
      </aside>
    </header>
    <section className="docs-section">
      <h2>From observation to action</h2>
      <p>A rain forecast alone cannot establish waterlogging. If a grower reports standing water, crop-specific water checks come first, even when the forecast is dry.</p>
      <ol className="docs-flow">{flow.map(([title,body],i)=><li key={title}>
        <span>0{i+1}</span><h3>{title}</h3><p>{body}</p>
      </li>)}</ol>
      {info&&<div className="docs-lock">
        <p>Knowledge version <code>{info.knowledge_version}</code></p>
        <p>Locked model <code>{info.model_repo}@{info.model_revision}</code></p>
        <p>{info.review_status}</p>
      </div>}
    </section>
    <section className="docs-section">
      <h2>Model Context Protocol</h2>
      <p>The same validated Python services answer requests from the app and MCP clients. Explore the <a href="/api/docs" target="_blank" rel="noreferrer">Swagger UI</a>, <a href="/api/redoc" target="_blank" rel="noreferrer">ReDoc</a> or <a href="/openapi.json" target="_blank" rel="noreferrer">OpenAPI schema</a>.</p>
      {info?<Protocol info={info}/>:<p>{failed?'Refresh system status to load the tool catalogue.':'Loading the tool catalogue…'}</p>}
    </section>
    <Evidence/>
    <Provenance/>
    <section className="docs-section">
      <h2>Scale, cost and field validation</h2>
      <p>The Azure Container Apps target is one worker, 2 vCPU, 4 GiB RAM and zero to one replica. Scale-to-zero trades idle compute for cold starts. Active CPU and memory time, requests, storage and network use drive cost. There is no per-token model fee.</p>
      <p>One inference runs at a time. More replicas would require coordinated admission limits and weather caching. Next steps are independent agronomic and Bangla review, farmer usability trials and a comparison of ranked cards with source lookup. Yield gains and the benefit of ranking remain unmeasured.</p>
    </section>
  </>;
}

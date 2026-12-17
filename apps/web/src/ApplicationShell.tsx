import { useEffect, useRef, useState, type ReactNode } from 'react';
import { ArrowLeft, FlaskConical, Images, CalendarDays, CloudSun, Leaf, MessagesSquare, Sprout } from 'lucide-react';

export type FeatureId = 'home' | 'climate' | 'assistant' | 'health' | 'calendar' | 'reference' | 'inputs' | 'docs';
export const features = [
  { id: 'climate', href: '#/weather', label: 'আবহাওয়া ও ফসলের যত্ন', icon: CloudSun },
  { id: 'assistant', href: '#/assistant', label: 'কৃষি সহায়ক', icon: MessagesSquare },
  { id: 'health', href: '#/health', label: 'ফসলের স্বাস্থ্য', icon: Leaf },
  { id: 'calendar', href: '#/calendar', label: 'ফসলের ক্যালেন্ডার', icon: CalendarDays },
  { id: 'reference', href: '#/reference', label: 'ফসলের রোগের উদাহরণ', icon: Images },
  { id: 'inputs', href: '#/inputs', label: 'সার ও বালাই ব্যবস্থাপনা', icon: FlaskConical },
] as const;

export default function ApplicationShell({ active, children }: { active: FeatureId; children: ReactNode }) {
  const [menuOpen,setMenuOpen]=useState(false);
  const menuButton=useRef<HTMLButtonElement>(null);
  useEffect(()=>{setMenuOpen(false);},[active]);
  useEffect(()=>{const media=window.matchMedia('(min-width: 768px)');const close=()=>setMenuOpen(false);media.addEventListener('change',close);return()=>media.removeEventListener('change',close);},[]);
  const previous = useRef(active);
  const header = useRef<HTMLElement>(null);
  useEffect(()=>{const update=()=>document.documentElement.style.setProperty('--header-height',`${header.current?.getBoundingClientRect().height||96}px`);const observer=new ResizeObserver(update);if(header.current)observer.observe(header.current);update();return()=>observer.disconnect();},[]);
  useEffect(() => {
    document.title = active==='docs'?'Live Docs | Foshol Sathi':active==='home'?'ফসলসাথী':`${features.find(f => f.id === active)?.label} | ফসলসাথী`;
    if (previous.current !== active) {
      window.scrollTo({ top: 0, behavior: 'auto' });
      document.getElementById('main-content')?.focus({ preventScroll: true });
    }
    previous.current = active;
  }, [active]);
  return <div className="site-frame">
    <a className="skip-link" href="#main-content" onClick={e => {
      e.preventDefault();
      const main = document.getElementById('main-content');
      main?.focus();
      main?.scrollIntoView({ block: 'start' });
    }}>মূল বিষয়বস্তুতে যান</a>
    <header className="app-header" ref={header} onKeyDown={e=>{if(e.key==='Escape'&&menuOpen){setMenuOpen(false);menuButton.current?.focus();}}} onBlur={e=>{if(!e.currentTarget.contains(e.relatedTarget as Node))setMenuOpen(false);}}>
      <a href={window.location.pathname==='/docs'?'/':'#'} className="brand" aria-label="ফসলসাথী হোম">
        <span className="brand-mark"><Sprout size={22} aria-hidden="true" /></span>
        <span>ফসলসাথী</span>
      </a>
      <button ref={menuButton} type="button" className="menu-toggle" aria-label={menuOpen?'মেনু বন্ধ করুন':'মেনু খুলুন'} aria-expanded={menuOpen} aria-controls="primary-navigation" onClick={()=>setMenuOpen(v=>!v)}><span className="hamburger-lines" aria-hidden="true"><span/><span/><span/></span></button>
      <nav id="primary-navigation" className={`primary-nav ${menuOpen?'is-open':''}`} aria-label="প্রধান সুবিধা">
        {features.map(({ id, href, label, icon: Icon }) => <a key={id} href={href}
          onClick={()=>setMenuOpen(false)} aria-current={active === id ? 'page' : undefined}>
          <Icon size={18} aria-hidden="true" /><span>{label}</span>
        </a>)}
      </nav>
    </header>
    {children}
    <footer className="app-footer">
      <p>তথ্যসূত্রের আলোকে, ফসলের যত্নে</p>
      <a className="docs-link" href="#/docs" aria-current={active==='docs'?'page':undefined}>ডকুমেন্টেশন / Live Docs</a>
      <a href="/licenses/PHOTOGRAPHY.txt" target="_blank" rel="noreferrer">ছবির উৎস ও স্বীকৃতি</a>
    </footer>
  </div>;
}

export function FeatureIcon({id}:{id:Exclude<FeatureId,'home'|'docs'>}){const Icon=features.find(f=>f.id===id)!.icon;return <Icon className="feature-icon" size={24} strokeWidth={1.5} aria-hidden="true"/>;}

export function PageReturn(){return <a className="page-return" href="#/weather"><ArrowLeft size={18} aria-hidden="true"/>আবহাওয়া ও যত্ন</a>;}

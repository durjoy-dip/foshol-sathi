import { useEffect, useRef, type ReactNode } from 'react';
import { CalendarDays, CloudSun, Leaf, MessagesSquare, Sprout } from 'lucide-react';

export type FeatureId = 'climate' | 'assistant' | 'health' | 'calendar';
export const features = [
  { id: 'climate', href: '#care', label: 'আবহাওয়া ও ফসলের যত্ন', icon: CloudSun },
  { id: 'assistant', href: '#/assistant', label: 'কৃষি সহায়ক', icon: MessagesSquare },
  { id: 'health', href: '#/health', label: 'ফসলের স্বাস্থ্য', icon: Leaf },
  { id: 'calendar', href: '#/calendar', label: 'ফসলের ক্যালেন্ডার', icon: CalendarDays },
] as const;

export default function ApplicationShell({ active, children }: { active: FeatureId; children: ReactNode }) {
  const previous = useRef(active);
  const header = useRef<HTMLElement>(null);
  useEffect(()=>{const update=()=>document.documentElement.style.setProperty('--header-height',`${header.current?.getBoundingClientRect().height||96}px`);const observer=new ResizeObserver(update);if(header.current)observer.observe(header.current);update();return()=>observer.disconnect();},[]);
  useEffect(() => {
    document.title = `${features.find(f => f.id === active)?.label} · ফসলসাথী`;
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
    <header className="app-header" ref={header}>
      <a href="#" className="brand" aria-label="ফসলসাথী হোম">
        <span className="brand-mark"><Sprout size={22} aria-hidden="true" /></span>
        <span>ফসলসাথী</span>
      </a>
      <nav className="primary-nav" aria-label="প্রধান সুবিধা">
        {features.map(({ id, href, label, icon: Icon }) => <a key={id} href={href}
          aria-current={active === id ? 'page' : undefined}>
          <Icon size={18} aria-hidden="true" /><span>{label}</span>
        </a>)}
      </nav>
    </header>
    {children}
    <footer className="app-footer">
      <a className="footer-brand" href="#"><Sprout size={18} aria-hidden="true" />ফসলসাথী</a>
      <p>তথ্যসূত্রের আলোকে, ফসলের যত্নে</p>
      <a href="/licenses/PHOTOGRAPHY.txt" target="_blank" rel="noreferrer">ছবির উৎস ও স্বীকৃতি</a>
    </footer>
  </div>;
}

import {useEffect, useRef, useState} from 'react';
import type {components} from './api-schema';
import {bnNumber} from './dates';

type Answer = components['schemas']['ChatResult'];

function spokenRange(label: string, low: number|null|undefined, high: number|null|undefined, unit: string) {
  if (low == null) return high == null ? '' : `সর্বোচ্চ ${label} ${bnNumber(high)} ${unit}`;
  if (high == null) return `সর্বনিম্ন ${label} ${bnNumber(low)} ${unit}`;
  const range = low === high ? bnNumber(low) : `${bnNumber(low)} থেকে ${bnNumber(high)}`;
  return `${label} ${range} ${unit}`;
}

type Weather = Answer['weather'];
type Measures = Pick<Weather, 'precipitation_mm'|'temperature_min_c'|'temperature_max_c'|'humidity_min_pct'|'humidity_max_pct'>;

function spokenMeasures(p: Measures) {
  return [
    p.precipitation_mm == null ? '' : `বৃষ্টিপাত ${bnNumber(p.precipitation_mm)} মিলিমিটার`,
    spokenRange('তাপমাত্রা', p.temperature_min_c, p.temperature_max_c, 'ডিগ্রি সেলসিয়াস'),
    spokenRange('আর্দ্রতা', p.humidity_min_pct, p.humidity_max_pct, 'শতাংশ'),
  ].filter(Boolean).join(', ');
}

export function spokenForecast(weather: Weather) {
  if (weather.status !== 'available') return ['পূর্বাভাস পাওয়া যায়নি। স্থানীয় আবহাওয়া যাচাই করুন।'];
  if (!weather.periods?.length) return [spokenMeasures(weather) || 'পূর্বাভাসের সময়কাল পাওয়া যায়নি।'];
  return weather.periods.map((period, i) => {
    const hours = (Date.parse(period.end) - Date.parse(period.start)) / 3600000;
    const duration = hours > 0 ? bnNumber(hours) + ' ঘণ্টার ' : '';
    const partial = period.complete && hours === 24 ? '' : 'আংশিক ';
    return `সময়কাল ${bnNumber(i+1)}, ${duration}${partial}পূর্বাভাস, ${spokenMeasures(period)}`;
  });
}

export function formatSpokenAnswer({answer}: {answer: Answer}, districtLabel?: string) {
  const parts = [answer.answer_bn];
  const {weather} = answer;
  const first = weather.periods?.[0];
  if (['rain', 'temperature'].includes(answer.topic) && weather.status === 'available' && first) {
    const measures = spokenMeasures(first);
    if (measures) {
      const district = districtLabel ? districtLabel + ' জেলায় ' : '';
      const windowLabel = first.complete ? '' : 'আংশিক পূর্বাভাসে ';
      parts.push(district + windowLabel + measures + '।');
    }
  }
  for (const card of answer.advice ?? []) parts.push(card.title_bn, card.text_bn);
  if (answer.clarification_bn) parts.push(answer.clarification_bn);
  return formatSpokenText(parts);
}

// Callers select the guidance fields only, excluding attribution and UI metadata.
export function formatSpokenText(parts: (string|null|undefined)[]) {
  return parts.map(text => text?.replace(/https?:\/\/\S+/gi, '').trim() ?? '').filter(Boolean)
    .map(text => /[।?!]$/.test(text) ? text : text + '।')
    .join(' ')
    .replace(/([0-9০-৯])\s*[–—-]\s*(?=[0-9০-৯])/g, '$1 থেকে ')
    .replace(/°\s*C/gi, ' ডিগ্রি সেলসিয়াস')
    .replace(/মিমি/g, ' মিলিমিটার')
    .replace(/%/g, ' শতাংশ')
    .replace(/[–—]/g, ' ')
    .replace(/\s+/g, ' ').trim();
}

// Chromium still exposes the prefixed recognition API on some devices.
type Recognition = {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  start(): void;
  stop(): void;
  abort(): void;
  onresult: (event: {results: SpeechRecognitionResultList}) => void;
  onerror: (event: {error: string}) => void;
  onend: () => void;
};
type SpeechWindow = Window & {
  SpeechRecognition?: new () => Recognition;
  webkitSpeechRecognition?: new () => Recognition;
};

const browser = window as SpeechWindow;
const Recognizer = browser.SpeechRecognition ?? browser.webkitSpeechRecognition;
const synthesis = window.speechSynthesis;

export function useBanglaSpeech(setQuestion?: (text: string) => void) {
  const active = useRef<Recognition | null>(null);
  const utterance = useRef<SpeechSynthesisUtterance | null>(null);
  const [listening, setListening] = useState(false);
  const [status, setStatus] = useState('');
  const [voice, setVoice] = useState<SpeechSynthesisVoice>();
  const [reading, setReading] = useState<number | null>(null);

  function stopReading() {
    if (utterance.current) {
      utterance.current = null;
      synthesis.cancel();
      setReading(null);
    }
  }

  function reset() {
    const session = active.current;
    active.current = null;
    session?.abort();
    setListening(false);
    setStatus('');
    stopReading();
  }

  useEffect(() => {
    if (!synthesis || !window.SpeechSynthesisUtterance) return;
    function updateVoices() {
      const voices = synthesis.getVoices();
      const matched = ['bn-bd', 'bn-in', 'bn'].map(lang =>
        voices.find(v => v.lang.toLowerCase().replace('_', '-') === lang)
      ).find(Boolean) ?? voices.find(v => v.lang.toLowerCase().replace('_', '-').startsWith('bn-'));
      if (!matched) stopReading();
      setVoice(matched);
    }
    updateVoices();
    synthesis.addEventListener?.('voiceschanged', updateVoices);
    return () => synthesis.removeEventListener?.('voiceschanged', updateVoices);
  }, []);

  useEffect(() => reset, []);

  function toggleMic(draft: string) {
    if (!Recognizer || !setQuestion) return;
    if (active.current) {
      active.current.stop();
      return;
    }
    stopReading();
    try {
      const session = new Recognizer();
      active.current = session;
      session.lang = 'bn-BD';
      session.interimResults = true;
      session.continuous = false;
      let heard = false;
      session.onresult = ({results}) => {
        if (active.current !== session) return;
        // A result list includes earlier segments and replaces interim hypotheses.
        const speech = Array.from(results, result => result[0].transcript.trim()).join(' ');
        const next = [draft.trimEnd(), speech].filter(Boolean).join(' ');
        if (next.length > 600) {
          reset();
          setQuestion(draft);
          setStatus('প্রশ্নটি বেশি বড়। ৬০০ অক্ষরের মধ্যে আবার বলুন।');
          return;
        }
        heard = !!speech.trim();
        setQuestion(heard ? next : draft);
      };
      session.onerror = ({error}) => {
        if (active.current !== session) return;
        active.current = null;
        setListening(false);
        setStatus(error === 'not-allowed' || error === 'service-not-allowed'
          ? 'মাইক্রোফোনের অনুমতি পাওয়া যায়নি। প্রশ্ন লিখে পাঠাতে পারেন।'
          : 'কথা শোনা যায়নি। আবার বলুন বা লিখে পাঠান।');
      };
      session.onend = () => {
        if (active.current !== session) return;
        active.current = null;
        setListening(false);
        setStatus(heard ? 'পাঠানোর আগে প্রশ্নটি মিলিয়ে নিন।' : 'কথা শোনা যায়নি। আবার বলুন বা লিখুন।');
      };
      setListening(true);
      setStatus('শুনছি…');
      session.start();
    } catch {
      reset();
      setStatus('মাইক্রোফোন চালু করা যায়নি। প্রশ্ন লিখে পাঠাতে পারেন।');
    }
  }

  function read(id: number, text: string) {
    stopReading();
    if (reading === id || !voice || listening) return;
    const message = new SpeechSynthesisUtterance(text);
    message.voice = voice;
    message.lang = voice.lang;
    message.onend = message.onerror = () => {
      if (utterance.current === message) {
        utterance.current = null;
        setReading(null);
      }
    };
    utterance.current = message;
    setReading(id);
    synthesis.speak(message);
  }

  return {canListen: !!Recognizer, listening, status, toggleMic, canRead: !!voice, reading, read, reset};
}

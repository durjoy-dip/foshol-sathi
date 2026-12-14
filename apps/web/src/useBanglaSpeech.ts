import {useEffect, useRef, useState} from 'react';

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

export function useBanglaSpeech(setQuestion: (text: string) => void) {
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
      setVoice(['bn-bd', 'bn-in', 'bn'].map(lang =>
        voices.find(v => v.lang.toLowerCase().replace('_', '-') === lang)
      ).find(Boolean));
    }
    updateVoices();
    synthesis.addEventListener?.('voiceschanged', updateVoices);
    return () => synthesis.removeEventListener?.('voiceschanged', updateVoices);
  }, []);

  useEffect(() => reset, []);

  function toggleMic(draft: string) {
    if (!Recognizer) return;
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

/**
 * Bilingual (Telugu / English) Web Speech API service.
 * Zero external dependencies — uses built-in browser SpeechRecognition & SpeechSynthesis.
 */

function stripMarkdownForSpeech(text) {
  return String(text || '')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/\$\$?([^$]+)\$\$?/g, '$1')
    .replace(/[#*`_~>|]/g, ' ')
    .replace(/https?:\/\/\S+/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

export function isRecognitionSupported() {
  if (typeof window === 'undefined') return false;
  return Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);
}

export function isSynthesisSupported() {
  if (typeof window === 'undefined') return false;
  return Boolean('speechSynthesis' in window && typeof window.SpeechSynthesisUtterance === 'function');
}

export function createRecognizer({ language = 'te', onResult, onError, onEnd } = {}) {
  if (!isRecognitionSupported()) return null;
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const recognizer = new SpeechRecognition();
  recognizer.continuous = false;
  recognizer.interimResults = true;
  recognizer.lang = language === 'te' ? 'te-IN' : 'en-IN';

  recognizer.onresult = (event) => {
    let interim = '';
    let finalText = '';
    for (let i = event.resultIndex; i < event.results.length; i += 1) {
      const chunk = event.results[i][0]?.transcript || '';
      if (event.results[i].isFinal) {
        finalText += chunk;
      } else {
        interim += chunk;
      }
    }
    onResult?.({ final: finalText.trim(), interim: interim.trim() });
  };

  recognizer.onerror = (event) => {
    onError?.(event?.error || 'unknown');
  };

  recognizer.onend = () => {
    onEnd?.();
  };

  return recognizer;
}

export function speakText({ text, language = 'te', rate = 0.9, onStart, onEnd } = {}) {
  if (!isSynthesisSupported()) {
    onEnd?.();
    return false;
  }

  window.speechSynthesis.cancel();
  const cleanText = stripMarkdownForSpeech(text);
  if (!cleanText) {
    onEnd?.();
    return false;
  }

  const utterance = new window.SpeechSynthesisUtterance(cleanText);
  utterance.rate = rate;
  utterance.pitch = 1.0;

  const voices = window.speechSynthesis.getVoices?.() || [];
  const preferredLang = language === 'te' ? 'te-IN' : 'en-IN';
  const teluguVoice = voices.find(
    (v) => v.lang?.toLowerCase().startsWith('te') || v.lang?.toUpperCase().includes('TEL')
  );
  const indianEnglishVoice = voices.find(
    (v) => v.lang?.toLowerCase() === 'en-in' || v.lang?.toLowerCase().startsWith('en-')
  );
  const fallbackIndianVoice = voices.find(
    (v) => v.lang?.includes('IN') || v.lang?.toLowerCase().startsWith('hi')
  );

  if (language === 'te' && teluguVoice) {
    utterance.voice = teluguVoice;
    utterance.lang = 'te-IN';
  } else if (language === 'en' && indianEnglishVoice) {
    utterance.voice = indianEnglishVoice;
    utterance.lang = indianEnglishVoice.lang || 'en-IN';
  } else if (fallbackIndianVoice) {
    utterance.voice = fallbackIndianVoice;
    utterance.lang = preferredLang;
  } else {
    utterance.lang = preferredLang;
  }

  utterance.onstart = () => onStart?.();
  utterance.onend = () => onEnd?.();
  utterance.onerror = () => onEnd?.();

  window.speechSynthesis.speak(utterance);
  return true;
}

export function stopSpeaking() {
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }
}

export const speechService = {
  isRecognitionSupported,
  isSynthesisSupported,
  createRecognizer,
  speakText,
  stopSpeaking,
};

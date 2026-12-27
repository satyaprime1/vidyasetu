import React, { useState, useEffect, useRef } from 'react';
import { Mic, MicOff, X, Send, Sparkles } from 'lucide-react';
import { createRecognizer, isRecognitionSupported } from '../../services/speechService';

const SAMPLE_PROMPTS = {
  te: [
    'బలం మరియు పీడనం అంటే ఏమిటి?',
    '2x + 5 = 15 సమీకరణాన్ని ఎలా సాధించాలి?',
    'కాంతి పరావర్తన నియమాలు ఏమిటి?',
    'అకరణీయ సంఖ్యలు ఉదాహరణలతో వివరించండి',
  ],
  en: [
    'Explain Force and Pressure simply',
    'How do I solve 2x + 5 = 15 step by step?',
    'What are the laws of reflection?',
    'Give examples of rational numbers',
  ],
};

export default function VoiceInputModal({
  isOpen,
  language = 'en',
  onClose,
  onSendQuestion,
}) {
  const [isRecording, setIsRecording] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [interimText, setInterimText] = useState('');
  const [errorMessage, setErrorMessage] = useState('');
  const recognizerRef = useRef(null);

  const stopListening = () => {
    if (recognizerRef.current) {
      try {
        recognizerRef.current.stop();
      } catch {
        // ignore stop errors
      }
      recognizerRef.current = null;
    }
    setIsRecording(false);
  };

  const startListening = () => {
    if (!isRecognitionSupported()) {
      setErrorMessage(
        language === 'te'
          ? 'మీ బ్రౌజర్‌లో వాయిస్ రికగ్నిషన్ సపోర్ట్ లేదు. క్రింది ఉదాహరణ ప్రశ్నను ఎంచుకోండి లేదా టైప్ చేయండి.'
          : 'Voice recognition is not supported in this browser. Pick a sample prompt below or type your question.'
      );
      return;
    }

    try {
      stopListening();
      const rec = createRecognizer({
        language,
        onResult: (data) => {
          if (data.final) {
            setTranscript((prev) => (prev ? `${prev} ${data.final}` : data.final));
            setInterimText('');
          } else {
            setInterimText(data.interim || '');
          }
        },
        onError: (err) => {
          if (err === 'not-allowed' || err === 'service-not-allowed') {
            setErrorMessage(
              language === 'te'
                ? 'దయచేసి బ్రౌజర్‌లో మైక్రోఫోన్ అనుమతి ఇవ్వండి.'
                : 'Please allow microphone permission in your browser.'
            );
          } else if (err === 'no-speech') {
            setErrorMessage(
              language === 'te'
                ? 'శబ్దం వినబడలేదు. మరోసారి ప్రయత్నించండి.'
                : 'No speech detected. Please tap the mic and try again.'
            );
          } else {
            setErrorMessage(
              language === 'te'
                ? 'స్పష్టంగా వినపడలేదు. మరోసారి ప్రయత్నించండి.'
                : 'Could not capture audio clearly. Please try again.'
            );
          }
          setIsRecording(false);
        },
        onEnd: () => {
          setIsRecording(false);
        },
      });
      if (rec) {
        recognizerRef.current = rec;
        rec.start();
        setIsRecording(true);
        setErrorMessage('');
      }
    } catch {
      setErrorMessage(
        language === 'te'
          ? 'మైక్రోఫోన్ ప్రారంభించడంలో సమస్య.'
          : 'Unable to start microphone.'
      );
      setIsRecording(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      setTranscript('');
      setInterimText('');
      setErrorMessage('');
      startListening();
    } else {
      stopListening();
    }
    return () => {
      stopListening();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen, language]);

  if (!isOpen) return null;

  const finalQuery = `${transcript} ${interimText}`.trim();
  const samples = language === 'te' ? SAMPLE_PROMPTS.te : SAMPLE_PROMPTS.en;

  const handleSend = () => {
    if (!finalQuery) return;
    stopListening();
    onSendQuestion?.(finalQuery);
    onClose?.();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#172033]/50 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="voice-modal-title"
    >
      <div className="vs-glass-popover relative w-full max-w-md rounded-3xl border border-[#EDE9FE] bg-white p-6 shadow-xl">
        <button
          type="button"
          onClick={onClose}
          aria-label="Close voice input"
          className="absolute top-4 right-4 rounded-lg p-1.5 text-slate-400 hover:bg-[#F8F7FF] hover:text-slate-600"
        >
          <X className="h-5 w-5" />
        </button>

        <div className="text-center">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#EDE9FE] px-3 py-1 text-xs font-bold text-[#4338CA]">
            <Mic className="h-3.5 w-3.5" />
            <span>{language === 'te' ? 'తెలుగు వాయిస్ ప్రశ్న' : 'Voice Question'}</span>
          </span>
          <h3 id="voice-modal-title" className="mt-2.5 text-lg font-extrabold text-[#172033]">
            {language === 'te'
              ? 'మీ ప్రశ్నను తెలుగులో అడగండి'
              : 'Speak your Class 8 question'}
          </h3>
          <p className="mt-0.5 text-xs text-slate-500">
            {language === 'te'
              ? 'మైక్ ఆన్‌లో ఉన్నప్పుడు స్పష్టంగా మాట్లాడండి'
              : 'Speak clearly while the microphone is active'}
          </p>
        </div>

        <div className="my-5 flex flex-col items-center">
          <button
            type="button"
            onClick={() => (isRecording ? stopListening() : startListening())}
            aria-label={isRecording ? 'Stop recording' : 'Start recording'}
            className={`flex h-20 w-20 items-center justify-center rounded-full shadow-md transition-all ${
              isRecording
                ? 'scale-105 bg-[#4338CA] text-white ring-4 ring-[#8B5CF6]/30'
                : 'bg-[#F8F7FF] text-[#4338CA] hover:bg-[#EDE9FE]'
            }`}
          >
            {isRecording ? (
              <Mic className="h-8 w-8 animate-pulse" />
            ) : (
              <MicOff className="h-8 w-8" />
            )}
          </button>
          <span className="mt-2.5 text-xs font-semibold text-slate-600">
            {isRecording
              ? language === 'te'
                ? 'వింటున్నాను... మాట్లాడండి'
                : 'Listening... speak now'
              : language === 'te'
              ? 'ప్రారంభించడానికి మైక్ నొక్కండి'
              : 'Tap mic to start speaking'}
          </span>
        </div>

        <div className="min-h-[76px] max-h-28 overflow-y-auto rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-3.5 text-sm text-[#172033]">
          {transcript || interimText ? (
            <p>
              <span className="font-medium">{transcript}</span>
              {interimText && (
                <span className="italic text-[#4338CA]"> {interimText}</span>
              )}
            </p>
          ) : (
            <p className="mt-3 text-center text-xs italic text-slate-400">
              {language === 'te'
                ? 'మీ మాటలు ఇక్కడ కనిపిస్తాయి...'
                : 'Your spoken question will appear here...'}
            </p>
          )}
        </div>

        {errorMessage && (
          <p className="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-center text-xs text-rose-700">
            {errorMessage}
          </p>
        )}

        <div className="mt-4">
          <div className="mb-1.5 flex items-center gap-1 text-[11px] font-bold text-slate-400">
            <Sparkles className="h-3.5 w-3.5 text-[#8B5CF6]" />
            <span>
              {language === 'te' ? 'ఉదాహరణ ప్రశ్నలు:' : 'Or pick a sample question:'}
            </span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {samples.map((sample) => (
              <button
                key={sample}
                type="button"
                onClick={() => {
                  setTranscript(sample);
                  setInterimText('');
                }}
                className="rounded-full border border-[#EDE9FE] bg-[#F8F7FF] px-2.5 py-1 text-left text-[11px] font-medium text-[#172033] transition-colors hover:border-[#4338CA] hover:bg-[#EDE9FE]"
              >
                {sample}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-5 flex items-center justify-end gap-2.5 border-t border-slate-100 pt-3">
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl px-4 py-2 text-xs font-semibold text-slate-500 hover:bg-[#F8F7FF] hover:text-[#172033]"
          >
            {language === 'te' ? 'రద్దు' : 'Cancel'}
          </button>
          <button
            type="button"
            disabled={!finalQuery}
            onClick={handleSend}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#4338CA] px-4 py-2 text-xs font-bold text-white hover:bg-[#3730A3] disabled:opacity-40"
          >
            <Send className="h-3.5 w-3.5" />
            <span>{language === 'te' ? 'అడగండి' : 'Ask AI'}</span>
          </button>
        </div>
      </div>
    </div>
  );
}

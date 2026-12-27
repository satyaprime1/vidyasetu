import React, { useState, useEffect } from 'react';
import { Volume2, Square } from 'lucide-react';
import { isSynthesisSupported, speakText, stopSpeaking } from '../../services/speechService';

const SPEEDS = [0.75, 0.9, 1.1];

export default function AudioPlayerButton({ text, language = 'en' }) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [speedIdx, setSpeedIdx] = useState(1); // default 0.9x for learning clarity

  useEffect(() => {
    return () => {
      if (isPlaying) stopSpeaking();
    };
  }, [isPlaying]);

  if (!isSynthesisSupported() || !text) return null;

  const speed = SPEEDS[speedIdx];

  const handleToggle = () => {
    if (isPlaying) {
      stopSpeaking();
      setIsPlaying(false);
      return;
    }
    const started = speakText({
      text,
      language,
      rate: speed,
      onStart: () => setIsPlaying(true),
      onEnd: () => setIsPlaying(false),
    });
    if (!started) setIsPlaying(false);
  };

  const handleCycleSpeed = (e) => {
    e.stopPropagation();
    const nextIdx = (speedIdx + 1) % SPEEDS.length;
    setSpeedIdx(nextIdx);
    if (isPlaying) {
      speakText({
        text,
        language,
        rate: SPEEDS[nextIdx],
        onStart: () => setIsPlaying(true),
        onEnd: () => setIsPlaying(false),
      });
    }
  };

  return (
    <div className="inline-flex items-center gap-1 rounded-full border border-[#EDE9FE] bg-white px-2 py-0.5 text-[10px] font-semibold text-[#4338CA]">
      <button
        type="button"
        onClick={handleToggle}
        className="inline-flex items-center gap-1 focus:outline-none"
        title={
          isPlaying
            ? language === 'te'
              ? 'ఆపండి'
              : 'Stop audio'
            : language === 'te'
            ? 'వినండి'
            : 'Listen aloud'
        }
        aria-label={isPlaying ? 'Stop reading aloud' : 'Read answer aloud'}
      >
        {isPlaying ? (
          <>
            <Square className="h-2.5 w-2.5 fill-[#4338CA]" />
            <span>{language === 'te' ? 'ఆపండి' : 'Stop'}</span>
          </>
        ) : (
          <>
            <Volume2 className="h-3 w-3" />
            <span>{language === 'te' ? 'వినండి' : 'Listen'}</span>
          </>
        )}
      </button>
      <span className="text-[#EDE9FE]">|</span>
      <button
        type="button"
        onClick={handleCycleSpeed}
        className="font-bold text-[#8B5CF6] hover:text-[#4338CA]"
        title={language === 'te' ? 'వేగం మార్చండి' : 'Change playback speed'}
        aria-label={`Playback speed ${speed}x`}
      >
        {speed}x
      </button>
    </div>
  );
}

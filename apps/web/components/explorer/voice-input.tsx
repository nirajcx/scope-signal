"use client";

import { useRef, useState } from "react";
import { Loader2, Mic, Square } from "lucide-react";
import { apiRequest } from "@/lib/api-client";

interface SpeechRecognitionAlternativeLike {
  transcript: string;
}

interface SpeechRecognitionResultLike {
  isFinal: boolean;
  0: SpeechRecognitionAlternativeLike;
}

interface SpeechRecognitionEventLike {
  results: ArrayLike<SpeechRecognitionResultLike>;
}

interface SpeechRecognitionErrorEventLike {
  error: string;
}

interface SpeechRecognitionInstance {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onerror: ((event: SpeechRecognitionErrorEventLike) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

type SpeechRecognitionCtor = new () => SpeechRecognitionInstance;

function getSpeechRecognitionCtor(): SpeechRecognitionCtor | null {
  if (typeof window === "undefined") return null;
  const win = window as unknown as {
    SpeechRecognition?: SpeechRecognitionCtor;
    webkitSpeechRecognition?: SpeechRecognitionCtor;
  };
  return win.SpeechRecognition ?? win.webkitSpeechRecognition ?? null;
}

export function VoiceInputButton({
  currentText,
  onTextChange,
  onError,
  disabled,
}: {
  currentText: string;
  onTextChange: (next: string) => void;
  onError?: (message: string) => void;
  disabled?: boolean;
}) {
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const baseTextRef = useRef("");

  function stopTracks() {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
  }

  async function startWhisperRecording() {
    if (!navigator.mediaDevices?.getUserMedia) {
      onError?.("Microphone is not supported in this browser.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const recorder = new MediaRecorder(stream);
      const chunks: Blob[] = [];
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunks.push(e.data);
      };
      recorder.onstop = async () => {
        stopTracks();
        setRecording(false);
        const blob = new Blob(chunks, {
          type: recorder.mimeType || "audio/webm",
        });
        if (!blob.size) return;
        setTranscribing(true);
        try {
          const buffer = await blob.arrayBuffer();
          const bytes = new Uint8Array(buffer);
          let binary = "";
          for (let i = 0; i < bytes.length; i++) {
            binary += String.fromCharCode(bytes[i]);
          }
          const audio_base64 = btoa(binary);
          const res = await apiRequest<{ text: string }>(
            "/api/audio/transcribe",
            {
              method: "POST",
              body: JSON.stringify({ audio_base64, filename: "voice.webm" }),
            },
          );
          if (res.text) {
            const prefix = baseTextRef.current.trim();
            onTextChange(prefix ? `${prefix} ${res.text}` : res.text);
          }
        } catch (err) {
          onError?.(
            err instanceof Error ? err.message : "Voice transcription failed.",
          );
        } finally {
          setTranscribing(false);
        }
      };
      recorderRef.current = recorder;
      recorder.start();
      setRecording(true);
    } catch {
      stopTracks();
      onError?.("Microphone permission denied or unavailable.");
    }
  }

  function handleToggle() {
    if (disabled || transcribing) return;

    if (recording) {
      recognitionRef.current?.stop();
      if (recorderRef.current && recorderRef.current.state !== "inactive") {
        recorderRef.current.stop();
      }
      setRecording(false);
      return;
    }

    baseTextRef.current = currentText;
    const SpeechCtor = getSpeechRecognitionCtor();
    if (!SpeechCtor) {
      void startWhisperRecording();
      return;
    }

    const recognition = new SpeechCtor();
    recognition.lang = "en-IN";
    recognition.interimResults = true;
    recognition.continuous = false;

    recognition.onresult = (event) => {
      let transcript = "";
      for (let i = 0; i < event.results.length; i++) {
        transcript += event.results[i][0].transcript;
      }
      const prefix = baseTextRef.current.trim();
      const spoken = transcript.trim();
      onTextChange(prefix ? (spoken ? `${prefix} ${spoken}` : prefix) : spoken);
    };

    recognition.onerror = (event) => {
      recognitionRef.current = null;
      setRecording(false);
      if (event.error === "not-allowed" || event.error === "service-not-allowed") {
        onError?.("Microphone permission denied.");
        return;
      }
      // Fallback to Groq Whisper if browser SpeechRecognition service is blocked/unavailable
      if (event.error === "network" || event.error === "audio-capture") {
        void startWhisperRecording();
      }
    };

    recognition.onend = () => {
      recognitionRef.current = null;
      setRecording(false);
    };

    recognitionRef.current = recognition;
    setRecording(true);
    recognition.start();
  }

  return (
    <button
      type="button"
      onClick={handleToggle}
      disabled={disabled || transcribing}
      aria-label={
        transcribing
          ? "Transcribing voice"
          : recording
            ? "Stop voice input"
            : "Speak to type"
      }
      title={
        transcribing
          ? "Transcribing…"
          : recording
            ? "Stop listening"
            : "Speak to type"
      }
      className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border transition-colors ${
        recording
          ? "border-red-400 bg-red-50 text-red-600 animate-pulse dark:border-red-700 dark:bg-red-950/50 dark:text-red-400"
          : "border-[#E2DDD5] bg-white text-stone-600 hover:bg-[#F5F2EC] hover:text-stone-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
      }`}
    >
      {transcribing ? (
        <Loader2 className="h-4 w-4 animate-spin" strokeWidth={1.75} />
      ) : recording ? (
        <Square className="h-3.5 w-3.5 fill-current" strokeWidth={1.75} />
      ) : (
        <Mic className="h-4 w-4" strokeWidth={1.75} />
      )}
    </button>
  );
}

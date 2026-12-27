import { useEffect, useRef, useState } from "react";
import { transcribe } from "./api.js";

const MAX_RECORDING_MS = 30000;
const LIVE_TEXT_MS = 2000;
const NOTHING_HEARD = "I didn't hear anything. Please try again.";
const MIC_BLOCKED = "Your microphone is blocked. Allow it in your browser and try again.";
const RECORDING = "recording";
const MicState = { IDLE: "idle", LISTENING: "listening", WRITING: "writing" };
const HINTS = {
  [MicState.LISTENING]: "Listening… speak in any language, then click the mic when you're done",
  [MicState.WRITING]: "Writing down what you said…",
};

export default function Mic({ token, disabled, onStart, onText, onEnd }) {
  const [state, setState] = useState(MicState.IDLE);
  const [error, setError] = useState("");
  const recorder = useRef(null);
  const timer = useRef(null);
  const chunks = useRef([]);
  const isLiveCallRunning = useRef(false);

  function release() {
    clearTimeout(timer.current);
    recorder.current?.stream.getTracks().forEach((track) => track.stop());
  }

  useEffect(() => () => {
    if (recorder.current) {
      recorder.current.ondataavailable = null;
      recorder.current.onstop = null;
    }
    release();
  }, []);

  function getRecording() {
    return new Blob(chunks.current, { type: recorder.current.mimeType });
  }

  async function showLiveText() {
    if (isLiveCallRunning.current) {
      return;
    }
    const currentRecorder = recorder.current;
    isLiveCallRunning.current = true;
    const { text } = await transcribe(token, getRecording()).catch(() => ({ text: "" }));
    isLiveCallRunning.current = false;
    const isStillRecording = currentRecorder.state === RECORDING;
    if (text && isStillRecording) {
      onText(text);
    }
  }

  function handleAudio(event) {
    chunks.current.push(event.data);
    if (recorder.current.state === RECORDING) {
      showLiveText();
    }
  }

  async function writeFinalText() {
    release();
    setState(MicState.WRITING);
    try {
      const { text } = await transcribe(token, getRecording());
      onText(text);
      if (!text) {
        setError(NOTHING_HEARD);
      }
    } catch (problem) {
      onText("");
      setError(problem.message);
    }
    setState(MicState.IDLE);
    onEnd();
  }

  async function start() {
    setError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      recorder.current = new MediaRecorder(stream);
    } catch {
      setError(MIC_BLOCKED);
      return;
    }
    chunks.current = [];
    recorder.current.ondataavailable = handleAudio;
    recorder.current.onstop = writeFinalText;
    recorder.current.start(LIVE_TEXT_MS);
    onStart();
    timer.current = setTimeout(stop, MAX_RECORDING_MS);
    setState(MicState.LISTENING);
  }

  function stop() {
    if (recorder.current.state === RECORDING) {
      recorder.current.stop();
    }
  }

  const isListening = state === MicState.LISTENING;
  return (
    <>
      <small className={error ? "error" : undefined} role="status">{error || HINTS[state]}</small>
      <button
        type="button"
        className={isListening ? "round listening" : "round quiet"}
        aria-label={isListening ? "Stop recording" : "Speak your order"}
        aria-pressed={isListening}
        disabled={state === MicState.WRITING || (disabled && !isListening)}
        onClick={isListening ? stop : start}
      >
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2">
          <rect x="9" y="2" width="6" height="12" rx="3" />
          <path d="M5 11a7 7 0 0 0 14 0M12 18v4" />
        </svg>
      </button>
    </>
  );
}

import { ChatEvent } from "./constants.js";

export const UNAUTHORIZED = 401;
const CONNECTION_ERROR = "The connection was lost. Please try again.";
const UNKNOWN_ERROR = "Something went wrong. Please try again.";

function errorText(detail) {
  if (Array.isArray(detail)) {
    return detail.map((problem) => `${problem.loc.at(-1)}: ${problem.msg}`).join(". ");
  }
  return detail || UNKNOWN_ERROR;
}

async function request(path, { token, body, signal, method = body ? "POST" : "GET" } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const options = { method, headers, body: JSON.stringify(body), signal };
  const response = await fetch(path, options).catch(() => {
    throw new Error(CONNECTION_ERROR);
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const error = new Error(errorText(data.detail));
    error.status = response.status;
    throw error;
  }
  return response;
}

export async function getJson(path, options) {
  const response = await request(path, options);
  return response.json();
}

export function logOut(token) {
  return request("/api/auth/logout", { token, body: {} });
}

function toBase64(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(",")[1]);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(blob);
  });
}

export async function transcribe(token, recording) {
  const body = { audio: await toBase64(recording), type: recording.type.split(";")[0] };
  return getJson("/api/speech", { token, body });
}

function parseEvent(block) {
  const [nameLine, dataLine] = block.split("\n");
  return {
    name: nameLine.replace("event: ", ""),
    data: JSON.parse(dataLine.replace("data: ", "")),
  };
}

export async function* streamChat(options) {
  const response = await request("/api/chat", options);
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  let isDone = false;

  while (!isDone) {
    const chunk = await reader.read().catch(() => ({ done: true }));
    if (chunk.done) {
      throw new Error(CONNECTION_ERROR);
    }
    buffer += chunk.value;
    const blocks = buffer.split("\n\n");
    buffer = blocks.pop();
    for (const block of blocks) {
      const event = parseEvent(block);
      isDone = event.name === ChatEvent.DONE;
      yield event;
    }
  }
}

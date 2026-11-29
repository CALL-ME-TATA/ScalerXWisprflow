/* Pakka web app. Plain JavaScript, no build step.
 *
 * Every voice box can be filled by speaking: through the Wispr Flow API when the
 * server has a key, through the Wispr Flow app's own dictation (it types into any
 * focused field) or, as a last resort, through the browser's speech recognition.
 */
"use strict";

const state = { config: null, lang: localStorage.getItem("pakka.lang") || "hi", pollTimer: null, freshStamp: null };

// ------------------------------------------------------------------ copy
const I18N = {
  en: {
    nav_home: "Orders", nav_new: "New", nav_customers: "Customers", nav_settings: "Settings",
    hello: "Namaste", ask_placeholder: "Ask about your orders", ask: "Ask",
    new_order: "New order", tomorrow: "Tomorrow", deliveries: "deliveries", pending_pay: "advance pending", read_aloud: "Read aloud",
    needs_check: "New orders", upcoming: "Confirmed", empty_title: "No orders yet",
    empty_body: "In WhatsApp, long-press a customer's voice note, tap Share and choose Pakka.",
    whose: "Whose order is this?", new_customer: "New customer", name: "Name", phone: "Phone (optional)", save: "Save",
    play_note: "Play the whole note", said: "What the customer said", tap_hint: "Tap a line to hear where it was said.",
    step_ask: "Ask the customer", step_fix: "Fix anything by voice", step_confirm: "Confirm and reply",
    fix_placeholder: "Say the change, like \"time shaam 5 baje\"", check_change: "Check change",
    reply_placeholder: "Say your reply to the customer", confirm: "Confirm order",
    send_whatsapp: "Send on WhatsApp", copy: "Copy message", copied: "Message copied",
    mark_paid: "Advance received", mark_delivered: "Mark delivered", cancel_order: "Cancel order", delete: "Delete order",
    keep_audio: "Keep the voice note after confirming", retry: "Read the note again", processing: "Listening to the note…",
    unclear: "The audio is not clear. Play it, or ask the customer to send it again.", failed: "This note could not be read.",
    is_this_right: "Is this right?", yes: "Yes, save", no: "No", saved: "Saved", confirmed_toast: "Order confirmed",
    add_note: "Add a voice note", add_note_hint: "Upload or record the customer's voice note.", choose_file: "Upload audio",
    record: "Record", stop: "Stop recording", or_type: "Or say what the customer asked for",
    note_placeholder: "Speak or paste the customer's message", read_note: "Make order card",
    business_name: "Business name", upi: "UPI ID for payments", language: "App language", owner_phone: "Your phone",
    customers_title: "Customers", settings_title: "Settings", services: "Voice services",
    wispr_on: "Wispr Flow", wispr_off: "Speak with Wispr Flow or the mic", received: "Received",
    missing_time: "Delivery ka time kya rakhna hai?", missing_date: "Delivery kis din chahiye?",
    missing_item: "Kya order karna hai?", missing_quantity: "Kitna chahiye?", missing_advance: "Advance kitna bhejenge?",
    order: "Order", token_title: "Enter the access token", delete_q: "Delete this order?", back: "Orders",
    stamp: "PAKKA", no_customer: "Customer not set",
  },
  hi: {
    nav_home: "Orders", nav_new: "Naya", nav_customers: "Customers", nav_settings: "Settings",
    hello: "Namaste", ask_placeholder: "Orders ke baare mein poochhiye", ask: "Poochho",
    new_order: "Naya order", tomorrow: "Kal", deliveries: "delivery", pending_pay: "advance baaki", read_aloud: "Sunao",
    needs_check: "Naye orders", upcoming: "Pakka orders", empty_title: "Abhi koi order nahi",
    empty_body: "WhatsApp mein customer ka voice note dabake rakhiye, Share dabaiye aur Pakka chuniye.",
    whose: "Kiska order hai?", new_customer: "Naya customer", name: "Naam", phone: "Phone (optional)", save: "Save karo",
    play_note: "Poora note suno", said: "Customer ne kya kaha", tap_hint: "Line par tap karke suniye ki kahan kaha tha.",
    step_ask: "Customer se poochho", step_fix: "Bolkar badlo", step_confirm: "Pakka karo aur reply bhejo",
    fix_placeholder: "Badlaav boliye, jaise \"time shaam 5 baje\"", check_change: "Check karo",
    reply_placeholder: "Customer ko reply boliye", confirm: "Order pakka karo",
    send_whatsapp: "WhatsApp par bhejo", copy: "Message copy karo", copied: "Message copy ho gaya",
    mark_paid: "Advance mil gaya", mark_delivered: "Deliver ho gaya", cancel_order: "Order cancel karo", delete: "Order delete karo",
    keep_audio: "Pakka karne ke baad bhi voice note rakho", retry: "Note dobara padho", processing: "Note sun raha hoon…",
    unclear: "Awaaz saaf nahi hai. Note suniye, ya customer se dobara bhejne ko kahiye.", failed: "Ye note padh nahi paaya.",
    is_this_right: "Sahi hai?", yes: "Haan, save karo", no: "Nahi", saved: "Save ho gaya", confirmed_toast: "Order pakka ho gaya",
    add_note: "Voice note jodo", add_note_hint: "Customer ka voice note upload ya record kijiye.", choose_file: "Audio upload karo",
    record: "Record karo", stop: "Recording roko", or_type: "Ya customer ki baat boliye",
    note_placeholder: "Customer ka message boliye ya paste kijiye", read_note: "Order card banao",
    business_name: "Business ka naam", upi: "Payment ke liye UPI ID", language: "App ki bhasha", owner_phone: "Aapka phone",
    customers_title: "Customers", settings_title: "Settings", services: "Voice services",
    wispr_on: "Wispr Flow", wispr_off: "Wispr Flow ya mic se boliye", received: "Aaya",
    missing_time: "Delivery ka time kya rakhna hai?", missing_date: "Delivery kis din chahiye?",
    missing_item: "Kya order karna hai?", missing_quantity: "Kitna chahiye?", missing_advance: "Advance kitna bhejenge?",
    order: "Order", token_title: "Access token daaliye", delete_q: "Ye order delete karein?", back: "Orders",
    stamp: "PAKKA", no_customer: "Customer nahi chuna",
  },
  kn: {
    nav_home: "ಆರ್ಡರ್", nav_new: "ಹೊಸ", nav_customers: "ಗ್ರಾಹಕರು", nav_settings: "ಸೆಟ್ಟಿಂಗ್ಸ್",
    hello: "ನಮಸ್ಕಾರ", ask_placeholder: "ಆರ್ಡರ್ ಬಗ್ಗೆ ಕೇಳಿ", ask: "ಕೇಳಿ",
    new_order: "ಹೊಸ ಆರ್ಡರ್", tomorrow: "ನಾಳೆ", deliveries: "ಡೆಲಿವರಿ", pending_pay: "ಮುಂಗಡ ಬಾಕಿ", read_aloud: "ಕೇಳಿಸಿ",
    needs_check: "ಹೊಸ ಆರ್ಡರ್", upcoming: "ಪಕ್ಕಾ ಆರ್ಡರ್", empty_title: "ಇನ್ನೂ ಆರ್ಡರ್ ಇಲ್ಲ",
    empty_body: "WhatsApp ನಲ್ಲಿ ವಾಯ್ಸ್ ನೋಟ್ ಒತ್ತಿ ಹಿಡಿದು Share ಮಾಡಿ, Pakka ಆಯ್ಕೆಮಾಡಿ.",
    whose: "ಯಾರ ಆರ್ಡರ್?", new_customer: "ಹೊಸ ಗ್ರಾಹಕ", name: "ಹೆಸರು", phone: "ಫೋನ್ (ಐಚ್ಛಿಕ)", save: "ಉಳಿಸಿ",
    play_note: "ಪೂರ್ತಿ ನೋಟ್ ಕೇಳಿ", said: "ಗ್ರಾಹಕರು ಹೇಳಿದ್ದು", tap_hint: "ಸಾಲಿನ ಮೇಲೆ ಒತ್ತಿ ಕೇಳಿ.",
    step_ask: "ಗ್ರಾಹಕರನ್ನು ಕೇಳಿ", step_fix: "ಮಾತಿನಲ್ಲಿ ಬದಲಿಸಿ", step_confirm: "ಪಕ್ಕಾ ಮಾಡಿ, ಉತ್ತರಿಸಿ",
    fix_placeholder: "ಬದಲಾವಣೆ ಹೇಳಿ, ಉದಾ: \"ಸಂಜೆ 5 ಗಂಟೆ\"", check_change: "ಪರಿಶೀಲಿಸಿ",
    reply_placeholder: "ಗ್ರಾಹಕರಿಗೆ ಉತ್ತರ ಹೇಳಿ", confirm: "ಆರ್ಡರ್ ಪಕ್ಕಾ ಮಾಡಿ",
    send_whatsapp: "WhatsApp ನಲ್ಲಿ ಕಳುಹಿಸಿ", copy: "ಕಾಪಿ ಮಾಡಿ", copied: "ಕಾಪಿ ಆಯಿತು",
    mark_paid: "ಮುಂಗಡ ಬಂತು", mark_delivered: "ಡೆಲಿವರಿ ಆಯಿತು", cancel_order: "ಆರ್ಡರ್ ರದ್ದು", delete: "ಅಳಿಸಿ",
    keep_audio: "ವಾಯ್ಸ್ ನೋಟ್ ಇಟ್ಟುಕೊಳ್ಳಿ", retry: "ಮತ್ತೆ ಓದಿ", processing: "ನೋಟ್ ಕೇಳುತ್ತಿದ್ದೇನೆ…",
    unclear: "ಧ್ವನಿ ಸ್ಪಷ್ಟವಾಗಿಲ್ಲ.", failed: "ಈ ನೋಟ್ ಓದಲಾಗಲಿಲ್ಲ.",
    is_this_right: "ಸರಿನಾ?", yes: "ಹೌದು, ಉಳಿಸಿ", no: "ಇಲ್ಲ", saved: "ಉಳಿಸಲಾಗಿದೆ", confirmed_toast: "ಆರ್ಡರ್ ಪಕ್ಕಾ",
    add_note: "ವಾಯ್ಸ್ ನೋಟ್ ಸೇರಿಸಿ", add_note_hint: "ಗ್ರಾಹಕರ ವಾಯ್ಸ್ ನೋಟ್ ಅಪ್‌ಲೋಡ್ ಅಥವಾ ರೆಕಾರ್ಡ್ ಮಾಡಿ.", choose_file: "ಆಡಿಯೋ ಅಪ್‌ಲೋಡ್",
    record: "ರೆಕಾರ್ಡ್", stop: "ನಿಲ್ಲಿಸಿ", or_type: "ಅಥವಾ ಗ್ರಾಹಕರ ಮಾತು ಹೇಳಿ",
    note_placeholder: "ಗ್ರಾಹಕರ ಸಂದೇಶ ಹೇಳಿ ಅಥವಾ ಪೇಸ್ಟ್ ಮಾಡಿ", read_note: "ಆರ್ಡರ್ ಕಾರ್ಡ್ ಮಾಡಿ",
    business_name: "ವ್ಯಾಪಾರದ ಹೆಸರು", upi: "UPI ID", language: "ಆಪ್ ಭಾಷೆ", owner_phone: "ನಿಮ್ಮ ಫೋನ್",
    customers_title: "ಗ್ರಾಹಕರು", settings_title: "ಸೆಟ್ಟಿಂಗ್ಸ್", services: "ಧ್ವನಿ ಸೇವೆಗಳು",
    wispr_on: "Wispr Flow", wispr_off: "Wispr Flow ಅಥವಾ ಮೈಕ್ ಬಳಸಿ", received: "ಬಂದದ್ದು",
    missing_time: "ಡೆಲಿವರಿ ಸಮಯ ಎಷ್ಟು?", missing_date: "ಯಾವ ದಿನ ಬೇಕು?", missing_item: "ಏನು ಬೇಕು?",
    missing_quantity: "ಎಷ್ಟು ಬೇಕು?", missing_advance: "ಮುಂಗಡ ಎಷ್ಟು?",
    order: "ಆರ್ಡರ್", token_title: "ಟೋಕನ್ ನಮೂದಿಸಿ", delete_q: "ಈ ಆರ್ಡರ್ ಅಳಿಸಬೇಕೆ?", back: "ಆರ್ಡರ್",
    stamp: "PAKKA", no_customer: "ಗ್ರಾಹಕರನ್ನು ಆಯ್ಕೆ ಮಾಡಿಲ್ಲ",
  },
};
const FIELD_LABELS = {
  en: { item: "Item", quantity: "Quantity", delivery_date: "Day", delivery_time: "Time", address: "Address", advance: "Advance", price: "Price", notes: "Notes", customer_name: "Name said" },
  hi: { item: "Item", quantity: "Kitna", delivery_date: "Din", delivery_time: "Time", address: "Address", advance: "Advance", price: "Price", notes: "Notes", customer_name: "Naam" },
  kn: { item: "ಐಟಂ", quantity: "ಪ್ರಮಾಣ", delivery_date: "ದಿನ", delivery_time: "ಸಮಯ", address: "ವಿಳಾಸ", advance: "ಮುಂಗಡ", price: "ಬೆಲೆ", notes: "ಟಿಪ್ಪಣಿ", customer_name: "ಹೆಸರು" },
};
const STATE_LABELS = {
  en: { processing: "Reading", draft: "Ready to confirm", check: "To check", unclear: "Not clear", failed: "Failed", confirmed: "Pakka", delivered: "Delivered", cancelled: "Cancelled" },
  hi: { processing: "Padh raha", draft: "Pakka karna hai", check: "Check karo", unclear: "Saaf nahi", failed: "Fail", confirmed: "Pakka", delivered: "Delivered", cancelled: "Cancel" },
  kn: { processing: "ಓದುತ್ತಿದೆ", draft: "ಪಕ್ಕಾ ಮಾಡಿ", check: "ಪರಿಶೀಲಿಸಿ", unclear: "ಸ್ಪಷ್ಟವಿಲ್ಲ", failed: "ವಿಫಲ", confirmed: "ಪಕ್ಕಾ", delivered: "ಡೆಲಿವರಿ", cancelled: "ರದ್ದು" },
};
const FIELD_ORDER = ["item", "quantity", "delivery_date", "delivery_time", "address", "advance", "price", "notes", "customer_name"];
const SPEECH_LANG = { en: "en-IN", hi: "hi-IN", kn: "kn-IN" };
// Hinglish readers read Roman script, so dates use the Indian English format.
const DATE_LOCALE = { en: "en-IN", hi: "en-IN", kn: "kn-IN" };
const tr = (k) => (I18N[state.lang] && I18N[state.lang][k]) || I18N.en[k] || k;
const stateLabel = (s) => (STATE_LABELS[state.lang] || STATE_LABELS.en)[s] || s;

// ------------------------------------------------------------------ dom helpers
function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, v);
  }
  for (const c of children.flat()) {
    if (c === null || c === undefined || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}
const $ = (sel, root = document) => root.querySelector(sel);

const ICONS = {
  home: "M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z",
  plus: "M12 5v14M5 12h14",
  users: "M16 19v-1.5a3.5 3.5 0 0 0-3.5-3.5h-5A3.5 3.5 0 0 0 4 17.5V19M10 10.5a3.25 3.25 0 1 0 0-6.5 3.25 3.25 0 0 0 0 6.5M20 19v-1.5a3.5 3.5 0 0 0-2.5-3.35M15.5 4.15a3.25 3.25 0 0 1 0 6.2",
  settings: "M4 7h10M18 7h2M4 17h4M12 17h8M14 4.5v5M8 14.5v5",
  mic: "M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21",
  play: "M8 5.5v13l11-6.5z",
  alert: "M12 8v5M12 16.5v.5M10.3 3.9 2.5 17.5A2 2 0 0 0 4.2 20.5h15.6a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z",
  back: "M15 5l-7 7 7 7",
  send: "M4 12 20 4l-4 16-4-7zM12 13l8-9",
  copy: "M9 9h10v11H9zM5 15V4h10",
  speaker: "M4 9v6h4l5 4V5L8 9zM16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12",
  upload: "M12 16V4M7 9l5-5 5 5M5 20h14",
  check: "M5 12.5 10 17 19 7",
};
function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("fill", name === "play" ? "currentColor" : "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "2");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("aria-hidden", "true");
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  p.setAttribute("d", ICONS[name]);
  svg.append(p);
  return svg;
}

function toast(msg, ms = 2600) {
  const el = $("#toast");
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toast.t);
  toast.t = setTimeout(() => (el.hidden = true), ms);
}

function speak(text) {
  if (!("speechSynthesis" in window) || !text) return;
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = SPEECH_LANG[state.lang] || "hi-IN";
  u.rate = 0.95;
  window.speechSynthesis.speak(u);
}

function confirmDialog(title, body, { yes, no } = {}) {
  const dlg = $("#dialog");
  $("#dialog-title").textContent = title;
  $("#dialog-body").replaceChildren(body instanceof Node ? body : document.createTextNode(body || ""));
  $("#dialog-yes").textContent = yes || tr("yes");
  $("#dialog-no").textContent = no || tr("no");
  return new Promise((resolve) => {
    dlg.addEventListener("close", () => resolve(dlg.returnValue === "yes"), { once: true });
    dlg.showModal();
  });
}

// ------------------------------------------------------------------ api
async function api(path, opts = {}) {
  const init = { headers: {}, credentials: "same-origin", ...opts };
  if (opts.json !== undefined) {
    init.body = JSON.stringify(opts.json);
    init.headers["Content-Type"] = "application/json";
    init.method = init.method || "POST";
  }
  const res = await fetch(path, init);
  if (res.status === 401) {
    await login();
    return api(path, opts);
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Request failed");
  return data;
}

async function login() {
  const input = h("input", { type: "password", autocomplete: "current-password" });
  const ok = await confirmDialog(tr("token_title"), input, { yes: tr("save") });
  if (!ok) throw new Error("Access token required");
  const res = await fetch("/api/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token: input.value }) });
  if (!res.ok) throw new Error("Wrong token");
}

// ------------------------------------------------------------------ voice input
async function dictateWithWispr(mic, input, { purpose, orderId }) {
  if (mic.recorder && mic.recorder.state === "recording") { mic.recorder.stop(); return; }
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
  } catch (err) { toast(err.message); return; }
  const chunks = [];
  const rec = new MediaRecorder(stream);
  mic.recorder = rec;
  rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
  rec.onstop = async () => {
    clearTimeout(mic.limit);
    stream.getTracks().forEach((t) => t.stop());
    mic.classList.remove("listening");
    mic.classList.add("busy");
    const fd = new FormData();
    fd.append("file", new Blob(chunks, { type: rec.mimeType || "audio/webm" }), "dictation.webm");
    fd.append("purpose", purpose);
    fd.append("lang", state.lang);
    fd.append("before_text", input.value);
    if (orderId) fd.append("order_id", orderId);
    try {
      const r = await api("/api/dictate", { method: "POST", body: fd });
      input.value = input.value ? input.value.replace(/\s*$/, " ") + r.text : r.text;
      input.focus();
    } catch (err) { toast(err.message); } finally { mic.classList.remove("busy"); }
  };
  rec.start();
  mic.classList.add("listening");
  mic.limit = setTimeout(() => rec.state === "recording" && rec.stop(), (state.config.max_dictation_seconds || 120) * 1000);
}

function dictateWithBrowser(mic, input) {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) return toast(tr("wispr_off"));
  const rec = new Recognition();
  rec.lang = SPEECH_LANG[state.lang];
  rec.interimResults = true;
  mic.classList.add("listening");
  const base = input.value ? input.value + " " : "";
  rec.onresult = (e) => { input.value = base + Array.from(e.results).map((r) => r[0].transcript).join(" "); };
  rec.onend = () => mic.classList.remove("listening");
  rec.onerror = () => mic.classList.remove("listening");
  rec.start();
}

function voiceBox({ placeholder, multiline = false, onSubmit, submitLabel, purpose = "note", orderId = null, submitClass = "btn btn-primary", className = "" }) {
  const input = multiline
    ? h("textarea", { class: "voice-input", placeholder, rows: 3, "aria-label": placeholder })
    : h("input", { type: "text", class: "voice-input", placeholder, enterkeyhint: "send", "aria-label": placeholder });
  const wispr = !!(state.config && state.config.wispr) && !!navigator.mediaDevices && "MediaRecorder" in window;
  const browserSpeech = !!(window.SpeechRecognition || window.webkitSpeechRecognition);
  const mic = h("button", { type: "button", class: "mic", "aria-label": wispr ? "Speak with Wispr Flow" : "Speak" }, icon("mic"));
  if (!wispr && !browserSpeech) mic.hidden = true;
  mic.addEventListener("click", () => (wispr ? dictateWithWispr(mic, input, { purpose, orderId }) : dictateWithBrowser(mic, input)));
  const submit = h("button", { type: "submit", class: submitClass }, submitLabel);
  const engine = h("span", { class: wispr ? "engine on" : "engine" }, wispr ? tr("wispr_on") : tr("wispr_off"));
  const form = h("form", { class: className },
    h("div", { class: "voice" }, input, mic),
    h("div", { class: "voice-foot" }, engine, h("span", { class: "grow" }), submit));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return input.focus();
    submit.disabled = true;
    try { await onSubmit(text, input); } catch (err) { toast(err.message); } finally { submit.disabled = false; }
  });
  if (!multiline) input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); form.requestSubmit(); } });
  return form;
}

// ------------------------------------------------------------------ shared pieces
function waLink(phone, text) {
  const digits = (phone || "").replace(/\D/g, "").replace(/^(\d{10})$/, "91$1");
  return `https://wa.me/${digits}?text=${encodeURIComponent(text)}`;
}

function whenParts(o) {
  const d = o.fields?.delivery_date;
  const t = o.fields?.delivery_time;
  const day = d && d.value ? d.display.replace(/^(Today|Tomorrow) \((.*)\)$/, "$1").replace(/^(\w{3}), /, "$1 ") : "—";
  return [day, t && t.value ? t.display : ""];
}

function orderWhat(o) {
  const f = o.fields || {};
  if (o.state === "processing") return tr("processing");
  if (o.state === "unclear") return tr("unclear");
  if (o.state === "failed") return o.error || tr("failed");
  const qty = f.quantity?.value ? f.quantity.display : "";
  const item = f.item?.value ? f.item.display : "";
  const what = item && qty.toLowerCase().endsWith(item.toLowerCase()) ? qty : [qty, item].filter(Boolean).join(" ");
  return what || (o.transcript || "").slice(0, 60);
}

function pillFor(o) {
  const flagged = Object.values(o.fields || {}).some((f) => f.status !== "ok");
  const s = o.state === "draft" && flagged ? "check" : o.state;
  return h("span", { class: `pill ${s}` }, stateLabel(s));
}

function orderRow(o) {
  const [day, time] = whenParts(o);
  return h("li", {}, h("a", { class: "order-row", href: `#/orders/${o.id}` },
    h("span", { class: "when" }, day, time ? h("small", {}, time) : null),
    h("span", { class: "grow" }, h("span", { class: "who" }, o.customer_name || `${tr("order")} #${o.id}`), h("span", { class: "what" }, orderWhat(o))),
    pillFor(o)));
}

function setChrome(path) {
  const items = [["#/", "home", "nav_home"], ["#/new", "plus", "nav_new"], ["#/customers", "users", "nav_customers"], ["#/settings", "settings", "nav_settings"]];
  const current = "#" + (path === "" ? "/" : path);
  const isCurrent = (href) => href === current || (href === "#/" && current.startsWith("#/orders"));
  $("#topnav").replaceChildren(...items.map(([href, , key]) => h("a", { href, "aria-current": isCurrent(href) ? "page" : null }, tr(key))));
  $("#tabbar").replaceChildren(...items.map(([href, ic, key]) => h("a", { href, class: href === "#/new" ? "tab-new" : null, "aria-current": isCurrent(href) ? "page" : null },
    href === "#/new" ? h("span", { class: "pip" }, icon(ic)) : icon(ic), h("span", {}, tr(key)))));
  const n = $("#notice");
  if (state.config && !state.config.speech) { n.textContent = state.config.speech_message; n.hidden = false; } else n.hidden = true;
}

// ------------------------------------------------------------------ views
async function viewHome(root) {
  const [settings, digest, orders] = await Promise.all([
    api("/api/settings"), api(`/api/digest?lang=${state.lang}`), api("/api/orders?state=processing,draft,unclear,failed,confirmed"),
  ]);
  const today = new Date().toLocaleDateString(DATE_LOCALE[state.lang], { weekday: "long", day: "numeric", month: "long" });
  const answer = h("div", { "aria-live": "polite" });
  const pendingTotal = digest.pending.reduce((s, o) => s + Number(o.fields?.advance?.value || 0), 0);

  root.append(
    h("div", { class: "greeting" }, h("h1", {}, `${tr("hello")}, ${settings.business_name}`), h("p", {}, today)),
    h("div", { class: "ask", style: "margin-top:1.25rem" }, voiceBox({
      placeholder: tr("ask_placeholder"), submitLabel: tr("ask"), purpose: "ask", submitClass: "btn btn-quiet",
      onSubmit: async (text) => {
        const r = await api("/api/ask", { json: { text, lang: state.lang } });
        answer.replaceChildren(h("p", { class: "answer" }, r.answer),
          r.orders.length ? h("ul", { class: "orders", style: "margin-top:.75rem" }, r.orders.map(orderRow)) : null);
        speak(r.answer);
      },
    }), answer),
    h("div", { style: "margin-top:1.5rem" },
      h("p", { class: "tomorrow-label" }, `${tr("tomorrow")}, ${new Date(digest.date + "T00:00:00").toLocaleDateString(DATE_LOCALE[state.lang], { weekday: "short", day: "numeric", month: "short" })}`),
      h("div", { class: "tomorrow" },
        h("div", { class: "figure" }, h("strong", {}, digest.deliveries.length), h("span", {}, tr("deliveries"))),
        h("div", { class: digest.pending.length ? "figure attention" : "figure" }, h("strong", {}, `₹${pendingTotal}`), h("span", {}, tr("pending_pay"))),
        h("button", { class: "btn btn-quiet", type: "button", onclick: () => speak(digest.text), "aria-label": tr("read_aloud") }, icon("speaker"), tr("read_aloud")))),
  );

  const attention = orders.filter((o) => ["processing", "draft", "unclear", "failed"].includes(o.state));
  const upcoming = orders.filter((o) => o.state === "confirmed");
  if (!orders.length) {
    root.append(h("div", { class: "empty", style: "margin-top:2rem" }, h("h2", {}, tr("empty_title")), h("p", {}, tr("empty_body")),
      h("a", { class: "btn btn-primary", href: "#/new", style: "margin-top:1rem" }, icon("plus"), tr("new_order"))));
    return;
  }
  if (attention.length) root.append(h("div", { class: "section-head" }, h("h2", {}, tr("needs_check")), h("span", { class: "count" }, attention.length)), h("ul", { class: "orders" }, attention.map(orderRow)));
  if (upcoming.length) root.append(h("div", { class: "section-head" }, h("h2", {}, tr("upcoming")), h("span", { class: "count" }, upcoming.length)), h("ul", { class: "orders" }, upcoming.map(orderRow)));
}

async function viewNew(root, params) {
  if (params.get("error")) toast(params.get("error") === "503" ? state.config.speech_message : tr("failed"));
  const customers = await api("/api/customers");
  const picker = h("select", { class: "field", id: "new-customer" }, h("option", { value: "" }, tr("no_customer")), customers.map((c) => h("option", { value: c.id }, c.name)));
  const speechOn = state.config.speech;
  const file = h("input", { type: "file", accept: "audio/*,.opus,.ogg,.m4a,.mp3,.aac,.amr,.wav", hidden: true });
  const uploadBtn = h("button", { class: "btn", type: "button", disabled: !speechOn, onclick: () => file.click() }, icon("upload"), tr("choose_file"));
  const recBtn = h("button", { class: "btn", type: "button", disabled: !speechOn || !navigator.mediaDevices }, icon("mic"), tr("record"));
  let recorder = null;

  async function upload(blob, name) {
    const fd = new FormData();
    fd.append("file", blob, name);
    if (picker.value) fd.append("customer_id", picker.value);
    try { const r = await api("/api/orders/audio", { method: "POST", body: fd }); location.hash = `#/orders/${r.id}`; } catch (err) { toast(err.message); }
  }
  file.addEventListener("change", () => file.files[0] && upload(file.files[0], file.files[0].name));
  recBtn.addEventListener("click", async () => {
    if (recorder && recorder.state === "recording") { recorder.stop(); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const chunks = [];
      recorder = new MediaRecorder(stream);
      recorder.ondataavailable = (e) => chunks.push(e.data);
      recorder.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        recBtn.lastChild.textContent = tr("record");
        upload(new Blob(chunks, { type: recorder.mimeType || "audio/webm" }), "recording.webm");
      };
      recorder.start();
      recBtn.lastChild.textContent = tr("stop");
    } catch (err) { toast(err.message); }
  });

  root.append(
    h("h1", {}, tr("new_order")),
    h("div", { class: "stack-l", style: "margin-top:1.25rem" },
      h("div", {}, h("label", { for: "new-customer" }, tr("whose")), picker),
      h("section", { class: "panel stack" },
        h("h2", {}, tr("add_note")),
        h("p", { class: "muted" }, speechOn ? tr("add_note_hint") : state.config.speech_message),
        h("div", { class: "row" }, uploadBtn, recBtn, file)),
      h("section", { class: "panel stack" },
        h("h2", {}, tr("or_type")),
        voiceBox({
          placeholder: tr("note_placeholder"), multiline: true, submitLabel: tr("read_note"), purpose: "note",
          onSubmit: async (text) => {
            const o = await api("/api/orders/text", { json: { text, customer_id: picker.value ? Number(picker.value) : null } });
            location.hash = `#/orders/${o.id}`;
          },
        }))));
}

function transcriptView(transcript, f) {
  const p = h("p", { class: "transcript" });
  if (!transcript) return p;
  if (!f || f.start == null) { p.textContent = `“${transcript}”`; return p; }
  p.append("“", transcript.slice(0, f.start), h("mark", {}, transcript.slice(f.start, f.end)), transcript.slice(f.end), "”");
  return p;
}

async function viewOrder(root, id) {
  let o = await api(`/api/orders/${id}`);
  const labels = FIELD_LABELS[state.lang] || FIELD_LABELS.en;
  root.append(h("a", { class: "back", href: "#/" }, icon("back"), tr("back")));

  if (o.state === "processing") {
    root.append(h("div", { class: "panel loading" }, h("span", { class: "spinner" }), tr("processing")));
    state.pollTimer = setTimeout(() => route(), 1500);
    return;
  }

  // ---- the ledger card
  const created = new Date(o.created_at).toLocaleString(DATE_LOCALE[state.lang], { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
  const ledger = h("article", { class: "ledger", "aria-label": tr("order") });
  ledger.append(h("header", { class: "ledger-head" },
    h("div", {}, h("h1", {}, o.customer_name || `${tr("order")} #${o.id}`), h("p", { class: "ledger-sub" }, `${tr("received")} ${created}`)),
    o.state === "confirmed"
      ? h("div", { class: state.freshStamp === o.id ? "stamp fresh" : "stamp", role: "img", "aria-label": stateLabel("confirmed") }, tr("stamp"))
      : pillFor(o)));
  state.freshStamp = null;

  const hasAudio = o.source === "audio" && o.audio_path;
  const player = hasAudio ? h("audio", { src: `/api/orders/${o.id}/audio`, preload: "metadata" }) : null;
  let stopAt = null;
  if (player) player.addEventListener("timeupdate", () => { if (stopAt !== null && player.currentTime >= stopAt) { player.pause(); stopAt = null; } });

  const fields = o.fields || {};
  const said = h("div", { class: "said" });
  const rows = h("ul", { class: "ledger-rows" });
  for (const key of FIELD_ORDER) {
    const f = fields[key];
    if (!f) continue;
    const canPlay = player && f.t_start != null;
    const li = h("li", { class: `ledger-row ${f.status === "ok" ? "" : f.status}` });
    const btn = h("button", { type: "button", "aria-label": `${labels[key]}: ${f.display}` },
      h("span", { class: "k" }, labels[key] || key),
      h("span", { class: "v" }, f.display, f.status !== "ok" && f.reason ? h("span", { class: "why" }, f.reason) : null),
      h("span", { class: "icon" }, f.status !== "ok" ? icon("alert") : canPlay ? icon("play") : null));
    btn.addEventListener("click", () => {
      rows.querySelectorAll(".ledger-row").forEach((r) => r.classList.remove("active"));
      li.classList.add("active");
      said.querySelector(".transcript").replaceWith(transcriptView(o.transcript, f));
      if (canPlay) { player.currentTime = Math.max(0, f.t_start - 0.5); stopAt = f.t_end + 0.5; player.play(); }
    });
    li.append(btn);
    rows.append(li);
  }
  ledger.append(rows);
  if (o.transcript) {
    said.append(h("p", { class: "label" }, tr("said")), transcriptView(o.transcript, null),
      h("p", { class: "hint", style: "margin-top:.5rem" }, tr("tap_hint")));
    if (player) said.append(h("button", { class: "btn", type: "button", onclick: () => { stopAt = null; player.currentTime = 0; player.play(); } }, icon("play"), tr("play_note")), player);
    ledger.append(said);
  }
  root.append(ledger);

  const steps = h("div", { class: "stack", style: "margin-top:1rem" });
  root.append(steps);
  let n = 0;

  // ---- whose order
  if (!o.customer_id && ["draft", "unclear", "failed"].includes(o.state)) {
    const customers = await api("/api/customers");
    const nameIn = h("input", { type: "text", placeholder: tr("name"), "aria-label": tr("name"), value: o.fields?.customer_name?.value || "" });
    const phoneIn = h("input", { type: "tel", placeholder: tr("phone"), "aria-label": tr("phone"), inputmode: "tel" });
    const pick = async (cid) => { await api(`/api/orders/${o.id}`, { method: "PATCH", json: { customer_id: cid } }); route(); };
    steps.append(h("section", { class: "step attention" },
      h("div", { class: "step-head" }, h("span", { class: "step-n" }, ++n), h("h2", {}, tr("whose"))),
      customers.length ? h("div", { class: "choices", style: "margin-bottom:1rem" }, customers.slice(0, 8).map((c) => h("button", { class: "choice", type: "button", onclick: () => pick(c.id) }, c.name))) : null,
      h("form", { class: "stack", onsubmit: async (e) => {
        e.preventDefault();
        if (!nameIn.value.trim()) return nameIn.focus();
        const c = await api("/api/customers", { json: { name: nameIn.value.trim(), phone: phoneIn.value.trim() || null } });
        pick(c.id);
      } }, h("p", { class: "label" }, tr("new_customer")), nameIn, phoneIn, h("button", { class: "btn", type: "submit" }, tr("save")))));
  }

  if (o.state === "unclear" || o.state === "failed") {
    steps.append(h("section", { class: "step attention" },
      h("p", {}, o.state === "unclear" ? tr("unclear") : (o.error || tr("failed"))),
      o.source === "audio" && o.audio_path ? h("button", { class: "btn", type: "button", onclick: async () => { await api(`/api/orders/${o.id}/retry`, { method: "POST" }); route(); } }, tr("retry")) : null));
  }

  // ---- ask the customer for what's missing
  const missing = ["item", "quantity", "delivery_date", "delivery_time"].filter((k) => fields[k] && fields[k].status === "missing");
  if (fields.advance && fields.advance.value == null) missing.push("advance");
  if (missing.length && o.state === "draft") {
    const q = missing.map((k) => tr("missing_" + k.replace("delivery_", ""))).join(" ");
    steps.append(h("section", { class: "step attention" },
      h("div", { class: "step-head" }, h("span", { class: "step-n" }, ++n), h("h2", {}, tr("step_ask"))),
      h("p", {}, q),
      h("a", { class: "btn", href: waLink(o.customer_phone, q), target: "_blank", rel: "noopener" }, icon("send"), tr("send_whatsapp"))));
  }

  if (["draft", "confirmed"].includes(o.state)) {
    steps.append(h("section", { class: "step" },
      h("div", { class: "step-head" }, h("span", { class: "step-n" }, ++n), h("h2", {}, tr("step_fix"))),
      voiceBox({
        placeholder: tr("fix_placeholder"), submitLabel: tr("check_change"), purpose: "fix", orderId: o.id, submitClass: "btn",
        onSubmit: async (text, input) => {
          const p = await api(`/api/orders/${o.id}/command`, { json: { text, lang: state.lang } });
          speak(p.readback);
          if (!p.understood) { toast(p.readback); return; }
          if (!(await confirmDialog(tr("is_this_right"), p.readback))) return;
          await api(`/api/orders/${o.id}/apply`, { json: { changes: p.changes, mark_paid: p.mark_paid } });
          input.value = "";
          toast(tr("saved"));
          route();
        },
      })));
  }

  if (o.state === "draft") {
    steps.append(h("section", { class: "step" },
      h("div", { class: "step-head" }, h("span", { class: "step-n" }, ++n), h("h2", {}, tr("step_confirm"))),
      voiceBox({
        placeholder: tr("reply_placeholder"), multiline: true, submitLabel: tr("confirm"), purpose: "reply", orderId: o.id, submitClass: "btn btn-stamp",
        onSubmit: async (text) => {
          const r = await api(`/api/orders/${o.id}/confirm`, { json: { reply: text, lang: state.lang } });
          speak(r.speech);
          state.freshStamp = o.id;
          toast(tr("confirmed_toast"));
          route();
        },
      }),
      h("label", { class: "check-line" }, h("input", { type: "checkbox", checked: o.keep_audio, onchange: (e) => api(`/api/orders/${o.id}`, { method: "PATCH", json: { keep_audio: e.target.checked } }) }), tr("keep_audio"))));
  }

  if (o.state === "confirmed" && o.message) {
    steps.append(h("section", { class: "step" },
      h("pre", { class: "message" }, o.message),
      h("div", { class: "actions" },
        h("a", { class: "btn btn-stamp", href: waLink(o.customer_phone, o.message), target: "_blank", rel: "noopener" }, icon("send"), tr("send_whatsapp")),
        h("button", { class: "btn", type: "button", onclick: async () => { await navigator.clipboard.writeText(o.message); toast(tr("copied")); } }, icon("copy"), tr("copy")))));
  }

  // ---- order actions
  const act = (label, json, cls = "btn") => h("button", { class: cls, type: "button", onclick: async () => { await api(`/api/orders/${o.id}`, { method: "PATCH", json }); toast(tr("saved")); route(); } }, label);
  const actions = h("div", { class: "actions", style: "margin-top:1.5rem" });
  if (o.state === "confirmed" && fields.advance?.value && !o.advance_paid) actions.append(act(tr("mark_paid"), { advance_paid: true }, "btn btn-primary"));
  if (o.state === "confirmed") actions.append(act(tr("mark_delivered"), { state: "delivered" }));
  if (["draft", "confirmed"].includes(o.state)) actions.append(act(tr("cancel_order"), { state: "cancelled" }, "btn btn-danger"));
  actions.append(h("button", { class: "btn btn-danger", type: "button", onclick: async () => {
    if (!(await confirmDialog(tr("delete_q"), orderWhat(o), { yes: tr("delete") }))) return;
    await api(`/api/orders/${o.id}`, { method: "DELETE" });
    location.hash = "#/";
  } }, tr("delete")));
  root.append(actions);
}

async function viewCustomers(root) {
  const list = await api("/api/customers");
  const name = h("input", { type: "text", placeholder: tr("name"), "aria-label": tr("name") });
  const phone = h("input", { type: "tel", placeholder: tr("phone"), "aria-label": tr("phone"), inputmode: "tel" });
  root.append(
    h("h1", {}, tr("customers_title")),
    list.length
      ? h("ul", { class: "orders", style: "margin-top:1.25rem" }, list.map((c) => h("li", {}, h("div", { class: "order-row", style: "grid-template-columns:1fr auto" },
        h("span", {}, h("span", { class: "who" }, c.name), h("span", { class: "what" }, c.phone || "—")),
        c.phone ? h("a", { class: "btn btn-quiet", href: waLink(c.phone, ""), target: "_blank", rel: "noopener" }, icon("send"), "WhatsApp") : null))))
      : null,
    h("form", { class: "panel stack", style: "margin-top:1.5rem", onsubmit: async (e) => {
      e.preventDefault();
      if (!name.value.trim()) return name.focus();
      await api("/api/customers", { json: { name: name.value.trim(), phone: phone.value.trim() || null } });
      toast(tr("saved"));
      route();
    } }, h("h2", {}, tr("new_customer")), name, phone, h("div", {}, h("button", { class: "btn btn-primary", type: "submit" }, tr("save")))));
}

async function viewSettings(root) {
  const s = await api("/api/settings");
  const input = (key, label, attrs = {}) => [h("label", { for: `set-${key}` }, label), h("input", { type: "text", id: `set-${key}`, value: s[key] || "", ...attrs })];
  const lang = h("select", { class: "field", id: "set-language" },
    [["hi", "Hinglish"], ["en", "English"], ["kn", "ಕನ್ನಡ"]].map(([v, l]) => h("option", { value: v, selected: s.language === v }, l)));
  const form = h("form", { class: "panel stack" },
    ...input("business_name", tr("business_name")),
    ...input("upi_vpa", tr("upi"), { placeholder: "yourname@okaxis", autocapitalize: "off", spellcheck: "false" }),
    ...input("owner_phone", tr("owner_phone"), { type: "tel", inputmode: "tel" }),
    h("label", { for: "set-language" }, tr("language")), lang,
    h("div", {}, h("button", { class: "btn btn-primary", type: "submit" }, tr("save"))));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api("/api/settings", { method: "PUT", json: {
        business_name: $("#set-business_name").value, upi_vpa: $("#set-upi_vpa").value, owner_phone: $("#set-owner_phone").value, language: lang.value,
      } });
      setLang(lang.value);
      toast(tr("saved"));
    } catch (err) { toast(err.message); }
  });
  const cfg = state.config;
  const line = (label, on, onText, offText) => h("li", {}, h("span", {}, label), h("span", { class: on ? "on" : "off" }, on ? onText : offText));
  root.append(h("h1", {}, tr("settings_title")), h("div", { class: "stack-l", style: "margin-top:1.25rem" }, form,
    h("section", { class: "panel" }, h("h2", { style: "margin-bottom:.75rem" }, tr("services")), h("ul", { class: "status-list" },
      line("Wispr Flow dictation", cfg.wispr, "Connected (API)", "App or browser mic"),
      line("Customer voice notes", cfg.speech, "On (Sarvam Saaras)", "Off: key not set"),
      line("Cross-check", cfg.second_asr !== "none", cfg.second_asr, "Off"),
      line("AI extraction", cfg.llm, "On", "Rules only"),
      line("Version", true, cfg.version, cfg.version)))));
}

// ------------------------------------------------------------------ router
function setLang(lang) {
  state.lang = lang;
  localStorage.setItem("pakka.lang", lang);
  document.documentElement.lang = lang;
  $("#lang").value = lang;
}

async function route() {
  clearTimeout(state.pollTimer);
  state.pollTimer = null;
  const root = $("#view");
  const [path, query] = (location.hash.slice(1) || "/").split("?");
  const params = new URLSearchParams(query || "");
  setChrome(path);
  const fresh = h("div");
  try {
    const m = path.match(/^\/orders\/(\d+)$/);
    if (m) await viewOrder(fresh, m[1]);
    else if (path === "/new") await viewNew(fresh, params);
    else if (path === "/customers") await viewCustomers(fresh);
    else if (path === "/settings") await viewSettings(fresh);
    else await viewHome(fresh);
  } catch (err) {
    fresh.append(h("div", { class: "empty" }, h("p", {}, err.message)));
  }
  root.replaceChildren(fresh);
  if (!state.pollTimer) window.scrollTo({ top: 0 });
}

async function boot() {
  $("#lang").addEventListener("change", (e) => { setLang(e.target.value); route(); });
  setLang(state.lang);
  try {
    state.config = await api("/api/config");
  } catch {
    state.config = { speech: false, speech_message: "Server not reachable", second_asr: "none", llm: false, wispr: false, version: "-" };
  }
  window.addEventListener("hashchange", route);
  route();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
}

boot();
